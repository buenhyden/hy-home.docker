"""Generate the general-mail sender n8n workflow (E-EMAIL stage 2, SPEC-0276 TSK-0046).

Usage: python3 generate_flow.py [OUT_DIR]  (default: this folder). The JSON is
generated; edit this file, never the JSON. Patterns follow
../research-mail/generate_flows.py: no credential in the JSON (the owner binds
the existing SMTP credential and the sending role's Postgres credential at
import), no saved execution data, inactive.
"""

import itertools
import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
SETTINGS = {
    "executionOrder": "v1",
    # Bounds the run. A send cut off here stays `sending`; the next claim
    # closes it as unknown (execution_timeout) after 600 s, never resent.
    "executionTimeout": 300,
    "saveExecutionProgress": False,
    "saveManualExecutions": False,
    "saveDataErrorExecution": "none",
    "saveDataSuccessExecution": "none",
    "callerPolicy": "workflowsFromSameOwner",
}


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


def sql(name, x, query, params):
    # 2.8+: each {{ }} is one bind value, so commas in data never split it.
    return node(
        name,
        "postgres",
        2.9,
        x,
        {
            "operation": "executeQuery",
            "query": query.strip(),
            "options": {"queryReplacement": params},
        },
    )


# The run's execution id is its generation: record() lands only on the row
# this run's claim() marked sending, so a late answer of another run changes
# nothing. ponytail: one request per run (every 10 minutes, at most 144 a day,
# above the 50/day budget); loop with Loop Over Items if a backlog appears.
CLAIM = r"""
SELECT request_id::text AS request_id, to_address, from_address, subject, body_text,
       attempts, $1::bigint::text AS generation
FROM general_mail.claim($1::bigint);
"""

CLAIMED = r"""
// Postgres answers an empty claim with a status item; only a claimed request
// with one address goes on to the SMTP node.
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
return $input.all().filter((i) => UUID.test(i.json.request_id ?? '') && typeof i.json.to_address === 'string'
  && !/[,;\s]/.test(i.json.to_address));
"""

CLASSIFY = r"""
// accepted with a receipt -> sent. A failure the SMTP client reports before the
// server took the message (connect, DNS, TLS, greeting, a 4xx) is definite:
// deferred, failed on the third attempt. A 5xx or a refused login is final.
// Anything else, above all a timeout or a dropped connection after DATA, is
// unknown: never resent automatically and never handed to Telegram.
const m = $('Claimed Request').last().json;
const reply = (e) => Number((e.match(/(?:^|:\s+)([2-5]\d\d)(?=[\s-])/) ?? [])[1] ?? 0);
return $input.all().map((item) => {
  const r = item.json;
  const e = typeof r.error === 'string' ? r.error : typeof r.error?.message === 'string' ? r.error.message : '';
  const receipt = typeof r.messageId === 'string' ? r.messageId.replace(/,/g, '').slice(0, 998) : '';
  let state;
  let reason = '';
  if (!e && Array.isArray(r.accepted) && r.accepted.length === 1 && (r.rejected ?? []).length === 0) {
    [state, reason] = receipt ? ['sent', ''] : ['unknown', 'smtp_no_receipt'];
  } else if (/ETIMEDOUT|timeout/i.test(e)) {
    [state, reason] = ['unknown', 'smtp_unknown'];
  } else if (reply(e) >= 500 || /EAUTH|Invalid login/i.test(e)) {
    [state, reason] = ['failed', 'smtp_5xx'];
  } else if (reply(e) >= 400 || /ECONNREFUSED|ENOTFOUND|EAI_AGAIN|EHOSTUNREACH|ENETUNREACH|Greeting never received|certificate|self[- ]signed/i.test(e)) {
    [state, reason] = [m.attempts >= 3 ? 'failed' : 'deferred', 'smtp_definite'];
  } else {
    [state, reason] = ['unknown', 'smtp_unknown'];
  }
  return { json: { request_id: m.request_id, generation: m.generation, state, reason, receipt: state === 'sent' ? receipt : '' } };
});
"""

# The receipt is stored only as its SHA-256 (smtp:<hex>).
RECORD = r"""
SELECT request_id::text AS request_id, state
FROM general_mail.record($1::uuid, $2::bigint, $3, $4,
  CASE WHEN $5 <> '' THEN 'smtp:' || encode(sha256(convert_to($5, 'UTF8')), 'hex') END, NULL);
"""

nodes = [
    node(
        "Every 10 Minutes",
        "scheduleTrigger",
        1.2,
        0,
        {"rule": {"interval": [{"field": "minutes", "minutesInterval": 10}]}},
    ),
    sql("Claim Request", 200, CLAIM, "={{ $execution.id }}"),
    code("Claimed Request", 400, CLAIMED),
    node(
        "Send Email",
        "emailSend",
        2.1,
        600,
        {
            "fromEmail": "={{ $json.from_address }}",
            "toEmail": "={{ $json.to_address }}",
            "subject": "={{ $json.subject }}",
            "emailFormat": "text",
            "text": "={{ $json.body_text }}",
            "options": {"appendAttribution": False, "allowUnauthorizedCerts": False},
        },
        onError="continueErrorOutput",
        retryOnFail=False,
    ),
    code("Classify Send", 800, CLASSIFY),
    sql(
        "Record Result",
        1000,
        RECORD,
        "={{ $json.request_id }},{{ $json.generation }},{{ $json.state }},{{ $json.reason }},{{ $json.receipt }}",
    ),
]
connections = {}
for a, b in itertools.pairwise(
    [
        "Every 10 Minutes",
        "Claim Request",
        "Claimed Request",
        "Send Email",
        "Classify Send",
        "Record Result",
    ]
):
    connections.setdefault(a, {"main": [[]]})["main"][0].append(
        {"node": b, "type": "main", "index": 0}
    )
connections["Send Email"]["main"].append(
    [{"node": "Classify Send", "type": "main", "index": 0}]
)

flow = {
    "id": "GeneralMailSend1",
    "name": "General Mail: Send",
    "nodes": nodes,
    "connections": connections,
    "active": False,
    "settings": SETTINGS,
    "pinData": {},
}
(OUT / "general-mail-send.json").write_text(
    json.dumps(flow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print("written", OUT)
