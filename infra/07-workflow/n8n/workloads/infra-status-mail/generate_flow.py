"""Generate the daily infra status mail workflow.

Usage: python3 generate_flow.py [OUT_DIR]  (default: this folder). The JSON is
generated; edit this file, never the JSON. Patterns follow
../general-mail/generate_flow.py: no credential in the JSON, no saved
execution data, inactive.

The flow replaces the GitHub, Docker and Kubernetes daily report that Hermes
mailed until 2026-12-04. It only reads (GitHub REST with a read-only token;
Prometheus and Alertmanager on obs_net) and submits one request to the
general-mail ledger, whose sender flow does the SMTP work, the account budget
and the result record. It holds no SMTP credential and no address.
"""

import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from message_templates import TELEGRAM

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
GITHUB_OWNER = "buenhyden"
K8S_CLUSTER = "k3d-hyhome"
PROMETHEUS = "http://prometheus:9090/api/v1/query"
SETTINGS = {
    "executionOrder": "v1",
    "executionTimeout": 120,
    "timezone": "Asia/Seoul",
    "saveExecutionProgress": False,
    "saveManualExecutions": False,
    "saveDataErrorExecution": "none",
    "saveDataSuccessExecution": "none",
    "callerPolicy": "workflowsFromSameOwner",
    "errorWorkflow": "OpsErrorAlert001",
}
HTTP_OPTIONS = {
    "redirect": {"redirect": {"followRedirects": False}},
    "response": {
        "response": {"fullResponse": True, "neverError": True, "responseFormat": "json"}
    },
    "timeout": 20000,
}
GITHUB_HEADERS = [
    ("Accept", "application/vnd.github+json"),
    ("X-GitHub-Api-Version", "2022-11-28"),
    ("User-Agent", "hy-home-infra-status"),
]


def node(name, ntype, version, x, params, **extra):
    slug = "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-")
    return {
        "parameters": params,
        "name": name,
        "type": f"n8n-nodes-base.{ntype}",
        "typeVersion": version,
        "position": [x, 0],
        "id": slug,
        **extra,
    }


def code(name, x, js):
    return node(name, "code", 2, x, {"jsCode": js.strip() + "\n"})


def get(name, x, url, query, github=False):
    p = {"method": "GET", "url": url}
    if github:
        # The owner binds a header credential (Authorization: Bearer <PAT>)
        # named github-status-read at import; the token stays out of Git.
        p |= {
            "authentication": "genericCredentialType",
            "genericAuthType": "httpHeaderAuth",
            "sendHeaders": True,
            "headerParameters": {
                "parameters": [{"name": k, "value": v} for k, v in GITHUB_HEADERS]
            },
        }
    else:
        p["authentication"] = "none"
    p |= {
        "sendQuery": True,
        "queryParameters": {"parameters": [{"name": k, "value": v} for k, v in query]},
        "options": HTTP_OPTIONS,
    }
    # neverError covers HTTP statuses only; a dropped connection still throws.
    # continueRegularOutput turns it into an item without statusCode, which
    # Build Report counts as a failed source, so one dead source never stops
    # the mail.
    return node(
        name,
        "httpRequest",
        4.2,
        x,
        p,
        retryOnFail=False,
        onError="continueRegularOutput",
    )


def prom(name, x, promql):
    return get(name, x, PROMETHEUS, [("query", promql)])


C = f'cluster="{K8S_CLUSTER}"'
SOURCES = [
    get(
        "GitHub Repos",
        200,
        "https://api.github.com/user/repos",
        [("affiliation", "owner"), ("per_page", "100"), ("sort", "pushed")],
        github=True,
    ),
    get(
        "GitHub Open PRs",
        400,
        "https://api.github.com/search/issues",
        [
            ("q", f"user:{GITHUB_OWNER} is:pr is:open archived:false"),
            ("per_page", "100"),
        ],
        github=True,
    ),
    prom("Docker Running", 600, 'count(time() - container_last_seen{name!=""} < 300)'),
    prom(
        "Docker Restarts",
        800,
        'changes(container_start_time_seconds{name!=""}[24h]) > 0',
    ),
    # A target declared off is not a problem, as in the Prometheus alert rules.
    # != also keeps the targets that carry no expected_state label.
    prom("Targets Down", 1000, 'up{expected_state!="off"} == 0'),
    prom(
        "K8s Nodes",
        1200,
        f'kube_node_status_condition{{{C},condition="Ready",status="true"}}',
    ),
    prom("K8s Pods", 1400, f"sum by (phase) (kube_pod_status_phase{{{C}}})"),
    prom(
        "K8s Restarts",
        1600,
        f"increase(kube_pod_container_status_restarts_total{{{C}}}[24h]) >= 1",
    ),
    get(
        "Alertmanager Alerts",
        1800,
        "http://alertmanager:9093/api/v2/alerts",
        [("active", "true"), ("silenced", "false"), ("inhibited", "false")],
    ),
    # Gatus answers its own API only to an OIDC session, so its results are read
    # from the metric Prometheus scrapes. Every endpoint is returned, not just
    # the failing ones: an empty answer then means the scrape is gone.
    prom(
        "Gatus Statuses",
        2000,
        'min by (group, name) (gatus_results_endpoint_success{job="gatus"})',
    ),
]

BUILD = (
    TELEGRAM
    + r"""
// One plain-text report. Every list is capped so the body stays far below the
// ledger's 100,000-byte limit, and '{{' is broken up because the ledger's
// template renderer refuses a variable that holds a placeholder.
const OWNER = '__OWNER__';
const CLUSTER = '__CLUSTER__';
const CAP = 200;
const now = new Date();
const kst = new Date(now.getTime() + 9 * 3600e3);
const date = kst.toISOString().slice(0, 10);
const stamp = kst.toISOString().slice(0, 16).replace('T', ' ');
const failed = [];
const clean = (s) => String(s ?? '').replace(/\{\{/g, '{ {').replace(/[\r\n\t]+/g, ' ').slice(0, 160);
const days = (iso) => Math.floor((now - new Date(iso)) / 86400e3);
const body = (name) => {
  const j = $(name).first()?.json ?? {};
  if (Number(j.statusCode) >= 200 && Number(j.statusCode) < 300 && j.body != null) return j.body;
  failed.push(name);
  return null;
};
const vec = (name, required = false) => {
  const b = body(name);
  if (b === null) return null;
  const rows = b?.status === 'success' && Array.isArray(b?.data?.result) ? b.data.result : null;
  if (rows === null || (required && rows.length === 0)) {
    failed.push(name);
    return null;
  }
  return rows.map((r) => ({ m: r.metric ?? {}, v: Number(r.value?.[1]) }));
};
// The mail holds everything; only a flood is cut, below the limit of the ledger.
const fit = (text) => {
  let rows = text.split('\n');
  const size = (r) => new TextEncoder().encode(r.join('\n')).length;
  if (size(rows) <= 80000) return text;
  while (size(rows) > 80000) rows = rows.slice(0, Math.floor(rows.length * 0.9));
  return [...rows, '', '(너무 길어 여기서 줄였습니다)'].join('\n');
};
const list = (rows, fmt) => {
  const shown = rows.slice(0, CAP).map((r) => `  - ${fmt(r)}`);
  if (rows.length > CAP) shown.push(`  - 외 ${rows.length - CAP}건`);
  return shown;
};
let issues = 0;
const lines = [];
// For the Telegram summary: one line for each area, and what is wrong, worst first.
const facts = [];
const wrong = [];
const problem = (rank, title) => wrong.push({ rank, title });

// GitHub
const repos = body('GitHub Repos');
const prs = body('GitHub Open PRs');
lines.push(`[GitHub] ${OWNER}`);
if (Array.isArray(repos)) {
  const own = repos.filter((r) => !r.archived && !r.fork);
  const recent = own.filter((r) => r.pushed_at && days(r.pushed_at) < 1);
  const stale = own.filter((r) => !r.pushed_at || days(r.pushed_at) > 90);
  const items = Array.isArray(prs?.items) ? prs.items : [];
  const prCount = Number(prs?.total_count ?? items.length);
  const bots = items.filter((p) => /dependabot/i.test(p.user?.login ?? '')).length;
  const openIssues = Math.max(0, own.reduce((a, r) => a + Number(r.open_issues_count ?? 0), 0) - prCount);
  lines.push(`- 저장소 ${own.length}개, 열린 이슈 ${openIssues}건, 열린 PR ${prCount}건 (Dependabot ${bots}건)`);
  facts.push(`GitHub: 저장소 ${own.length} · 열린 PR ${prCount} · 이슈 ${openIssues}`);
  lines.push(`- 최근 24시간 push: ${recent.length ? recent.map((r) => clean(r.name)).join(', ') : '없음'}`);
  lines.push(`- 90일 넘게 push 없음: ${stale.length ? stale.map((r) => clean(r.name)).join(', ') : '없음'}`);
  if (items.length) {
    lines.push('- 열린 PR');
    lines.push(...list(items, (p) => `${clean(String(p.repository_url ?? '').split('/').pop())} #${p.number} ${clean(p.title)} (${clean(p.user?.login)}, ${days(p.created_at)}일)`));
  }
} else {
  lines.push('- 수집 실패');
}

// Docker
const running = vec('Docker Running', true);
const restarts = vec('Docker Restarts') ?? [];
const down = vec('Targets Down') ?? [];
lines.push('', '[Docker]');
if (running) lines.push(`- 실행 중 컨테이너 ${running[0].v}개`);
lines.push(`- 24시간 안 재시작: ${restarts.length ? `${restarts.length}건` : '없음'}`);
lines.push(...list(restarts, (r) => `${clean(r.m.name).replace(/^([0-9a-f]{12})[0-9a-f]{52}$/, '$1')} (${r.v}회)`));
lines.push(`- 수집 대상 down: ${down.length ? `${down.length}건` : '없음'}`);
lines.push(...list(down, (r) => `${clean(r.m.job)} ${clean(r.m.instance)}`));
issues += restarts.length + down.length;
facts.push(`Docker: 실행 ${running ? running[0].v : '?'} · 재시작 ${restarts.length} · 수집 중단 ${down.length}`);
down.forEach((r) => problem('높음', `수집 대상 중단: ${clean(r.m.job)}`));
restarts.forEach((r) => problem('보통', `컨테이너 재시작: ${clean(r.m.name).replace(/^([0-9a-f]{12})[0-9a-f]{52}$/, '$1')} (${r.v}회)`));

// Kubernetes
const nodes = vec('K8s Nodes', true);
const pods = vec('K8s Pods', true);
const podRestarts = vec('K8s Restarts') ?? [];
lines.push('', `[Kubernetes] ${CLUSTER}`);
if (nodes) {
  const notReady = nodes.filter((n) => n.v !== 1);
  lines.push(`- 노드 Ready ${nodes.length - notReady.length}/${nodes.length}${notReady.length ? ': 준비 안 됨 ' + notReady.map((n) => clean(n.m.node)).join(', ') : ''}`);
  issues += notReady.length;
  notReady.forEach((n) => problem('높음', `노드 준비 안 됨: ${clean(n.m.node)}`));
}
if (pods) {
  const phases = pods.filter((p) => p.v > 0).map((p) => `${clean(p.m.phase)} ${p.v}`);
  lines.push(`- 파드 단계: ${phases.join(', ') || '없음'}`);
  issues += pods.filter((p) => ['Pending', 'Failed', 'Unknown'].includes(p.m.phase)).reduce((a, p) => a + p.v, 0);
}
lines.push(`- 24시간 안 컨테이너 재시작: ${podRestarts.length ? `${podRestarts.length}건` : '없음'}`);
// The most restarts first: the list is cut.
lines.push(...list(podRestarts.toSorted((a, b) => b.v - a.v), (r) => `${clean(r.m.namespace)}/${clean(r.m.pod)}/${clean(r.m.container)} (${Math.round(r.v)}회)`));
issues += podRestarts.length;
facts.push(`Kubernetes: 노드 ${nodes ? `${nodes.filter((n) => n.v === 1).length}/${nodes.length}` : '?'} · 컨테이너 재시작 ${podRestarts.length}`);
(pods ?? []).filter((p) => p.v > 0 && ['Pending', 'Failed', 'Unknown'].includes(p.m.phase)).forEach((p) => problem('높음', `파드 ${clean(p.m.phase)} ${p.v}개`));
if (podRestarts.length) problem('보통', `Kubernetes 컨테이너 재시작 ${podRestarts.length}건`);

// Alerts and endpoint checks
const alerts = body('Alertmanager Alerts');
lines.push('', '[경보와 상태 점검]');
if (Array.isArray(alerts)) {
  lines.push(`- Alertmanager 활성 경보: ${alerts.length ? `${alerts.length}건` : '없음'}`);
  // One line for each alert, with its number of targets.
  const same = alerts.map((a) => `${clean(a.labels?.alertname)} (${clean(a.labels?.severity ?? '-')})`)
    .reduce((m, name) => m.set(name, (m.get(name) ?? 0) + 1), new Map());
  lines.push(...list([...same], ([name, n]) => (n > 1 ? `${name} ${n}건` : name)));
  issues += alerts.length;
  for (const [name, n] of same) problem(/critical/i.test(name) ? '높음' : '보통', `경보: ${n > 1 ? `${name} ${n}건` : name}`);
}
const statuses = vec('Gatus Statuses', true);
if (statuses) {
  const bad = statuses.filter((e) => e.v !== 1);
  lines.push(`- Gatus 실패 엔드포인트: ${bad.length ? `${bad.length}건` : '없음'}`);
  lines.push(...list(bad, (e) => `${clean(e.m.group)}/${clean(e.m.name)}`));
  issues += bad.length;
  bad.forEach((e) => problem('높음', `상태 점검 실패: ${clean(e.m.group)}/${clean(e.m.name)}`));
}

const gone = [...new Set(failed)];
issues += gone.length;
if (gone.length) problem('높음', `수집 실패 ${gone.length}곳: ${gone.join(', ')}`);
if (gone.length) lines.push('', `[수집 실패] ${gone.join(', ')}`);
const worst = wrong.toSorted((a, b) => (a.rank === '높음' ? 0 : 1) - (b.rank === '높음' ? 0 : 1));
const head = [
  '[요약]',
  `- ${issues ? `이상 ${issues}건` : '이상 없음'}${gone.length ? ` (수집 실패 ${gone.length}곳 포함)` : ''}`,
  `- 기준: ${stamp} KST`,
  '',
  ...(worst.length ? ['[먼저 볼 것]', ...list(worst, (x) => `[${x.rank}] ${x.title}`).map((l) => l.trimStart()), ''] : []),
];
const summary = tgDigest({
  title: `${issues ? `🔴 이상 ${issues}건` : '🟢 이상 없음'} · 일일 상태 ${date.slice(5)}`,
  facts,
  items: worst,
  top: 8,
  foot: [`기준 ${stamp} KST · 전체 내용은 메일로 보냅니다.`],
});
return [{ json: { key: `infra-status:${date}`, date, issues: String(issues), body: fit([...head, ...lines].join('\n')), summary } }];
""".replace("__OWNER__", GITHUB_OWNER).replace("__CLUSTER__", K8S_CLUSTER)
)

# One request a day: the key is the KST date and the request expires at the
# end of that day. A rerun with the same text is a duplicate; with other text
# it is an idempotency_conflict. Neither is sent again.
SUBMIT = r"""
SELECT coalesce(request_id::text, '-') AS request_id, coalesce(state, '-') AS state, outcome
FROM general_mail.submit('n8n-ops', $1::text, 'infra-status', 'owner', 'main', 'infra-status', 1,
  NULL, NULL, NULL, ($2::text || 'T23:59:59+09:00')::timestamptz, NULL,
  jsonb_build_object('date', $2::text, 'issues', $3::text, 'body', $4::text));
"""

CHECK = r"""
// A refusal (needs_approval, template_mismatch, producer_not_allowed, ...)
// fails the run: no mail that day is the signal, so it must not pass quietly.
const OK = new Set(['accepted', 'duplicate', 'idempotency_conflict']);
const r = $input.first()?.json ?? {};
if (!OK.has(r.outcome)) throw new Error(`general_mail.submit refused: ${r.outcome ?? 'no answer'}`);
// A second run of the day sends no second summary.
return r.outcome === 'accepted' ? [{ json: { outcome: r.outcome, state: r.state } }] : [];
"""

nodes = [
    node(
        "Daily 07:10",
        "scheduleTrigger",
        1.2,
        0,
        {
            "rule": {
                "interval": [{"field": "cronExpression", "expression": "10 7 * * *"}]
            }
        },
    ),
    *SOURCES,
    code("Build Report", 2200, BUILD),
    node(
        "Submit Mail",
        "postgres",
        2.9,
        2400,
        {
            "operation": "executeQuery",
            "query": SUBMIT.strip(),
            # 2.8+: each {{ }} is one bind value, so commas in data never split it.
            "options": {
                "queryReplacement": "={{ $json.key }},{{ $json.date }},{{ $json.issues }},{{ $json.body }}"
            },
        },
    ),
    code("Check Submit", 2600, CHECK),
    # The chat of the operations bot. No row, and so no text, while it is held.
    node(
        "Chat",
        "postgres",
        2.9,
        2800,
        {
            "operation": "executeQuery",
            "query": "SELECT d.chat_id FROM research_mail.telegram_destination d, research_mail.telegram_channel c\n"
            " WHERE d.job_id = 'drive-missing' AND d.enabled AND c.channel = 'telegram' AND c.enabled;",
            "options": {},
        },
    ),
    code(
        "Summary",
        3000,
        "const { chat_id } = $input.first().json;\n"
        "return chat_id ? [{ json: { chat_id, text: $('Build Report').first().json.summary } }] : [];",
    ),
    node(
        "Send Telegram",
        "telegram",
        1.2,
        3200,
        {
            "resource": "message",
            "operation": "sendMessage",
            "chatId": "={{ $json.chat_id }}",
            "text": "={{ $json.text }}",
            "additionalFields": {
                "appendAttribution": False,
                "disable_web_page_preview": True,
                "parse_mode": "HTML",
            },
        },
        retryOnFail=False,
    ),
]
connections = {}
for a, b in itertools.pairwise([n["name"] for n in nodes]):
    connections.setdefault(a, {"main": [[]]})["main"][0].append(
        {"node": b, "type": "main", "index": 0}
    )

flow = {
    "id": "InfraStatusMail1",
    "name": "Infra Status: Daily Mail",
    "nodes": nodes,
    "connections": connections,
    "active": False,
    "settings": SETTINGS,
    "pinData": {},
}
(OUT / "infra-status-mail.json").write_text(
    json.dumps(flow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print("written", OUT)
