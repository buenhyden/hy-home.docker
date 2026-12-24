"""Generate the drive-briefing n8n workflows.

Usage: python3 generate_flows.py [OUT_DIR]  (default: this folder). The two JSON
files are generated; edit this file, never the JSON.
"""

import itertools
import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
SETTINGS = {
    "executionOrder": "v1",
    "executionTimeout": 300,
    "timezone": "Asia/Seoul",
    "saveExecutionProgress": False,
    "saveManualExecutions": False,
    "saveDataErrorExecution": "none",
    "saveDataSuccessExecution": "none",
    "callerPolicy": "workflowsFromSameOwner",
}
# The owner picks the spreadsheet and the log tab in the trigger after the import:
# the trigger takes no tab name. The ID is not a secret, but it names a
# private file, so it is not kept here.
DOCUMENT_AT_IMPORT = "SET_AT_IMPORT"
POLL_TIMES = ("*/5 7-9 * * *", "*/5 13 * * *", "*/5 19 * * *", "0 */3 * * *")
# job, node suffix, label, log tab. Without a log tab the rounds are read from the
# month tab, whose name changes, so such a job has no trigger.
JOBS = (
    ("drive-world-news-briefing", "World", "국내·세계 뉴스", None),
    ("drive-it-news-briefing", "IT", "IT 뉴스", None),
    ("drive-business-ideas-briefing", "Business", "사업화 아이템", "외부탐색·수집로그"),
    ("drive-email-dev", "Email", "이메일 개발·IT", None),
)
# The scheduled rounds and the hour (KST) at which their rows must exist.
EXPECTED = (
    ("drive-world-news-briefing", "am", 10),
    ("drive-world-news-briefing", "pm", 14),
    ("drive-world-news-briefing", "night", 20),
    ("drive-it-news-briefing", "am", 10),
    ("drive-it-news-briefing", "pm", 14),
    ("drive-it-news-briefing", "night", 20),
    ("drive-business-ideas-briefing", "t1", 10),
    ("drive-email-dev", "am", 10),
)

# Shared by both flows. A log tab ends in a total row and holds audit rows, so a
# round is a row with a date and a known slot. `T0` rows are custom ranges and
# audits: several share a day, so they are no round. A layout with `report` is a
# month tab: its rows are the items, and a round is the rows that share a date and
# a slot.
PARSE = r"""
const LAYOUT = {
  'drive-world-news-briefing': { date: '수집일', slot: '시간대', span: '수집 구간', title: '제목', report: '분석 보고서 URL' },
  'drive-it-news-briefing': { date: '수집일', slot: '시간대', span: '수집 구간', title: '제목', report: '보고서 URL' },
  'drive-business-ideas-briefing': { date: '탐색실행일시(KST)', slot: '수집시간대_슬롯', span: '수집대상_시간구간(KST)',
    count: '유효병합 신호수(K=m1+m2+m3)' },
  'drive-email-dev': { date: '날짜', slot: '시간대', span: '수집 지정 구간(KST)', title: '브리핑 제목', report: '분석 보고서 URL' },
};
const SLOTS = { '오전': 'am', '오후': 'pm', '야간': 'night', '수시': 'adhoc', '새벽': 'dawn', '종일': 'day' };
const linkOf = (v) => /^https:\/\/[^\s<>"]{1,2000}$/.test(String(v ?? '').trim()) ? String(v).trim() : '';
const dateOf = (v) => {
  const m = /^\s*(20\d\d)[-./]\s?(\d{1,2})[-./]\s?(\d{1,2})(?!\d)/.exec(String(v ?? ''));
  if (!m) return '';
  const day = `${m[1]}-${m[2].padStart(2, '0')}-${m[3].padStart(2, '0')}`;
  // A day that does not exist would stop the SQL of every tracker.
  const at = Date.parse(`${day}T00:00:00Z`);
  return Number.isFinite(at) && new Date(at).toISOString().startsWith(day) ? day : '';
};
const slotOf = (v) => {
  const s = String(v ?? '').trim();
  return SLOTS[s] ?? (/^T([1-9])(?!\d)/.test(s) ? `t${s[1]}` : '');
};
// Rows of one read, or the reason why they cannot be trusted. A failed read is an
// item with `error`; an empty tab is one empty item; a renamed column would look
// like a day without rounds, so it is an error too.
const readRows = (items, columns) => {
  const rows = items.map((i) => i.json);
  if (rows.length === 0 || rows.some((r) => r.error !== undefined)) return { problem: 'read_failed', rows: [] };
  const filled = rows.filter((r) => Object.keys(r).some((k) => k !== 'row_number'));
  if (filled.length && columns.some((c) => !filled.some((r) => Object.hasOwn(r, c)))) return { problem: 'columns_changed', rows: [] };
  return { problem: '', rows: filled };
};
"""

FIND_ROUNDS = (
    PARSE
    + r"""
const NODES = __NODES__;
const enabled = new Set($('Sources').all().map((i) => i.json.job_id));
const recent = new Date(Date.now() + (9 - 24) * 3600 * 1000).toISOString().slice(0, 10);
return NODES.filter(([job]) => enabled.has(job)).map(([job, name]) => {
  const c = LAYOUT[job];
  const { problem, rows } = readRows($(name).all(), Object.values(c));
  const rounds = new Map();
  let bad = '';
  for (const [i, r] of rows.entries()) {
    if (c.report && !String(r[c.title] ?? '').trim()) continue;
    const date = dateOf(r[c.date]);
    const text = String(r[c.slot] ?? '').trim();
    const slot = slotOf(text);
    if (!slot) {
      // Only of today and yesterday, or one old row would fail every run. A month
      // tab has a title here, so a blank slot would lose an item.
      if (date >= recent && (text || c.report) && !/^T0/.test(text)) bad = 'unknown_slot';
      continue;
    }
    if (!date) {
      // Rows are appended, so only the end of the log is news.
      if ((String(r[c.date] ?? '').trim() || c.report) && i >= rows.length - 10) bad = 'bad_date';
      continue;
    }
    if (c.report) {
      // The ledger waits until the count rests and every row names the report.
      const past = /^\s*\[(소급|시범)\]/.test(String(r[c.span] ?? ''));
      const seen = rounds.get(`${date}:${slot}`) ?? { date, slot, count: 0, record: 'backfilled', complete: true };
      // Only recorded when every row is marked: a real round can share the slot.
      rounds.set(`${date}:${slot}`, { ...seen, count: seen.count + 1, record: past ? seen.record : null,
        complete: seen.complete && linkOf(r[c.report]) !== '' });
      continue;
    }
    // An unreadable count is no zero: the month tab decides.
    const raw = String(r[c.count] ?? '').trim();
    const number = /^\d[\d,]*/.exec(raw);
    const count = number ? Math.min(Number(number[0].replace(/,/g, '')), 999999) : 0;
    const record = /소급/.test(String(r[c.span] ?? '')) ? 'backfilled'
      : (number ? count === 0 : raw === '') ? 'empty' : null;
    // The first row of a key wins, but an audit row with 0 items is no round.
    if ((rounds.get(`${date}:${slot}`) ?? { record: 'empty' }).record === 'empty') {
      rounds.set(`${date}:${slot}`, { date, slot, count, record });
    }
  }
  return { json: { job_id: job, read_ok: problem === '', problem: problem || bad,
    rounds: JSON.stringify([...rounds.values()]) } };
});
"""
)

BUILD_BRIEFING = (
    PARSE
    + r"""
const LABELS = __LABELS__;
const NAMES = { am: '오전', pm: '오후', night: '야간', adhoc: '수시', dawn: '새벽', day: '종일' };
const NEWS = { date: '수집일', slot: '시간대', title: '제목', summary: '핵심 요약', url: '원문 URL', rank: '중요도', from: '출처' };
const COLUMNS = {
  'drive-world-news-briefing': NEWS,
  'drive-it-news-briefing': NEWS,
  'drive-business-ideas-briefing': { date: '수집일', slot: '수집시간대', title: '아이템명 / 클러스터명',
    summary: '한줄피치 / Zero-PII 핵심가치', url: '원문_URL', rank: '총점(/35)', from: '검증상태' },
  'drive-email-dev': { date: '날짜', slot: '시간대', title: '브리핑 제목', summary: '핵심 내용 요약(What)', url: '원문 URL', rank: '중요도', from: '발신자/매체' },
};
const WARNING = '[확인 전] 자동으로 모은 내용이며 원문과 대조하지 않았습니다. 쓰기 전에 원문을 확인하세요.';
const MAIL_CHARS = 30000; // at most 90,000 bytes of UTF-8; the mail ledger takes 100,000
const TELEGRAM_CHARS = 4000;
// One round per loop iteration: this run index names it.
const round = $('Open Rounds').all()[$runIndex].json;
const c = COLUMNS[round.job_id];
const { problem, rows } = readRows($input.all(), Object.values(c));
// jsonb refuses a NUL and half of a surrogate pair, which a cut can leave.
const line = (v, max = 2000) => String(v ?? '').replace(/[\s\u0000-\u001f]+/g, ' ').trim().slice(0, max).toWellFormed();
const score = (v) => ({ '높음': 100, '보통': 50, '낮음': 10 }[line(v)] ?? (Number(line(v)) || 0));
const mine = rows.filter((r) => dateOf(r[c.date]) === round.round_date && slotOf(r[c.slot]) === round.slot && line(r[c.title]));
const items = mine
  .map((r) => ({ title: line(r[c.title], 300), summary: line(r[c.summary], 600),
    url: linkOf(r[c.url]), rank: line(r[c.rank], 20), from: line(r[c.from], 80) }))
  .sort((a, b) => score(b.rank) - score(a.rank));
const label = LABELS[round.job_id];
const slot = NAMES[round.slot] ?? round.slot.toUpperCase();
const head = `${label} · ${round.round_date} ${slot} · ${items.length}건`;
// The report of the round. Its text is not read: the link opens for the owner only.
const { report } = LAYOUT[round.job_id];
const link = report ? mine.map((r) => linkOf(r[report])).find(Boolean) : '';
const reportLine = report ? [`분석 보고서: ${link || '아직 없음'}`] : [];
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
// Whole items only, and the text says how many are left out.
const fit = (blocks, start, limit, gap) => {
  const text = (k) => [...start, ...blocks.slice(0, k), ...(k < blocks.length ? [`(나머지 ${blocks.length - k}건 생략)`] : [])].join(gap);
  let kept = blocks.length;
  while (kept > 0 && text(kept).length > limit) kept -= 1;
  return text(kept);
};
const mail = fit(items.map((x, i) => [`${i + 1}. ${x.rank ? `[${x.rank}] ` : ''}${x.title}${x.from ? ` (${x.from})` : ''}`,
  x.summary && `   ${x.summary}`, x.url && `   ${x.url}`].filter(Boolean).join('\n')), [WARNING, head, ...reportLine], MAIL_CHARS, '\n\n')
  // The renderer of the mail ledger refuses its own placeholder marks in a value.
  .replace(/\{(?=\{)/g, '{ ');
const telegram = fit(items.map((x) => `- ${x.rank ? `[${esc(x.rank)}] ` : ''}${esc(x.title)}${x.url ? `\n  ${esc(x.url)}` : ''}`),
  [`<b>${esc(WARNING)}</b>`, esc(head), ...reportLine.map(esc), ''], TELEGRAM_CHARS, '\n');
return [{ json: { round_id: round.round_id, problem, count: items.length, rows: JSON.stringify(items), label, slot_label: slot, mail, telegram } }];
"""
)

# ok -> sent. A refusal is final. 429 and a failure before the connection are
# definite: deferred, failed after 3 attempts. Anything else may have delivered
# the message: unknown, never sent again.
CLASSIFY_TELEGRAM = r"""
// The loop handles one round at a time, so this is the round just prepared.
const m = $('Prepare Round').last().json;
const r = $input.first().json;
const e = typeof r.error === 'string' ? r.error : typeof r.error?.message === 'string' ? r.error.message : '';
const out = { round_id: m.round_id, generation: m.generation, attempts: m.attempts, state: 'unknown', reason: 'telegram_unknown', receipt: '', retry: 0 };
if (!e && r.ok === true && Number.isInteger(r.result?.message_id)) {
  Object.assign(out, { state: 'sent', reason: '', receipt: String(r.result.message_id) });
} else if (/Too Many Requests|retry after|\b429\b/i.test(e)) {
  const n = Number((e.match(/retry after (\d+)/i) ?? [])[1]);
  Object.assign(out, { state: m.attempts >= 3 ? 'failed' : 'deferred', reason: 'telegram_429', retry: n > 0 ? Math.min(n, 86400) : 600 });
} else if (/Bad Request|Unauthorized|Forbidden|Not Found|chat not found|bot was blocked|\b40[0134]\b/i.test(e)) {
  Object.assign(out, { state: 'failed', reason: 'telegram_refused' });
} else if (/ECONNREFUSED|ENOTFOUND|EAI_AGAIN|EHOSTUNREACH|ENETUNREACH|certificate|self[- ]signed/i.test(e)) {
  Object.assign(out, { state: m.attempts >= 3 ? 'failed' : 'deferred', reason: 'telegram_definite' });
}
return [{ json: out }];
"""

FAIL_ON_PROBLEM = r"""
// Execution data is not stored, so a problem must fail the run to be seen.
const read = $('Find Rounds').all().filter((i) => i.json.problem).map((i) => `${i.json.job_id}:${i.json.problem}`);
const problems = Number($input.first().json.problems ?? 0);
if (read.length || problems) throw new Error(`DRIVE_BRIEFING ${[...read, problems ? `rounds:${problems}` : ''].filter(Boolean).join(' ')}`);
return [];
"""

FIND_MISSING = (
    PARSE
    + r"""
const NODES = __NODES__;
const EXPECTED = __EXPECTED__;
const now = new Date(Date.parse($('Check Times').first().json.timestamp) + 9 * 3600 * 1000).toISOString();
const [today, hour] = [now.slice(0, 10), Number(now.slice(11, 13))];
const enabled = new Set($('Sources').all().map((i) => i.json.job_id));
// Earlier rounds of today too: the ledger tells each one once and repeats an alert
// that failed or was held.
const missing = [];
for (const [job, name] of NODES.filter(([j]) => enabled.has(j))) {
  const due = EXPECTED.filter(([j, , h]) => j === job && h <= hour);
  if (!due.length) continue;
  const c = LAYOUT[job];
  const { problem, rows } = readRows($(name).all(), [c.date, c.slot]);
  // An unreadable tracker is not a missing round, but it must not stay silent.
  if (problem) missing.push({ job_id: job, date: today, slot: 'unreadable' });
  else for (const [, slot] of due) {
    if (!rows.some((r) => dateOf(r[c.date]) === today && slotOf(r[c.slot]) === slot)) missing.push({ job_id: job, date: today, slot });
  }
}
return missing.length ? [{ json: { missing: JSON.stringify(missing) } }] : [];
"""
)

COMPOSE_ALERT = r"""
const LABELS = __LABELS__;
// A tracker writes no row for a round without items, so it looks the same.
const NONE = '회차 기록 없음(0건이거나 승인 전일 수 있음)';
const NAMES = { am: `오전 ${NONE}`, pm: `오후 ${NONE}`, night: `야간 ${NONE}`, t1: 'T1(오전) 회차 기록 없음', unreadable: '트래커를 읽지 못함' };
const { chat_id, items, run_id } = $input.first().json;
return [{ json: { chat_id, run_id, text: ['Drive 브리핑 누락', ...items.map((m) => `- ${LABELS[m.job_id]} ${m.date}: ${NAMES[m.slot] ?? m.slot}`)].join('\n') } }];
"""

CLASSIFY_ALERT = r"""
// A definite failure may be told again at the next check; an unclear one is not.
const r = $input.first().json;
const e = typeof r.error === 'string' ? r.error : typeof r.error?.message === 'string' ? r.error.message : '';
const state = !e && r.ok === true ? 'sent'
  : /Too Many Requests|Bad Request|Unauthorized|Forbidden|Not Found|\b4(0[0134]|29)\b|ECONNREFUSED|ENOTFOUND|EAI_AGAIN|EHOSTUNREACH|ENETUNREACH|certificate/i.test(e) ? 'failed' : 'unknown';
return [{ json: { run_id: $('Compose Alert').first().json.run_id, state } }];
"""

FAIL_ON_UNSENT = r"""
const { state } = $('Classify Alert').first().json;
if (state !== 'sent') throw new Error(`DRIVE_BRIEFING missing alert ${state}`);
return [];
"""

SOURCES = "SELECT job_id, document_id, month_tab FROM drive_briefing.sources();"


def fill(js, **values):
    for key, value in values.items():
        js = js.replace(f"__{key}__", json.dumps(value, ensure_ascii=False))
    return js


def node(name, ntype, version, x, params, y=0, **extra):
    slug = "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-")
    return {
        "parameters": params,
        "name": name,
        "type": f"n8n-nodes-base.{ntype}",
        "typeVersion": version,
        "position": [x, y],
        "id": slug,
        **extra,
    }


def code(name, x, js, y=0):
    return node(name, "code", 2, x, {"jsCode": js.strip() + "\n"}, y)


def sql(name, x, query, params="", y=0, **extra):
    # 2.8+: each {{ }} is one bind value, so commas in data never split it.
    opts = {"queryReplacement": params} if params else {}
    params = {"operation": "executeQuery", "query": query.strip(), "options": opts}
    return node(name, "postgres", 2.9, x, params, y, **extra)


def read(name, x, document, tab, once=True, y=0):
    return node(
        name,
        "googleSheets",
        4.7,
        x,
        {
            "authentication": "serviceAccount",
            "resource": "sheet",
            "operation": "read",
            "documentId": {"__rl": True, "mode": "id", "value": document},
            "sheetName": {"__rl": True, "mode": "name", "value": tab},
            "options": {
                "outputFormatting": {
                    "values": {
                        "general": "FORMATTED_VALUE",
                        "date": "FORMATTED_STRING",
                    }
                }
            },
        },
        y,
        executeOnce=once,
        alwaysOutputData=True,
        onError="continueRegularOutput",
    )


def source_of(job, field):
    return (
        "={{ $('Sources').all().find((i) => i.json.job_id === '"
        + job
        + f"')?.json.{field} }}}}"
    )


def read_logs():
    # A tab with a fixed name, or the month tab of today.
    # ponytail: rows of the last day of a month that are written after 21:50 or on the
    # next day are never read; read both tabs if late rounds at a month end matter.
    return [
        read(
            f"Read Log ({suffix})",
            400 + 200 * i,
            source_of(job, "document_id"),
            tab or source_of(job, "month_tab"),
        )
        for i, (job, suffix, _, tab) in enumerate(JOBS)
    ]


def telegram(name, x, text, y=0):
    # Without a parse_mode n8n sends Markdown, which breaks on '_' or '*'.
    fields = {
        "appendAttribution": False,
        "disable_web_page_preview": True,
        "parse_mode": "HTML",
    }
    return node(
        name,
        "telegram",
        1.2,
        x,
        {
            "resource": "message",
            "operation": "sendMessage",
            "chatId": "={{ $json.chat_id }}",
            "text": f"={{{{ $json.{text} }}}}",
            "additionalFields": fields,
        },
        y,
        onError="continueErrorOutput",
        retryOnFail=False,
    )


def cron(name, expression, x=0, y=0):
    rule = {"interval": [{"field": "cronExpression", "expression": expression}]}
    return node(name, "scheduleTrigger", 1.2, x, {"rule": rule}, y)


def poll(suffix, y):
    # The trigger only says that the log changed. It returns the last rows of the
    # tab, which is the total row in the business log, and it moves on even when
    # the run fails. Every run therefore reads the whole log itself.
    return node(
        f"Poll {suffix}",
        "googleSheetsTrigger",
        1,
        0,
        {
            "pollTimes": {
                "item": [{"mode": "custom", "cronExpression": c} for c in POLL_TIMES]
            },
            "authentication": "serviceAccount",
            "documentId": {"__rl": True, "mode": "id", "value": DOCUMENT_AT_IMPORT},
            "sheetName": {"__rl": True, "mode": "id", "value": DOCUMENT_AT_IMPORT},
            "event": "rowAdded",
            "options": {},
        },
        y,
    )


def route_rule(job):
    return {
        "conditions": {
            "options": {
                "caseSensitive": True,
                "leftValue": "",
                "typeValidation": "strict",
                "version": 2,
            },
            "conditions": [
                {
                    "id": job,
                    "leftValue": "={{ $json.route }}",
                    "rightValue": job,
                    "operator": {"type": "string", "operation": "equals"},
                }
            ],
            "combinator": "and",
        },
        "renameOutput": True,
        "outputKey": job,
    }


def chain(c, *names):
    for a, b in itertools.pairwise(names):
        branch(c, a, 0, b)
    return c


def branch(c, src, index, dst):
    outs = c.setdefault(src, {"main": [[]]})["main"]
    while len(outs) <= index:
        outs.append([])
    outs[index].append({"node": dst, "type": "main", "index": 0})


def flow(wid, name, nodes, connections):
    return {
        "id": wid,
        "name": name,
        "nodes": nodes,
        "connections": connections,
        "active": False,
        "settings": SETTINGS,
        "pinData": {},
    }


LABELS = {job: label for job, _, label, _ in JOBS}
LOG_NODES = [[job, f"Read Log ({suffix})"] for job, suffix, _, _ in JOBS]

# --- Rounds: watch, brief ----------------------------------------------------

w_nodes = [
    *[poll(suffix, 200 * i) for i, (_, suffix, _, tab) in enumerate(JOBS) if tab],
    # Finds the rounds of the month tabs, and the work that a failed or early run
    # left.
    cron("Catch Up", "*/10 7-21 * * *", y=600),
    sql("Sources", 200, SOURCES, executeOnce=True),
    *read_logs(),
    code("Find Rounds", 1100, fill(FIND_ROUNDS, NODES=LOG_NODES)),
    sql(
        "Register Rounds",
        1200,
        "SELECT added FROM drive_briefing.register_rounds($1, $2::boolean, $3::jsonb);",
        "={{ $json.job_id }},{{ $json.read_ok }},{{ $json.rounds }}",
    ),
    sql(
        "Open Rounds",
        1400,
        "SELECT * FROM drive_briefing.open_rounds();",
        executeOnce=True,
    ),
    node(
        "Loop Over Rounds",
        "splitInBatches",
        3,
        1600,
        {"batchSize": 1, "options": {}},
    ),
    read(
        "Read Month Tab",
        1800,
        "={{ $json.document_id }}",
        "={{ $json.month_tab }}",
        once=False,
    ),
    code("Build Briefing", 2000, fill(BUILD_BRIEFING, LABELS=LABELS)),
    sql(
        "Prepare Round",
        2200,
        "SELECT * FROM drive_briefing.prepare_round($1::uuid, $2, $3::integer, $4::jsonb, $5, $6, $7, $8);",
        "={{ $json.round_id }},{{ $json.problem }},{{ $json.count }},{{ $json.rows }},{{ $json.label }},"
        "{{ $json.slot_label }},{{ $json.mail }},{{ $json.telegram }}",
    ),
    node(
        "Route Job",
        "switch",
        3.2,
        2400,
        {
            "rules": {"values": [route_rule(job) for job, *_ in JOBS]},
            "options": {"fallbackOutput": "extra"},
        },
    ),
    *[
        telegram(f"Send Telegram ({suffix})", 2600, "telegram_text", 200 * i)
        for i, (_, suffix, _, _) in enumerate(JOBS)
    ],
    code("Classify Telegram", 2800, CLASSIFY_TELEGRAM),
    sql(
        "Record Telegram",
        3000,
        "SELECT * FROM drive_briefing.record_telegram($1::uuid, $2::bigint, $3::integer, $4, $5, $6, $7::integer);",
        "={{ $json.round_id }},{{ $json.generation }},{{ $json.attempts }},{{ $json.state }},"
        "{{ $json.reason }},{{ $json.receipt }},{{ $json.retry }}",
    ),
    # Below the loop: n8n finishes the upper branch first.
    sql(
        "Run Problems",
        1400,
        "SELECT problems FROM drive_briefing.recent_problems();",
        y=600,
        executeOnce=True,
    ),
    code("Fail On Problem", 1600, FAIL_ON_PROBLEM, y=600),
]
w_conn = {}
for source in (*(f"Poll {suffix}" for _, suffix, _, tab in JOBS if tab), "Catch Up"):
    branch(w_conn, source, 0, "Sources")
chain(
    w_conn,
    "Sources",
    *(name for _, name in LOG_NODES),
    "Find Rounds",
    "Register Rounds",
    "Open Rounds",
    "Loop Over Rounds",
)
branch(w_conn, "Loop Over Rounds", 1, "Read Month Tab")
chain(w_conn, "Read Month Tab", "Build Briefing", "Prepare Round", "Route Job")
for index, (_, suffix, _, _) in enumerate(JOBS):
    send = f"Send Telegram ({suffix})"
    branch(w_conn, "Route Job", index, send)
    branch(w_conn, send, 0, "Classify Telegram")
    branch(w_conn, send, 1, "Classify Telegram")
branch(w_conn, "Route Job", len(JOBS), "Loop Over Rounds")
chain(w_conn, "Classify Telegram", "Record Telegram", "Loop Over Rounds")
chain(w_conn, "Register Rounds", "Run Problems", "Fail On Problem")

# --- Missing rounds ------------------------------------------------------------

m_nodes = [
    cron("Check Times", "0 10,14,20 * * *"),
    sql("Sources", 200, SOURCES, executeOnce=True),
    *read_logs(),
    code(
        "Find Missing",
        1200,
        fill(FIND_MISSING, NODES=LOG_NODES, EXPECTED=EXPECTED),
    ),
    sql(
        "Claim Missing",
        1400,
        "SELECT * FROM drive_briefing.claim_missing($1::jsonb, $2);",
        "={{ $json.missing }},{{ $execution.id }}",
    ),
    code(
        "Compose Alert",
        1600,
        fill(COMPOSE_ALERT, LABELS=LABELS),
    ),
    telegram("Send Telegram (Missing)", 1800, "text"),
    code("Classify Alert", 2000, CLASSIFY_ALERT),
    sql(
        "Record Missing",
        2200,
        "SELECT recorded FROM drive_briefing.record_missing($1, $2);",
        "={{ $json.run_id }},{{ $json.state }}",
    ),
    code("Fail On Unsent", 2400, FAIL_ON_UNSENT),
]
m_conn = chain(
    {},
    "Check Times",
    "Sources",
    *(name for _, name in LOG_NODES),
    "Find Missing",
    "Claim Missing",
    "Compose Alert",
    "Send Telegram (Missing)",
    "Classify Alert",
    "Record Missing",
    "Fail On Unsent",
)
branch(m_conn, "Send Telegram (Missing)", 1, "Classify Alert")

for fname, wf in (
    (
        "drive-briefing-rounds.json",
        flow("DriveBriefRound1", "Drive Briefing: Rounds", w_nodes, w_conn),
    ),
    (
        "drive-briefing-missing.json",
        flow("DriveBriefMiss01", "Drive Briefing: Missing Rounds", m_nodes, m_conn),
    ),
):
    (OUT / fname).write_text(
        json.dumps(wf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
print("written", OUT)
