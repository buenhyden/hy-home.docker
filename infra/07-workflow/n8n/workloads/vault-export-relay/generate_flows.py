"""Generate the vault-export-relay n8n workflow.

Usage: python3 generate_flows.py [OUT_DIR]  (default: this folder). The JSON is
generated; edit this file, never the JSON. The ledger of the drive-briefing workload
holds what is due and what became of it; this flow keeps nothing itself.
"""

import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
# The windows of the briefing flow, three minutes later, so that a run finds the reports
# that the briefing flow has just stored. The one at night would miss them otherwise.
WINDOWS = (
    "8-58/10 7-10 * * *",
    "8-58/10 13-14 * * *",
    "8-58/10 19-20 * * *",
    "8-18/10 23 * * *",
)
REPORTS_PER_RUN = 40
# No new report is started after 300 s. One report takes 145 s at worst: two reads of
# 30 s and three submissions of 25 s with 5 s between them. Runs are 600 s apart.
BUDGET_S, TIMEOUT_S = 300, 540
SETTINGS = {
    "executionOrder": "v1",
    "executionTimeout": TIMEOUT_S,
    "timezone": "Asia/Seoul",
    "saveExecutionProgress": False,
    "saveManualExecutions": False,
    "saveDataErrorExecution": "none",
    "saveDataSuccessExecution": "none",
    "callerPolicy": "workflowsFromSameOwner",
    "errorWorkflow": "OpsErrorAlert001",
}
DRIVE = "https://www.googleapis.com/drive/v3/files/"

# Google answers 403 for a document that is not shared, and also for a rate limit or an
# API that is switched off. Only the first concerns the report.
DENIED = r"""
const denied = (code, body) => code === 404 || (code === 403 && /^(insufficientFilePermissions|cannotExportFile|exportSizeLimitExceeded|cannotDownloadFile)$/.test(body?.error?.errors?.[0]?.reason ?? ''));
"""

# The nodes of the loop run once for each report, so the run index names it. A verdict
# ends the way of a report: same, again, refused or down (see record_export).
CHECK_INFO = (
    DENIED
    + r"""
const report = $('Due Reports').all()[$runIndex].json;
const r = $input.first().json;
const code = Number(r.statusCode) || 0;
const info = r.body && typeof r.body === 'object' ? r.body : {};
const out = (verdict, error = '') => [{ json: { report, modified: String(info.modifiedTime ?? ''), fetch: verdict === '', verdict, error } }];
if (denied(code, info)) return out('again', 'doc_unreadable');
if (code !== 200) return out('down', `drive_${code || 'no_answer'}`);
if (info.trashed || info.mimeType !== 'application/vnd.google-apps.document' || Number.isNaN(Date.parse(info.modifiedTime))) return out('again', 'doc_unusable');
return out(['done', 'failed'].includes(report.export_state) && report.doc_modified === info.modifiedTime ? 'same' : '');
"""
)

READ_TEXT = (
    DENIED
    + r"""
const { report, modified } = $('Check Info').last().json;
const r = $input.first().json;
const code = Number(r.statusCode) || 0;
const text = typeof r.data === 'string' ? r.data : typeof r.body === 'string' ? r.body : '';
let answer = {};
try { if (code >= 400) answer = JSON.parse(text); } catch {}
const [verdict, error] = denied(code, answer) ? ['again', 'doc_unreadable'] : code !== 200 ? ['down', `drive_${code || 'no_answer'}`]
  : text.trim() ? ['', ''] : ['again', 'doc_empty'];
return [{ json: { report, modified, text, verdict, error } }];
"""
)

# The folder of the vault for each job. The receiver app keeps the same list and leaves a
# report for another folder waiting.
BUNDLES = {
    "drive-world-news-briefing": "R-World-News-Briefing",
    "drive-it-news-briefing": "R-DevOps-Briefing",
    "drive-business-ideas-briefing": "R-Solo-Business-Ideas-Research",
    "drive-email-dev": "R-Email-Dev-Briefing",
    "drive-jobs-briefing": "R-Job-Briefing",
    "drive-money-briefing": "R-Income-Briefing",
}

# The contract with the Gateway is in this node, in BUNDLES and in Read Answer only
# (openapi-drive-v1.json of the Gateway, tag ingestion-gateway-a864437219).
CHECK_TEXT = r"""
const BUNDLES = __BUNDLES__;
const { report, modified, text, sha256, verdict, error } = $input.first().json;
const bundle = BUNDLES[report.job_id];
const payload = { run_id: report.run_key, bundle, doc_id: report.doc_id, doc_modified: modified,
  source_url: `https://docs.google.com/document/d/${report.doc_id}/edit`, sha256, content: text };
const [end, why] = verdict ? [verdict, error] : !bundle ? ['refused', 'no_bundle'] : sha256 === report.export_sha256 ? ['final', '']
  : Buffer.byteLength(JSON.stringify(payload)) > 1048576 ? ['refused', 'too_large'] : ['', ''];
// Without a folder the document is not to blame, so the next run looks again.
return [{ json: { report, modified: why === 'no_bundle' ? '' : modified, sha256, send: end === '', payload: end ? null : payload, verdict: end, error: why } }];
"""

# Three of the four results are final. A refusal of one report concerns that report, and so
# may a 500, which must not hold up the others. Anything else concerns the Gateway and
# ends the run.
READ_ANSWER = r"""
const FINAL = ['accepted', 'duplicate', 'held'];
const info = $('Check Info').last().json;
const { report, modified, sha256 = '', verdict, error } = info.fetch ? $('Check Text').last().json : info;
let [result, why] = [verdict, error];
if (!result) {
  const r = $input.first().json;
  const code = Number(r.statusCode) || 0;
  if ([200, 201].includes(code) && FINAL.includes(r.body?.result)) result = 'final';
  // The Gateway keeps a newer document of this round, so the one that the tracker names
  // is not in the vault. An edit of the document makes it the newer one.
  else if ([200, 201].includes(code) && r.body?.result === 'superseded') [result, why] = ['refused', 'superseded'];
  else if ([400, 409, 413, 415, 422].includes(code)) [result, why] = ['refused', `refused_${code}`];
  else if (code === 500) [result, why] = ['again', 'gateway_500'];
  else [result, why] = ['down', `gateway_${code || 'no_answer'}`];
}
const inTime = (Date.now() - Date.parse($('In The Windows').first().json.timestamp)) / 1000 < __BUDGET__;
return [{ json: { round_id: report.round_id, run_key: report.run_key, doc_id: report.doc_id, result, sha256: result === 'final' ? sha256 : '',
  modified, error: why, go: result !== 'down' && inTime } }];
"""


def fill(js, **values):
    for key, value in values.items():
        js = js.replace(f"__{key}__", json.dumps(value))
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
    options = {"queryReplacement": params} if params else {}
    params = {"operation": "executeQuery", "query": query, "options": options}
    return node(name, "postgres", 2.9, x, params, y, **extra)


def drive(name, x, path, **response):
    # A credential of its own for HTTP requests, whose only scope is reading.
    return node(
        name,
        "httpRequest",
        4.2,
        x,
        {
            "method": "GET",
            "url": f"={DRIVE}{path}",
            "authentication": "predefinedCredentialType",
            "nodeCredentialType": "googleApi",
            "options": {
                "redirect": {"redirect": {"followRedirects": False}},
                "response": {
                    "response": {"fullResponse": True, "neverError": True, **response}
                },
                "timeout": 30000,
            },
        },
        retryOnFail=False,
        onError="continueRegularOutput",
    )


def when(name, x, expression):
    condition = {
        "id": "yes",
        "leftValue": expression,
        "rightValue": "",
        "operator": {"type": "boolean", "operation": "true", "singleValue": True},
    }
    options = {
        "caseSensitive": True,
        "leftValue": "",
        "typeValidation": "strict",
        "version": 2,
    }
    conditions = {"combinator": "and", "conditions": [condition], "options": options}
    return node(name, "if", 2.2, x, {"conditions": conditions, "options": {}})


def connect(*links):
    out = {}
    for src, index, dst in links:
        main = out.setdefault(src, {"main": []})["main"]
        while len(main) <= index:
            main.append([])
        main[index].append({"node": dst, "type": "main", "index": 0})
    return out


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


relay = flow(
    "VaultExportRel01",
    "Vault Export: Relay",
    [
        node(
            "In The Windows",
            "scheduleTrigger",
            1.2,
            0,
            {
                "rule": {
                    "interval": [
                        {"field": "cronExpression", "expression": e} for e in WINDOWS
                    ]
                }
            },
        ),
        sql(
            "Due Reports",
            200,
            f"SELECT * FROM drive_briefing.due_exports({REPORTS_PER_RUN});",
            executeOnce=True,
        ),
        node(
            "Loop Over Reports",
            "splitInBatches",
            3,
            400,
            {"batchSize": 1, "options": {}},
        ),
        drive(
            "Get Info",
            600,
            "{{ $json.doc_id }}?fields=mimeType,modifiedTime,trashed&supportsAllDrives=true",
            responseFormat="json",
        ),
        code("Check Info", 800, CHECK_INFO),
        when("Changed?", 1000, "={{ $json.fetch }}"),
        drive(
            "Get Text",
            1200,
            "{{ $json.report.doc_id }}/export?mimeType=text%2Fmarkdown",
            responseFormat="text",
            outputPropertyName="data",
        ),
        code("Read Text", 1400, READ_TEXT),
        node(
            "Hash Text",
            "crypto",
            2,
            1600,
            {
                "action": "hash",
                "type": "SHA256",
                "value": "={{ $json.text || ' ' }}",
                "dataPropertyName": "sha256",
                "encoding": "hex",
            },
        ),
        code("Check Text", 1800, fill(CHECK_TEXT, BUNDLES=BUNDLES)),
        when("Send It?", 2000, "={{ $json.send }}"),
        # An answer is never tried again here, only a failed connection is. A report
        # without a final answer, also after a 503, is due again in the next run.
        node(
            "Submit",
            "httpRequest",
            4.2,
            2200,
            {
                "method": "POST",
                "url": "http://blog-ingestion:8787/v1/drive-exports",
                "authentication": "genericCredentialType",
                "genericAuthType": "httpHeaderAuth",
                "sendHeaders": True,
                "headerParameters": {
                    "parameters": [
                        {
                            "name": "Idempotency-Key",
                            "value": "={{ $json.payload.run_id }}:{{ $json.payload.sha256 }}",
                        }
                    ]
                },
                "sendBody": True,
                "specifyBody": "json",
                "jsonBody": "={{ JSON.stringify($json.payload) }}",
                "options": {
                    "redirect": {"redirect": {"followRedirects": False}},
                    "response": {
                        "response": {
                            "fullResponse": True,
                            "neverError": True,
                            "responseFormat": "json",
                        }
                    },
                    "timeout": 25000,
                },
            },
            retryOnFail=True,
            maxTries=3,
            waitBetweenTries=5000,
            onError="continueRegularOutput",
        ),
        code("Read Answer", 2400, fill(READ_ANSWER, BUDGET=BUDGET_S)),
        sql(
            "Record Result",
            2600,
            "SELECT state FROM drive_briefing.record_export($1::uuid, $2, $3, $4, $5, $6, $7);",
            "={{ $json.round_id }},{{ $json.run_key }},{{ $json.doc_id }},{{ $json.result }},"
            "{{ $json.sha256 }},{{ $json.modified }},{{ $json.error }}",
        ),
        when("Go On?", 2800, "={{ $('Read Answer').last().json.go }}"),
        # Below the loop: n8n finishes the upper branch first.
        sql(
            "Problems",
            200,
            "SELECT message FROM drive_briefing.export_problems();",
            y=400,
            executeOnce=True,
        ),
        node(
            "Fail The Run",
            "stopAndError",
            1,
            400,
            {"errorType": "errorMessage", "errorMessage": "={{ $json.message }}"},
            400,
        ),
    ],
    connect(
        ("In The Windows", 0, "Due Reports"),
        ("In The Windows", 0, "Problems"),
        ("Due Reports", 0, "Loop Over Reports"),
        ("Loop Over Reports", 1, "Get Info"),
        ("Get Info", 0, "Check Info"),
        ("Check Info", 0, "Changed?"),
        ("Changed?", 0, "Get Text"),
        ("Changed?", 1, "Read Answer"),
        ("Get Text", 0, "Read Text"),
        ("Read Text", 0, "Hash Text"),
        ("Hash Text", 0, "Check Text"),
        ("Check Text", 0, "Send It?"),
        ("Send It?", 0, "Submit"),
        ("Send It?", 1, "Read Answer"),
        ("Submit", 0, "Read Answer"),
        ("Read Answer", 0, "Record Result"),
        ("Record Result", 0, "Go On?"),
        ("Go On?", 0, "Loop Over Reports"),
        ("Problems", 0, "Fail The Run"),
    ),
)
(OUT / "vault-export-relay.json").write_text(
    json.dumps(relay, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print("written", OUT)
