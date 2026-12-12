"""Generate the n8n search-tools workflows (D-N8N, SPEC-0276 TSK-0046).

Usage: python3 generate.py [OUT_DIR]  (default: this folder). The five JSON
files (four search flows and the D-AGENT gateway) are generated; edit this
file, never the JSON.

Every provider rule comes from the policies, not from a copy here:
search-provider-policy.json gives the step order, the outcomes that may move to
the next step, the step budgets, the total deadline and n8n's Firecrawl cloud
share; interface-policy.json gives the gate deadlines and the Firecrawl
operations n8n may call. A policy change shows up as a stale-file test failure
until this script is run again.
"""

import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
ROOT = HERE.parents[4]
POLICIES = ROOT / "infra/09-platform-ops/service-integration"
POLICY = json.loads((POLICIES / "search-provider-policy.json").read_text("utf-8"))
BINDINGS = {
    b["id"]: b
    for b in json.loads((POLICIES / "interface-policy.json").read_text("utf-8"))[
        "bindings"
    ]
}
STEPS = {s["id"]: s for s in POLICY["steps"]}
# The steps n8n implements; the chain must still read 1 -> 2a -> 2b -> 3a.
assert [STEPS[i]["provider"] for i in ("1", "2a", "2b")] == [
    "searxng",
    "firecrawl-self",
    "firecrawl-cloud",
]
assert STEPS["1"]["next"] == "2a" and STEPS["2a"]["next"] == "2b"
SHARE = POLICY["allocations"]["firecrawl-cloud"]["n8n"]
FIRECRAWL = BINDINGS["firecrawl-gate.web"]["execution"]["deadline_s"]
CRAWL4AI = BINDINGS["crawl4ai-gate.crawl"]["execution"]["deadline_s"]
MARGIN = 5  # a collection client waits this much longer than its gate
OPERATIONS = ["search", "scrape", "map", "crawl", "status", "cancel"]
CLOUD_OPERATIONS = ["search", "scrape", "map"]  # single requests; jobs stay local
assert set(OPERATIONS) - {"cancel"} <= set(FIRECRAWL)

SELF = "https://firecrawl.hy.home.arpa"
CLOUD = "https://api.firecrawl.dev"
VALIDATED = "$('Validate Request').first().json"
SETTINGS = {
    "executionOrder": "v1",
    "saveExecutionProgress": False,
    "saveManualExecutions": False,
    "saveDataErrorExecution": "none",
    "saveDataSuccessExecution": "none",
    "callerPolicy": "workflowsFromSameOwner",
}


def ms(seconds):
    return int(seconds * 1000)


class Flow:
    def __init__(self):
        self.nodes, self.connections, self.x = [], {}, 0

    def add(self, name, ntype, version, params, y=0, **extra):
        slug = "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-")
        self.x += 220
        self.nodes.append(
            {
                "parameters": params,
                "name": name,
                "type": f"n8n-nodes-base.{ntype}",
                "typeVersion": version,
                "position": [self.x, y],
                "id": slug,
                **extra,
            }
        )
        return name

    def link(self, src, dst, index=0):
        outs = self.connections.setdefault(src, {"main": []})["main"]
        while len(outs) <= index:
            outs.append([])
        outs[index].append({"node": dst, "type": "main", "index": 0})

    def chain(self, *names):
        for a, b in itertools.pairwise(names):
            self.link(a, b)

    def dump(self, wid, name, timeout):
        return {
            "id": wid,
            "name": name,
            "nodes": self.nodes,
            "connections": self.connections,
            "active": False,
            "settings": {**SETTINGS, "executionTimeout": timeout},
            "tags": [{"name": "hy-home-search-tools"}],
        }


def code(f, name, js, consts=None, y=0):
    head = f"const P = {json.dumps(consts)};\n" if consts is not None else ""
    return f.add(name, "code", 2, {"jsCode": head + js.strip() + "\n"}, y)


def trigger(f, example):
    return f.add(
        "Called By Workflow",
        "executeWorkflowTrigger",
        1.1,
        {"inputSource": "jsonExample", "jsonExample": json.dumps(example)},
    )


def http(f, name, method, url, auth, timeout, y=0, body=None, query=None, headers=None):
    params = {
        "method": method,
        "url": url,
        "authentication": "genericCredentialType",
        "genericAuthType": auth,
        "options": {
            "timeout": timeout,
            "allowUnauthorizedCerts": False,
            "redirect": {"redirect": {"followRedirects": False}},
            "response": {"response": {"fullResponse": True, "neverError": True}},
        },
    }
    if query:
        params["sendQuery"] = True
        params["queryParameters"] = {
            "parameters": [{"name": k, "value": v} for k, v in query]
        }
    if headers:
        params["sendHeaders"] = True
        params["headerParameters"] = {
            "parameters": [{"name": k, "value": v} for k, v in headers]
        }
    if body:
        params.update(sendBody=True, specifyBody="json", jsonBody=body)
    # Both outputs go to the classifier: neverError passes every HTTP answer,
    # the error output carries the transport error (sent or not sent).
    return f.add(
        name,
        "httpRequest",
        4.2,
        params,
        y,
        retryOnFail=False,
        onError="continueErrorOutput",
    )


def if_true(f, name, left, y=0, equals=None):
    if equals is None:
        right, op = True, {"type": "boolean", "operation": "true", "singleValue": True}
    else:
        right, op = equals, {"type": "string", "operation": "equals"}
    cond = {"id": name, "leftValue": left, "rightValue": right, "operator": op}
    return f.add(
        name,
        "if",
        2.2,
        {
            "conditions": {
                "options": {
                    "caseSensitive": True,
                    "typeValidation": "strict",
                    "version": 2,
                },
                "conditions": [cond],
                "combinator": "and",
            },
            "options": {},
        },
        y,
    )


def switch(f, name, left, keys, y=0):
    rules = [
        {
            "conditions": {
                "options": {
                    "caseSensitive": True,
                    "leftValue": "",
                    "typeValidation": "strict",
                    "version": 2,
                },
                "conditions": [
                    {
                        "id": k,
                        "leftValue": left,
                        "rightValue": k,
                        "operator": {"type": "string", "operation": "equals"},
                    }
                ],
                "combinator": "and",
            },
            "renameOutput": True,
            "outputKey": k,
        }
        for k in keys
    ]
    return f.add(name, "switch", 3.2, {"rules": {"values": rules}, "options": {}}, y)


def sql(f, name, query, params, y=0, **extra):
    # 2.8+: each {{ }} is one bind value, so commas in data never split it.
    return f.add(
        name,
        "postgres",
        2.9,
        {
            "operation": "executeQuery",
            "query": query.strip(),
            "options": {"queryReplacement": params},
        },
        y,
        **extra,
    )


def sub(f, name, wid, y=0, **extra):
    return f.add(
        name,
        "executeWorkflow",
        1.2,
        {
            "source": "database",
            "workflowId": {"__rl": True, "mode": "id", "value": wid},
            "mode": "each",
            "options": {"waitForSubWorkflow": True},
        },
        y,
        **extra,
    )


# One classifier for every gate and the cloud API, mapped to the policy's
# outcome names. Only a refused connection or a failed lookup proves nothing
# was sent; any other transport error, 499 and 504 are UNKNOWN_OUTCOME.
CLASSIFY = r"""
const r = $input.first().json;
const h = r.headers || {};
let body = r.body;
if (typeof body === 'string') { try { body = JSON.parse(body); } catch (e) { body = {}; } }
body = body || {};
const status = r.error ? 0 : Number(r.statusCode ?? 0);
const code = String(r.error?.code ?? r.error?.cause?.code ?? '');
const fc = body.failure_class ?? null;
let outcome;
if (!status) outcome = ['ECONNREFUSED', 'ENOTFOUND', 'EAI_AGAIN', 'EHOSTUNREACH'].includes(code) ? 'TRANSIENT_NETWORK' : 'UNKNOWN_OUTCOME';
else if (status >= 200 && status < 300) outcome = 'SUCCEEDED';
else if (status < 400) outcome = 'POLICY_DENIED'; // a redirect (an SSO page) is never followed
else if (status === 401) outcome = 'AUTH_REQUIRED';
else if (status === 402) outcome = 'PAYMENT_REQUIRED';
else if (status === 403) outcome = fc === 'POLICY_DENIED' ? 'POLICY_DENIED' : 'FORBIDDEN';
else if (status === 429) outcome = 'RATE_LIMITED';
else if (status === 499 || status === 504) outcome = 'UNKNOWN_OUTCOME';
else if (status < 500) outcome = fc === 'POLICY_DENIED' ? 'POLICY_DENIED' : 'INVALID_INPUT';
else if (body.error_origin === 'upstream_target') outcome = 'TARGET_FAILED';
else if (fc === 'POLICY_DENIED') outcome = 'POLICY_DENIED';
else if (status === 502 || status === 503) outcome = 'UPSTREAM_UNAVAILABLE';
else outcome = 'UPSTREAM_ERROR';
const raw = h['retry-after'];
let retry = null;
if (raw !== undefined) {
  const n = Number(raw);
  retry = Number.isFinite(n) ? n : Math.max(0, Math.ceil((Date.parse(raw) - Date.now()) / 1000)) || null;
}
return [{ json: {
  provider: PROVIDER, outcome, http_status: status,
  diagnostic_id: h['x-diagnostic-id'] || body.diagnostic_id || null,
  error_origin: body.error_origin ?? null, failure_class: fc,
  retry_after_seconds: retry ?? body.retry_after_seconds ?? null,
  body: outcome === 'SUCCEEDED' ? body : undefined,
} }];
"""


def classify(f, name, provider, y=0):
    js = f"const PROVIDER = {json.dumps(provider)};\n" + CLASSIFY.strip()
    return f.add(name, "code", 2, {"jsCode": js + "\n"}, y)


PARSE_URL = r"""
// The n8n 3.4.4 task-runner sandbox has no URL global (new URL throws there),
// so the authority part is parsed here; anything this cannot read is refused.
// The host is letters, digits, dots and hyphens (or a bracketed IPv6 literal):
// no percent-encoding, backslash or other character a fetcher could decode
// into a different host, and no trailing dot.
const parseUrl = (u) => {
  const s = String(u ?? '');
  const m = /^([a-z][a-z0-9+.-]*):\/\/(?:([^/?#@\s]*)@)?(\[[0-9a-f:.]+\]|[a-z0-9.-]+)(?::([0-9]*))?(?:[/?#][^\s]*)?$/i.exec(s);
  if (!m || m[3].endsWith('.')) return null;
  const [user = '', pass = ''] = (m[2] ?? '').split(':');
  return { protocol: `${m[1].toLowerCase()}:`, username: user, password: pass, hostname: m[3].toLowerCase(), port: m[4] ?? '' };
};
"""

PUBLIC_URL = (
    PARSE_URL
    + r"""
const BLOCKED = ['.arpa', '.local', '.internal', '.localhost', '.home', '.lan'];
const pub = (u) => {
  const s = String(u ?? '').trim();
  const p = parseUrl(s);
  if (!p) throw new Error('invalid URL');
  const h = p.hostname.toLowerCase();
  if (!['http:', 'https:'].includes(p.protocol) || s.length > 2048 || p.username || p.password
      || (p.port && !['80', '443'].includes(p.port)) || !h.includes('.') || h.startsWith('[')
      || /^[0-9.]+$/.test(h) || BLOCKED.some((b) => h.endsWith(b))) {
    throw new Error('only public http(s) URLs');
  }
  return s;
};
"""
)

# --- SearXNG search: policy step 1, then steps 2a/2b through Firecrawl -------

s = Flow()
trigger(s, {"query": "example", "limit": 5, "allow_cloud": False})
code(
    s,
    "Validate Query",
    r"""
const i = $input.first().json;
const q = String(i.query ?? '').trim();
const limit = i.limit === undefined ? 5 : Number(i.limit);
if (!q || q.length > 400) throw new Error('query must be 1..400 characters');
if (!Number.isInteger(limit) || limit < 1 || limit > 10) throw new Error('limit must be 1..10');
// One absolute deadline for the whole query (policy deadline_rule).
return [{ json: { query: q, limit, allow_cloud: i.allow_cloud === true, deadline_at: Date.now() + P.deadline_ms } }];
""",
    {"deadline_ms": ms(POLICY["total_deadline_seconds"] - POLICY["control_seconds"])},
)
http(
    s,
    "SearXNG Gate",
    "GET",
    "https://searxng.hy.home.arpa/search",
    "httpBasicAuth",
    ms(STEPS["1"]["budget_seconds"]),
    query=[("q", "={{ $json.query }}"), ("format", "json")],
)
classify(s, "Classify Reply", "searxng")
code(
    s,
    "Next Step",
    r"""
const r = $input.first().json;
const q = $('Validate Query').first().json;
if (r.outcome === 'SUCCEEDED') {
  const results = (r.body?.results || []).slice(0, q.limit).map((x) => ({
    url: x.url, title: x.title ?? '', snippet: x.content ?? '', source: (x.engines || [x.engine]).filter(Boolean),
  }));
  return [{ json: { provider: 'searxng', step: '1', outcome: results.length ? 'SUCCEEDED' : 'NO_RESULTS',
    diagnostic_id: r.diagnostic_id, results, forward: false } }];
}
// Only an availability failure moves on; a refusal, 429, timeout or UNKNOWN
// ends the query. A step that cannot finish before the deadline does not start.
let outcome = r.outcome;
let forward = P.to_next_on.includes(outcome);
if (forward && q.deadline_at - Date.now() < P.next_budget_ms) { forward = false; outcome = 'DEADLINE_EXCEEDED'; }
const { body, ...rest } = r;
return [{ json: { ...rest, step: '1', outcome, results: [], forward, next_step: forward ? P.next : null,
  operation: 'search', query: q.query, limit: q.limit, allow_cloud: q.allow_cloud, deadline_at: q.deadline_at } }];
""",
    {
        "to_next_on": STEPS["1"]["to_next_on"],
        "next": STEPS["1"]["next"],
        "next_budget_ms": ms(STEPS["2a"]["budget_seconds"]),
    },
)
if_true(s, "Try Firecrawl", "={{ $json.forward }}")
sub(s, "Firecrawl Search", "hyhFirecrawlCol1")
code(s, "Search Ended", "return $input.all();", y=200)
s.chain("Called By Workflow", "Validate Query", "SearXNG Gate", "Classify Reply")
s.link("SearXNG Gate", "Classify Reply", 1)
s.chain("Classify Reply", "Next Step", "Try Firecrawl", "Firecrawl Search")
s.link("Try Firecrawl", "Search Ended", 1)

# --- Firecrawl: the binding's operations, cloud fallback for 2b ---------------

f = Flow()
trigger(f, {"operation": "scrape", "url": "https://example.com/", "allow_cloud": False})
code(
    f,
    "Validate Request",
    PUBLIC_URL
    + r"""
const i = $input.first().json;
const op = String(i.operation ?? 'scrape');
if (!P.operations.includes(op)) throw new Error('operation must be one of ' + P.operations.join(','));
const int = (v, lo, hi, d) => {
  const n = v === undefined ? d : Number(v);
  if (!Number.isInteger(n) || n < lo || n > hi) throw new Error(`limit must be ${lo}..${hi}`);
  return n;
};
let body = null, job_id = null, idempotency_key = null;
if (op === 'search') {
  const q = String(i.query ?? '').trim();
  if (!q || q.length > 400) throw new Error('query must be 1..400 characters');
  body = { query: q, limit: int(i.limit, 1, 10, 5) }; // never scrapeOptions
} else if (op === 'scrape') {
  body = { url: pub(i.url), formats: ['markdown'] };
} else if (op === 'map') {
  body = { url: pub(i.url), limit: int(i.limit, 1, 100, 100) };
} else if (op === 'crawl') {
  // Bounded: at most 10 pages. The key makes a repeated POST the same job.
  idempotency_key = String(i.idempotency_key ?? '');
  if (!/^[A-Za-z0-9._:-]{8,128}$/.test(idempotency_key)) throw new Error('crawl needs an idempotency_key');
  body = { url: pub(i.url), limit: int(i.limit, 1, 10, 10) };
} else {
  // status and cancel: the gate answers only for n8n's own job.
  job_id = String(i.job_id ?? '');
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(job_id)) throw new Error('job_id must be a Firecrawl job UUID');
}
const cloud_units = op === 'search' ? Math.max(1, 2 * Math.ceil(body.limit / 10)) : 1;
const deadline_at = op !== 'search' ? null
  : (Number.isFinite(i.deadline_at) ? i.deadline_at : Date.now() + P.deadline_ms);
return [{ json: { operation: op, body, job_id, idempotency_key, allow_cloud: i.allow_cloud === true, cloud_units, deadline_at } }];
""",
    {
        "operations": OPERATIONS,
        "cloud_operations": CLOUD_OPERATIONS,
        "deadline_ms": ms(POLICY["total_deadline_seconds"] - POLICY["control_seconds"]),
    },
)
switch(f, "Operation", "={{ $json.operation }}", OPERATIONS)
BODY = f"={{{{ JSON.stringify({VALIDATED}.body) }}}}"
JOB = "={{ 'https://firecrawl.hy.home.arpa/v2/crawl/' + $json.job_id }}"
SELF_CALLS = {
    "search": ("POST", f"{SELF}/v2/search", ms(STEPS["2a"]["budget_seconds"])),
    "scrape": (
        "POST",
        f"{SELF}/v2/scrape",
        ms(POLICY["collection_deadlines"]["firecrawl_scrape_client_min_seconds"]),
    ),
    "map": ("POST", f"{SELF}/v2/map", ms(FIRECRAWL["map"] + MARGIN)),
    "crawl": ("POST", f"{SELF}/v2/crawl", ms(FIRECRAWL["crawl"] + MARGIN)),
    "status": ("GET", JOB, ms(FIRECRAWL["status"] + MARGIN)),
    "cancel": ("DELETE", JOB, ms(FIRECRAWL["status"] + MARGIN)),
}
assert SELF_CALLS["scrape"][2] == ms(FIRECRAWL["scrape"] + MARGIN)
for y, (op, (method, url, timeout)) in enumerate(SELF_CALLS.items()):
    http(
        f,
        f"Firecrawl {op.capitalize()}",
        method,
        url,
        "httpHeaderAuth",
        timeout,
        y * 160,
        body=BODY if method == "POST" else None,
        headers=[("Idempotency-Key", f"={{{{ {VALIDATED}.idempotency_key }}}}")]
        if op == "crawl"
        else None,
    )
    f.x -= 220
    f.link("Operation", f"Firecrawl {op.capitalize()}", y)
    f.link(f"Firecrawl {op.capitalize()}", "Classify Reply", 0)
    f.link(f"Firecrawl {op.capitalize()}", "Classify Reply", 1)
f.x += 220
classify(f, "Classify Reply", "firecrawl")
code(
    f,
    "Fallback Decision",
    r"""
// Policy step 2b: the cloud only for a public request (allow_cloud), a
// single-request operation, an availability failure of 2a and time left.
const r = $input.first().json;
const req = $('Validate Request').first().json;
let outcome = r.outcome;
let use_cloud = req.allow_cloud === true && P.cloud_operations.includes(req.operation)
  && P.to_next_on.includes(outcome);
if (use_cloud && Number.isFinite(req.deadline_at) && req.deadline_at - Date.now() < P.next_budget_ms) {
  use_cloud = false;
  outcome = 'DEADLINE_EXCEEDED';
}
return [{ json: { ...r, outcome, self_hosted_outcome: r.outcome, use_cloud, units: req.cloud_units,
  policy_version: P.policy_version } }];
""",
    {
        "policy_version": POLICY["policy_version"],
        "to_next_on": STEPS["2a"]["to_next_on"],
        "next_budget_ms": ms(STEPS["2b"]["budget_seconds"]),
        "cloud_operations": CLOUD_OPERATIONS,
    },
)
if_true(f, "Use Cloud", "={{ $json.use_cloud }}")
sql(
    f,
    "Reserve Budget",
    f"""
-- Atomic reservation of n8n's own share (search-provider-policy allocations,
-- firecrawl-cloud n8n) in budget.sql; several workers cannot both take the
-- last credit. Only the payload's SHA-256 is stored.
SELECT state, request_id, units FROM search_budget.reserve('firecrawl-cloud', 'n8n', {SHARE}, $1, $2, $3::integer);
""",
    f"={{{{ {VALIDATED}.operation }}}},{{{{ JSON.stringify({VALIDATED}.body) }}}},{{{{ $json.units }}}}",
    y=200,
)
if_true(f, "Budget Reserved", "={{ $json.state }}", y=200, equals="RESERVED")
code(
    f,
    "Budget Refused",
    r"""
// No reservation: no cloud call. FREE_LIMIT_REACHED or NOT_READY would move
// to policy step 3a, which n8n does not have, so the query ends here.
const st = $input.first().json.state;
return [{ json: { ...$('Fallback Decision').first().json, provider: 'firecrawl-cloud',
  outcome: st === 'NOT_READY' ? 'NOT_READY' : 'FREE_LIMIT_REACHED', ledger_state: st } }];
""",
    y=400,
)
f.x -= 220
switch(
    f,
    "Cloud Operation",
    f"={{{{ {VALIDATED}.operation }}}}",
    CLOUD_OPERATIONS,
    y=200,
)
CLOUD_CALLS = {
    "search": ms(STEPS["2b"]["budget_seconds"]),
    "scrape": SELF_CALLS["scrape"][2],
    "map": SELF_CALLS["map"][2],
}
for y, (op, timeout) in enumerate(CLOUD_CALLS.items()):
    name = f"Cloud {op.capitalize()}"
    http(
        f,
        name,
        "POST",
        f"{CLOUD}/v2/{op}",
        "httpHeaderAuth",
        timeout,
        200 + y * 160,
        body=BODY,
    )
    f.x -= 220
    f.link("Cloud Operation", name, y)
    f.link(name, "Classify Cloud Reply", 0)
    f.link(name, "Classify Cloud Reply", 1)
f.x += 220
classify(f, "Classify Cloud Reply", "firecrawl-cloud", y=200)
code(
    f,
    "Settle Plan",
    r"""
// Refund only what provably was not billed; an unknown result stays reserved.
const RELEASE = ['TRANSIENT_NETWORK', 'AUTH_REQUIRED', 'FORBIDDEN', 'PAYMENT_REQUIRED', 'RATE_LIMITED',
  'POLICY_DENIED', 'INVALID_INPUT'];
const r = $input.first().json;
const settle = r.outcome === 'UNKNOWN_OUTCOME' ? 'UNKNOWN' : RELEASE.includes(r.outcome) ? 'RELEASED' : 'CONFIRMED';
return [{ json: { ...r, request_id: $('Reserve Budget').first().json.request_id, settle,
  exhausted: r.outcome === 'PAYMENT_REQUIRED' } }];
""",
    y=200,
)
sql(
    f,
    "Settle Budget",
    """
SELECT CASE $2
  WHEN 'CONFIRMED' THEN search_budget.confirm($1::uuid)
  WHEN 'UNKNOWN' THEN search_budget.mark_unknown($1::uuid)
  ELSE search_budget.release($1::uuid, $3::boolean)
END AS settled;
""",
    "={{ $json.request_id }},{{ $json.settle }},{{ $json.exhausted }}",
    y=200,
)
code(
    f,
    "Result",
    r"""
let r = $input.first().json;
if ('settled' in r) r = { ...$('Settle Plan').first().json, ledger_state: r.settled };
const req = $('Validate Request').first().json;
const out = { provider: r.provider, operation: req.operation, outcome: r.outcome,
  self_hosted_outcome: r.self_hosted_outcome ?? r.outcome, http_status: r.http_status ?? null,
  diagnostic_id: r.diagnostic_id ?? null, error_origin: r.error_origin ?? null,
  failure_class: r.failure_class ?? null, retry_after_seconds: r.retry_after_seconds ?? null,
  ledger_state: r.ledger_state ?? null, next_step: null, next_called: false };
// After 2b the policy would try 3a; n8n has no step-3 provider, so it is named, never called.
if (r.provider === 'firecrawl-cloud' && P.to_next_on.includes(r.outcome)) out.next_step = P.next;
if (r.outcome === 'SUCCEEDED') {
  const b = r.body || {};
  const d = b.data;
  if (req.operation === 'search') {
    out.results = (Array.isArray(d) ? d : (d?.web ?? [])).slice(0, req.body.limit)
      .map((x) => ({ url: x.url, title: x.title ?? '', snippet: x.description ?? x.snippet ?? '' }));
    if (!out.results.length) out.outcome = 'NO_RESULTS';
  } else if (req.operation === 'scrape') {
    out.url = d?.metadata?.sourceURL ?? req.body.url;
    out.status_code = d?.metadata?.statusCode ?? null;
    out.content = d?.markdown ?? '';
    if (!out.content) out.outcome = 'NO_RESULTS';
  } else if (req.operation === 'map') {
    out.links = (b.links || []).map((l) => (typeof l === 'string' ? l : l.url)).filter(Boolean);
    if (!out.links.length) out.outcome = 'NO_RESULTS';
  } else if (req.operation === 'crawl') {
    out.job_id = b.id ?? null;
    out.replayed = b.replayed === true;
  } else {
    out.job_id = req.job_id;
    out.status = b.status ?? null;
    out.completed = b.completed ?? null;
    out.total = b.total ?? null;
    out.pages = (b.data || []).map((p) => ({ url: p.metadata?.sourceURL ?? null, content: p.markdown ?? '' }));
  }
}
out.collected_at = new Date().toISOString();
return [{ json: out }];
""",
    {"to_next_on": STEPS["2b"]["to_next_on"], "next": STEPS["2b"]["next"]},
)
f.chain("Called By Workflow", "Validate Request", "Operation")
f.chain("Classify Reply", "Fallback Decision", "Use Cloud", "Reserve Budget")
f.link("Use Cloud", "Result", 1)
f.chain("Reserve Budget", "Budget Reserved", "Cloud Operation")
f.link("Budget Reserved", "Budget Refused", 1)
f.link("Budget Refused", "Result")
f.chain("Classify Cloud Reply", "Settle Plan", "Settle Budget", "Result")

# --- Crawl4AI: one bounded static crawl ----------------------------------------

c = Flow()
trigger(c, {"urls": ["https://example.com/"]})
code(
    c,
    "Validate URLs",
    PUBLIC_URL
    + r"""
const raw = $input.first().json.urls ?? [$input.first().json.url];
const urls = (Array.isArray(raw) ? raw : [raw]).map((u) => String(u ?? '').trim()).filter(Boolean);
if (urls.length < 1 || urls.length > 5) throw new Error('1..5 URLs required');
return [{ json: { urls: urls.map(pub) } }];
""",
)
http(
    c,
    "Crawl4AI Gate",
    "POST",
    "https://crawl4ai.hy.home.arpa/crawl",
    "httpHeaderAuth",
    ms(CRAWL4AI["static"] + MARGIN),
    body="={{ JSON.stringify({ urls: $json.urls, profile_id: 'static' }) }}",
)
classify(c, "Classify Reply", "crawl4ai")
code(
    c,
    "Normalize Pages",
    r"""
const r = $input.first().json;
const { body, ...rest } = r;
if (r.outcome !== 'SUCCEEDED') return [{ json: rest }];
// Outer 200 is not success: check every result.
const pages = (body.results || []).map((x) => ({
  url: x.url, ok: x.success === true && Number(x.status_code) < 400,
  status_code: x.status_code ?? null,
  content: x.success === true ? ((x.markdown && (x.markdown.raw_markdown ?? x.markdown)) || '') : '',
  error: x.success === true ? null : (x.error_message ?? 'failed'),
}));
return [{ json: { ...rest, outcome: pages.some((p) => p.ok) ? 'SUCCEEDED' : 'TARGET_FAILED', pages,
  collected_at: new Date().toISOString() } }];
""",
)
c.chain("Called By Workflow", "Validate URLs", "Crawl4AI Gate", "Classify Reply")
c.link("Crawl4AI Gate", "Classify Reply", 1)
c.chain("Classify Reply", "Normalize Pages")

# --- Search and collect ----------------------------------------------------------

a = Flow()
trigger(
    a, {"query": "example", "crawler": "crawl4ai", "max_urls": 3, "allow_cloud": False}
)
code(
    a,
    "Search Input",
    r"""
const i = $input.first().json;
return [{ json: { query: i.query, limit: 10, allow_cloud: i.allow_cloud === true } }];
""",
)
sub(a, "Search", "hyhSearxngSrch01")
code(
    a,
    "Pick URLs",
    PARSE_URL
    + r"""
const s = $input.first().json;
// A failed search stops here with its typed reason; it is never read as "0 results".
if (s.outcome !== 'SUCCEEDED') throw new Error(`search ${s.outcome} ${s.diagnostic_id ?? ''}`.trim());
const max = Math.min(Math.max(Number($('Called By Workflow').first().json.max_urls ?? 3) || 3, 1), 3);
const seen = new Set();
const urls = [];
for (const r of s.results) {
  try {
    const p = parseUrl(r.url);
    if (!p) continue;
    if (!['http:', 'https:'].includes(p.protocol) || seen.has(p.hostname)) continue;
    seen.add(p.hostname);
    urls.push(r.url);
  } catch (e) { continue; }
  if (urls.length >= max) break;
}
return urls.map((url) => ({ json: { url } }));
""",
)
code(
    a,
    "Route",
    r"""
const t = $('Called By Workflow').first().json;
const c = String(t.crawler ?? 'crawl4ai');
if (!['crawl4ai', 'firecrawl'].includes(c)) throw new Error('crawler must be crawl4ai or firecrawl');
return $input.all().map((i) => ({ json: { crawler: c, operation: 'scrape', url: i.json.url, urls: [i.json.url],
  allow_cloud: t.allow_cloud === true } }));
""",
)
if_true(a, "Choose Crawler", "={{ $json.crawler }}", equals="firecrawl")
sub(a, "Firecrawl", "hyhFirecrawlCol1")
a.x -= 220
sub(a, "Crawl4AI", "hyhCrawl4aiColl1", y=200)
a.chain("Called By Workflow", "Search Input", "Search", "Pick URLs", "Route")
a.chain("Route", "Choose Crawler", "Firecrawl")
a.link("Choose Crawler", "Crawl4AI", 1)

# --- Agent gateway (D-AGENT T04): webhook -> acceptance ledger -> search flow --
# Each agent consumer has its own webhook and HeaderAuth credential, never the
# n8n admin API key. Only the two approved search flows run, never the cloud
# (allow_cloud is always false, so there is no second budget). Every request is
# accepted in agent-gateway.sql before it runs and settled after; a re-request
# with the same key gets the recorded state and never runs again.

CONSUMERS = ["claude-a", "claude-b", "codex-a", "codex-b"]
GV = "$('Validate').first().json"


def reply(f, name, code_, body, y=0):
    return f.add(
        name,
        "respondToWebhook",
        1.1,
        {
            "respondWith": "json",
            "responseBody": body,
            "options": {"responseCode": code_},
        },
        y,
    )


g = Flow()
for i, consumer in enumerate(CONSUMERS):
    g.add(
        f"Webhook {consumer}",
        "webhook",
        2,
        {
            "httpMethod": "POST",
            "path": f"hyhome-agent/{consumer}",
            "authentication": "headerAuth",
            "responseMode": "responseNode",
            "options": {},
        },
        i * 160,
        webhookId=f"hyhome-agent-{consumer}",
    )
    g.x -= 220
    g.link(f"Webhook {consumer}", "Validate")
g.x += 220
g.add(
    "Validate",
    "code",
    2,
    {
        "jsCode": f"const P = {json.dumps({'consumers': CONSUMERS})};\n"
        + r"""
// Agent request boundary. Only these keys, ops and sizes pass.
const item = $input.first().json;
const consumer = String(item.webhookUrl ?? '').split('/').pop();
const fail = (code) => { throw new Error(`INVALID_REQUEST ${code}`); };
if (!P.consumers.includes(consumer)) fail('consumer');
const b = item.body;
if (!b || typeof b !== 'object' || Array.isArray(b)) fail('body');
const ALLOWED = ['op', 'query', 'crawler', 'max_urls', 'idempotency_key'];
for (const k of Object.keys(b)) if (!ALLOWED.includes(k)) fail(`key:${k}`);
if (!['search', 'search_and_collect', 'status'].includes(b.op)) fail('op');
if (typeof b.idempotency_key !== 'string' || !/^[A-Za-z0-9._:-]{8,128}$/.test(b.idempotency_key)) fail('idempotency_key');
const out = { consumer, op: b.op, idempotency_key: b.idempotency_key };
if (b.op === 'status') {
  if (Object.keys(b).some((k) => !['op', 'idempotency_key'].includes(k))) fail('status_keys');
  return [{ json: out }];
}
if (typeof b.query !== 'string' || b.query.trim().length < 1 || b.query.length > 256 || /[\u0000-\u001f]/.test(b.query)) fail('query');
const req = { op: b.op, query: b.query.trim() };
if (b.op === 'search_and_collect') {
  const crawler = b.crawler ?? 'crawl4ai';
  if (!['crawl4ai', 'firecrawl'].includes(crawler)) fail('crawler');
  const n = b.max_urls ?? 3;
  if (!Number.isInteger(n) || n < 1 || n > 3) fail('max_urls');
  Object.assign(req, { crawler, max_urls: n });
} else if (b.crawler !== undefined || b.max_urls !== undefined) fail('search_keys');
// The ledger stores only this canonical request's SHA-256.
return [{ json: { ...out, ...req, payload: JSON.stringify(req) } }];
""".lstrip()
    },
    onError="continueErrorOutput",
)
reply(
    g,
    "Reply 400",
    400,
    "={{ JSON.stringify({ outcome: 'error', failure_class: 'INVALID_REQUEST', "
    "detail: String($json.error?.message ?? '').replace(/^.*INVALID_REQUEST\\s*/, '') }) }}",
    y=400,
)
g.x -= 220
if_true(g, "Is Status?", "={{ $json.op }}", equals="status")
sql(
    g,
    "Lookup Status",
    """
-- Only the caller's own key: the consumer is the authenticated webhook's.
SELECT state, outcome, diagnostic_ids, op, created_at, settled_at FROM agent_gateway.status($1, $2);
""",
    f"={{{{ {GV}.consumer }}}},{{{{ {GV}.idempotency_key }}}}",
    y=-200,
    alwaysOutputData=True,
)
if_true(g, "Status Found?", "={{ typeof $json.state === 'string' }}", y=-200)
reply(
    g,
    "Reply Status",
    200,
    "={{ JSON.stringify({ outcome: 'ok', state: $json.state, result_outcome: $json.outcome ?? null, "
    "op: $json.op, diagnostic_ids: String($json.diagnostic_ids ?? '').split(',').filter(Boolean), "
    "created_at: $json.created_at, settled_at: $json.settled_at ?? null }) }}",
    y=-200,
)
g.x -= 220
reply(
    g,
    "Reply 404",
    404,
    "={{ JSON.stringify({ outcome: 'error', failure_class: 'NOT_FOUND' }) }}",
    y=-360,
)
g.x -= 440
sql(
    g,
    "Accept Request",
    """
-- One row per caller key, inserted before anything runs (agent-gateway.sql).
SELECT accepted, state, same_request, outcome, diagnostic_ids FROM agent_gateway.accept($1, $2, $3, $4);
""",
    f"={{{{ {GV}.consumer }}}},{{{{ {GV}.idempotency_key }}}},{{{{ {GV}.op }}}},"
    f"{{{{ {GV}.payload }}}}",
)
if_true(g, "Accepted?", "={{ $json.accepted }}")
reply(
    g,
    "Reply 409",
    409,
    "={{ JSON.stringify({ outcome: 'error', failure_class: $json.same_request ? "
    "'DUPLICATE_REQUEST' : 'IDEMPOTENCY_KEY_REUSED', state: $json.state, "
    "result_outcome: $json.outcome ?? null, "
    "diagnostic_ids: String($json.diagnostic_ids ?? '').split(',').filter(Boolean) }) }}",
    y=-160,
)
g.x -= 220
if_true(g, "Search Only?", f"={{{{ {GV}.op }}}}", equals="search")
code(
    g,
    "Search Input",
    f"const v = {GV};\n"
    "return [{ json: { query: v.query, limit: 5, allow_cloud: false } }];",
)
sub(
    g,
    "Search",
    "hyhSearxngSrch01",
    onError="continueErrorOutput",
    alwaysOutputData=True,
)
g.x -= 440
code(
    g,
    "Collect Input",
    f"const v = {GV};\n"
    "return [{ json: { query: v.query, crawler: v.crawler, max_urls: v.max_urls, "
    "allow_cloud: false } }];",
    y=200,
)
sub(
    g,
    "Search And Collect",
    "hyhSearchCollect",
    y=200,
    onError="continueErrorOutput",
    alwaysOutputData=True,
)
code(
    g,
    "Shape Reply",
    r"""
// The child's typed outcomes decide the recorded state; never headers, tokens or credentials.
const rows = $input.all().map((i) => i.json).filter((r) => Object.keys(r).length);
const OK = ['SUCCEEDED', 'NO_RESULTS'];
const outcomes = rows.map((r) => r.outcome ?? 'UNKNOWN_OUTCOME');
let state = 'SUCCEEDED';
let result_outcome = outcomes.includes('SUCCEEDED') ? 'SUCCEEDED' : 'NO_RESULTS';
const bad = outcomes.find((o) => !OK.includes(o));
if (outcomes.includes('UNKNOWN_OUTCOME')) { state = 'UNKNOWN'; result_outcome = 'UNKNOWN_OUTCOME'; }
else if (bad && !outcomes.includes('SUCCEEDED')) { state = 'FAILED'; result_outcome = bad; }
const strip = (o) => Object.fromEntries(Object.entries(o).filter(([k]) => !/token|authorization|cookie|secret|key$/i.test(k)));
const results = rows.filter((r) => OK.includes(r.outcome))
  .flatMap((r) => (Array.isArray(r.results) ? r.results : Array.isArray(r.pages) ? r.pages : [r]))
  .map(strip).slice(0, 20);
const v = $('Validate').first().json;
const ids = [...new Set(rows.map((r) => r.diagnostic_id).filter(Boolean))];
return [{ json: { outcome: state === 'SUCCEEDED' ? 'ok' : 'error', state, result_outcome,
  consumer: v.consumer, idempotency_key: v.idempotency_key, diagnostic_ids: ids, results } }];
""",
)
SETTLE = """
-- Only an ACCEPTED row moves; an UNKNOWN or expired one stays UNKNOWN.
SELECT agent_gateway.settle($1, $2, $3, $4, $5) AS settled;
"""
sql(
    g,
    "Settle Result",
    SETTLE,
    f"={{{{ {GV}.consumer }}}},{{{{ {GV}.idempotency_key }}}},{{{{ $json.state }}}},"
    "{{ $json.result_outcome }},{{ $json.diagnostic_ids.join(',') }}",
)
reply(
    g,
    "Reply 200",
    200,
    "={{ JSON.stringify({ ...$('Shape Reply').first().json, recorded_state: $json.settled }) }}",
)
g.x -= 660
code(
    g,
    "Typed Error",
    r"""
// The child failed: keep the typed reason and the gate diagnostic id. Only a
// typed failure proves the child stopped; anything else may have run.
const e = $input.first().json;
const m = String(e.error?.message ?? e.message ?? 'UNCLASSIFIED');
const id = (m.match(/[0-9a-f]{32}/) || [null])[0];
const cls = (m.match(/\b[A-Z][A-Z_]{3,}\b/) || ['UNCLASSIFIED'])[0];
const state = ['UNKNOWN_OUTCOME', 'UNCLASSIFIED'].includes(cls) ? 'UNKNOWN' : 'FAILED';
return [{ json: { outcome: 'error', state, failure_class: cls, diagnostic_id: id } }];
""",
    y=400,
)
sql(
    g,
    "Settle Error",
    SETTLE,
    f"={{{{ {GV}.consumer }}}},{{{{ {GV}.idempotency_key }}}},{{{{ $json.state }}}},"
    "{{ $json.failure_class }},{{ $json.diagnostic_id ?? '' }}",
    y=400,
)
reply(
    g,
    "Reply 502",
    502,
    "={{ JSON.stringify({ ...$('Typed Error').first().json, recorded_state: $json.settled }) }}",
    y=400,
)
g.link("Validate", "Is Status?")
g.link("Validate", "Reply 400", 1)
g.chain("Is Status?", "Lookup Status", "Status Found?", "Reply Status")
g.link("Status Found?", "Reply 404", 1)
g.link("Is Status?", "Accept Request", 1)
g.chain("Accept Request", "Accepted?", "Search Only?", "Search Input", "Search")
g.link("Accepted?", "Reply 409", 1)
g.link("Search Only?", "Collect Input", 1)
g.link("Collect Input", "Search And Collect")
for child in ("Search", "Search And Collect"):
    g.link(child, "Shape Reply")
    g.link(child, "Typed Error", 1)
g.chain("Shape Reply", "Settle Result", "Reply 200")
g.chain("Typed Error", "Settle Error", "Reply 502")

for fname, flow in (
    ("searxng-search.json", s.dump("hyhSearxngSrch01", "Search Tools: Web Search", 60)),
    (
        "firecrawl-collect.json",
        f.dump("hyhFirecrawlCol1", "Search Tools: Firecrawl", 180),
    ),
    (
        "crawl4ai-collect.json",
        c.dump("hyhCrawl4aiColl1", "Search Tools: Crawl4AI Crawl", 45),
    ),
    (
        "search-and-collect.json",
        a.dump("hyhSearchCollect", "Search Tools: Search And Collect", 300),
    ),
    # 170 s, shorter than the child's 300 s: an unsettled row turns UNKNOWN
    # after 15 minutes in agent-gateway.sql and is never run again.
    (
        "agent-gateway.json",
        g.dump("hyhAgentGateway1", "Search Tools: Agent Gateway", 170),
    ),
):
    (OUT / fname).write_text(
        json.dumps(flow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
print("written", OUT)
