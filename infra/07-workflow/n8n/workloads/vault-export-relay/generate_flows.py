"""Generate the vault-export-relay n8n workflows.

Usage: python3 generate_flows.py [OUT_DIR]  (default: this folder). The two JSON
files are generated; edit this file, never the JSON.
"""

import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
RELAY_ID, ALERT_ID = "VaultExportRel01", "VaultRelayAlert1"
FILES_PER_RUN = 40
# No new file is started after 600 s, so that a run ends before its timeout: a read from
# Drive makes two requests that can each hang for the 300 s that n8n allows, and the
# three submissions of 25 s with their pauses take 85 s. The next run starts after 1800 s.
BUDGET_S, TIMEOUT_S = 600, 1500
SETTINGS = {
    "executionOrder": "v1",
    "executionTimeout": TIMEOUT_S,
    "timezone": "Asia/Seoul",
    "saveExecutionProgress": False,
    "saveManualExecutions": False,
    "saveDataErrorExecution": "none",
    "saveDataSuccessExecution": "none",
    "callerPolicy": "workflowsFromSameOwner",
}

# Static data of the relay, kept by n8n after a scheduled run, also a failed one. A Code
# node that throws loses its own changes, so no node here changes it and then throws:
#   sent: {path: sha256} of the rows with a final answer
#   fail: {path: {sha, n, reason, run}} of the rows that failed n runs in a row
#   run: when this run began
#   down: {reason, n, at} for the n runs in a row without the manifest or the Gateway
#   told: {entry: time} of the problems that failed a run in the last day
# Losing it is harmless: the Gateway answers `duplicate`. Whole objects are put back,
# because only a changed top level is sure to be stored.
STATE = r"""
const st = $getWorkflowStaticData('global');
const noteFailure = (row, reason) => {
  const old = (st.fail ?? {})[row.path];
  const n = old?.sha === row.sha256 ? old.n + 1 : 1;
  st.fail = { ...st.fail, [row.path]: { sha: row.sha256, n, reason, run: /^[A-Za-z0-9-]{1,128}$/.test(row.run_id) ? row.run_id : `line-${row.line}` } };
};
const noteDown = (reason) => { st.down = { reason, n: (st.down?.n ?? 0) + 1, at: Date.now() }; };
"""

# One item: the rows that are new. A row without a file ID waits for the script.
READ_MANIFEST = (
    STATE
    + r"""
const COLUMNS = ['path', 'run_id', 'doc_id', 'doc_modified', 'exported_at', 'sha256', 'export_file_id'];
const parse = (text) => {
  const rows = [];
  let row = [], cell = '', quoted = false;
  for (let i = 0; i < text.length; i += 1) {
    const c = text[i];
    if (quoted) {
      if (c !== '"') cell += c;
      else if (text[i + 1] === '"') { cell += '"'; i += 1; } else quoted = false;
    } else if (c === '"') quoted = true;
    else if (c === ',') { row.push(cell); cell = ''; }
    else if (c === '\n') { row.push(cell.replace(/\r$/, '')); rows.push(row); row = []; cell = ''; }
    else cell += c;
  }
  if (cell || row.length) { row.push(cell.replace(/\r$/, '')); rows.push(row); }
  return quoted ? null : rows.filter((r) => r.some((v) => v.trim()));
};
st.run = Date.now();
const stop = (reason) => { noteDown(reason); return [{ json: { rows: [] } }]; };
if (!$input.first()?.binary?.data) return stop('manifest_unreadable');
const table = parse((await this.helpers.getBinaryDataBuffer(0, 'data')).toString('utf8').replace(/^\uFEFF/, ''));
const head = table?.[0]?.map((v) => v.trim()) ?? [];
// A half written file must not look like an empty one.
if (COLUMNS.some((c) => !head.includes(c))) return stop('manifest_changed');
// Losing every row at once is a fault of the export and no reason to forget.
if (table.length === 1 && Object.keys(st.sent ?? {}).length) return stop('manifest_empty');
if (/^manifest/.test(st.down?.reason ?? '')) st.down = null;
// The last row of a path counts.
const byPath = new Map(table.slice(1).map((r, i) => {
  const row = Object.fromEntries(COLUMNS.map((c) => [c, (r[head.indexOf(c)] ?? '').trim()]));
  row.sha256 = row.sha256.toLowerCase();
  return [row.path || `row-${i + 2}`, { ...row, path: row.path || `row-${i + 2}`, named: row.path !== '', line: i + 2 }];
}));
const keep = (o, still) => Object.fromEntries(Object.entries(o ?? {}).filter(([path, v]) => byPath.has(path) && still(byPath.get(path), v)));
st.sent = keep(st.sent, () => true);
// A failure ends with its version: corrected, taken back or waiting for the script.
st.fail = keep(st.fail, (row, f) => f.sha === row.sha256 && row.export_file_id !== '' && st.sent[row.path] !== row.sha256);
const rows = [];
for (const row of byPath.values()) {
  if (!row.export_file_id || st.sent[row.path] === row.sha256) continue;
  // Only the letters of the run ID are checked: repeats and older forms are welcome.
  const valid = row.named && row.path.length <= 300 && !/[\u0000-\u001f\\]|(^|\/)\.\.?(\/|$)|^\//.test(row.path)
    && /^[A-Za-z0-9-]{1,128}$/.test(row.run_id) && /^[A-Za-z0-9_-]{10,128}$/.test(row.doc_id)
    && /^[A-Za-z0-9_-]{10,128}$/.test(row.export_file_id) && /^[0-9a-f]{64}$/.test(row.sha256)
    && !Number.isNaN(Date.parse(row.doc_modified)) && /(Z|[+-]\d\d:\d\d)$/.test(row.doc_modified);
  if (!valid) noteFailure(row, 'bad_row');
  else if (row.path.split('/').at(-1) !== `${row.run_id}.md`) noteFailure(row, 'name_mismatch');
  else rows.push(row);
}
return [{ json: { rows } }];
"""
)

# Rows that failed before come last, so they cannot keep new ones out.
PICK_FILES = r"""
const fail = $getWorkflowStaticData('global').fail ?? {};
const tries = (r) => fail[r.path]?.n ?? 0;
return $input.first().json.rows.toSorted((a, b) => tries(a) - tries(b)).slice(0, __LIMIT__).map((json) => ({ json }));
"""

# The nodes of the loop run once for each file, so the run index names it.
READ_FILE = r"""
const row = $('Pick Files').all()[$runIndex].json;
if (!$input.first()?.binary?.data) return [{ json: { row, content: '', problem: 'file_unreadable' } }];
// The ID leads to the file, and its name must be the one of the round.
if ($input.first().binary.data.fileName !== `${row.run_id}.md`) return [{ json: { row, content: '', problem: 'name_mismatch' } }];
const content = (await this.helpers.getBinaryDataBuffer(0, 'data')).toString('utf8');
return [{ json: { row, content, problem: content.trim() ? '' : 'file_empty' } }];
"""

# The hash is taken of the text that is sent, as the Gateway does.
CHECK_FILE = r"""
const { row, content, problem, actual } = $input.first().json;
const { path, run_id, doc_id, doc_modified, sha256 } = row;
const payload = { path, run_id, doc_id, doc_modified, sha256, content };
const reason = problem || (actual !== sha256 ? 'hash_mismatch' : Buffer.byteLength(JSON.stringify(payload)) > 1048576 ? 'too_large' : '');
return [{ json: { row, reason, send: reason === '', payload: reason ? null : payload } }];
"""

# Each of the four states is final. A refusal of one report concerns its row; anything
# else ends the run, because the next file would probably fail too. It is noted for the
# row as well: if one report breaks the Gateway, it goes last and the others pass.
RECORD_ANSWER = (
    STATE
    + r"""
const FINAL = ['accepted', 'duplicate', 'superseded', 'held'];
const { row, reason, send } = $('Check File').last().json;
let go = (Date.now() - Date.parse($('Every Half Hour').first().json.timestamp)) / 1000 < __BUDGET__;
if (!send) noteFailure(row, reason);
else {
  const r = $input.first().json;
  const e = r.error;
  const code = Number(r.statusCode ?? e?.httpCode ?? e?.status ?? e?.statusCode ?? /^(\d{3})\b/.exec(e?.message ?? e ?? '')?.[1]) || 0;
  const body = r.body && typeof r.body === 'object' ? r.body : {};
  if (!e && code >= 200 && code < 300 && FINAL.includes(body.result)) {
    st.sent = { ...st.sent, [row.path]: row.sha256 };
    st.fail = Object.fromEntries(Object.entries(st.fail ?? {}).filter(([path]) => path !== row.path));
    st.down = null;
  } else if (code >= 400 && code < 500 && ![401, 403, 404, 408, 429].includes(code)) {
    noteFailure(row, `refused_${code}`);
    st.down = null;
  } else {
    noteDown(`gateway_${code || 'no_answer'}`);
    noteFailure(row, `gateway_${code || 'no_answer'}`);
    go = false;
  }
}
return [{ json: { go } }];
"""
)

# Execution data is not stored, so a problem must fail the run to be seen. The message
# holds run IDs and codes only. What often mends itself is told when it lasts, and a
# problem that stays fails one run a day, not every run.
REPORT = r"""
const st = $getWorkflowStaticData('global');
const PATIENCE = { hash_mismatch: 3, file_unreadable: 3, file_empty: 3 };
// An outage that this run did not meet is over, or nobody knows.
if (st.down && st.down.at < st.run) st.down = null;
const found = Object.values(st.fail ?? {}).filter((f) => f.n >= (f.reason.startsWith('gateway_') ? 3 : PATIENCE[f.reason] ?? 1))
  .map((f) => `${f.run}:${f.reason}:${/^[0-9a-f]{64}$/.test(f.sha) ? f.sha.slice(0, 8) : 'none'}`);
// A refused token does not mend itself.
if (st.down && (st.down.n >= 2 || /_40[13]$/.test(st.down.reason))) found.unshift(`relay:${st.down.reason}:none`);
const now = Date.now();
st.told = Object.fromEntries(Object.entries(st.told ?? {}).filter(([, at]) => now - at < 24 * 3600 * 1000 - 60 * 1000));
const fresh = found.filter((e) => !(e in st.told)).slice(0, 20);
st.told = { ...st.told, ...Object.fromEntries(fresh.map((e) => [e, now])) };
return fresh.length ? [{ json: { message: `VAULT_RELAY ${fresh.join(' ')}` } }] : [];
"""

# Tell each entry once a day until it is solved: a missed alert must not let a report
# leave the archive. The relay already spaces its own entries; 23 hours leave room for
# a late alert. A run that broke in another way has no entries and is told as such.
NEW_PROBLEMS = r"""
const st = $getWorkflowStaticData('global');
const now = Date.now();
st.told = Object.fromEntries(Object.entries(st.told ?? {}).filter(([, at]) => now - at < 23 * 3600 * 1000));
const message = String($('Relay Failed').first().json.execution?.error?.message ?? '');
const entries = (/VAULT_RELAY (.+)$/s.exec(message)?.[1] ?? '').split(' ').filter((e) => /^[A-Za-z0-9-]{1,128}:[a-z0-9_]{1,40}:([0-9a-f]{8}|none)$/.test(e));
const fresh = [...new Set(entries.length ? entries : ['relay:run_failed:none'])].filter((e) => !(e in st.told));
if (!fresh.length) return [];
const WORDS = {
  bad_row: '목록의 행이 올바르지 않음', name_mismatch: '파일 이름이 회차 키와 다름', file_unreadable: '파일을 읽지 못함', file_empty: '파일이 비어 있음',
  hash_mismatch: '파일과 목록의 sha256이 계속 다름', too_large: '1 MiB를 넘음', manifest_unreadable: '목록을 읽지 못함',
  manifest_changed: '목록의 열이 다름', manifest_empty: '목록이 비어 있음', run_failed: '실행이 중간에 실패함',
};
const text = ['보고서 vault 전달 실패', ...fresh.map((e) => {
  const [run, reason] = e.split(':');
  const word = WORDS[reason] ?? (reason.startsWith('refused_') ? `Gateway가 거부함(${reason.slice(8)})` : `Gateway 응답 이상(${reason.replace('gateway_', '')})`);
  return `- ${run === 'relay' ? '중계 전체' : run}: ${word}`;
})].join('\n').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
return [{ json: { chat_id: $input.first().json.chat_id, text, keys: fresh } }];
"""

# A definite failure is told again by the next failed run, a day later. An unclear one may have
# arrived, so it counts as told.
REMEMBER_TOLD = r"""
const r = $input.first().json;
const e = typeof r.error === 'string' ? r.error : String(r.error?.message ?? '');
if (/Bad Request|Unauthorized|Forbidden|Not Found|Too Many Requests|\b4\d\d\b|ECONNREFUSED|ENOTFOUND|EAI_AGAIN|EHOSTUNREACH|ENETUNREACH/i.test(e)) {
  throw new Error('VAULT_RELAY_ALERT not sent');
}
const st = $getWorkflowStaticData('global');
st.told = { ...st.told, ...Object.fromEntries($('New Problems').first().json.keys.map((key) => [key, Date.now()])) };
return [];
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


def sql(name, x, query):
    params = {"operation": "executeQuery", "query": query, "options": {}}
    return node(name, "postgres", 2.9, x, params, executeOnce=True)


def download(name, x, file_id):
    # One try: a read has no time limit of its own here, and the next run reads again.
    return node(
        name,
        "googleDrive",
        3,
        x,
        {
            "authentication": "serviceAccount",
            "resource": "file",
            "operation": "download",
            "fileId": {"__rl": True, "mode": "id", "value": file_id},
            "options": {"binaryPropertyName": "data"},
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


def flow(wid, name, nodes, connections, **settings):
    return {
        "id": wid,
        "name": name,
        "nodes": nodes,
        "connections": connections,
        "active": False,
        "settings": {**SETTINGS, **settings},
        "pinData": {},
    }


relay = flow(
    RELAY_ID,
    "Vault Export: Relay",
    [
        node(
            "Every Half Hour",
            "scheduleTrigger",
            1.2,
            0,
            {
                "rule": {
                    "interval": [
                        {"field": "cronExpression", "expression": "5,35 * * * *"}
                    ]
                }
            },
        ),
        sql(
            "Setting",
            200,
            "SELECT manifest_file_id FROM vault_relay.setting WHERE enabled;",
        ),
        download("Get Manifest", 400, "={{ $json.manifest_file_id }}"),
        code("Read Manifest", 600, READ_MANIFEST),
        code("Pick Files", 800, fill(PICK_FILES, LIMIT=FILES_PER_RUN)),
        node(
            "Loop Over Files",
            "splitInBatches",
            3,
            1000,
            {"batchSize": 1, "options": {}},
        ),
        download("Get File", 1200, "={{ $json.export_file_id }}"),
        code("Read File", 1400, READ_FILE),
        node(
            "Hash Text",
            "crypto",
            2,
            1600,
            {
                "action": "hash",
                "type": "SHA256",
                "value": "={{ $json.content || ' ' }}",
                "dataPropertyName": "actual",
                "encoding": "hex",
            },
        ),
        code("Check File", 1800, CHECK_FILE),
        when("Send It?", 2000, "={{ $json.send }}"),
        # neverError: an answer is never tried again here, only a failed connection is. A
        # row without a final answer, also after a 503, goes out again in the next run.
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
        code("Record Answer", 2400, fill(RECORD_ANSWER, BUDGET=BUDGET_S)),
        when("Go On?", 2600, "={{ $json.go }}"),
        # Below the loop: n8n finishes the upper branch first.
        code("Report Problems", 800, REPORT, y=400),
        node(
            "Fail The Run",
            "stopAndError",
            1,
            1000,
            {"errorType": "errorMessage", "errorMessage": "={{ $json.message }}"},
            400,
        ),
    ],
    connect(
        ("Every Half Hour", 0, "Setting"),
        ("Setting", 0, "Get Manifest"),
        ("Get Manifest", 0, "Read Manifest"),
        ("Read Manifest", 0, "Pick Files"),
        ("Read Manifest", 0, "Report Problems"),
        ("Pick Files", 0, "Loop Over Files"),
        ("Loop Over Files", 1, "Get File"),
        ("Get File", 0, "Read File"),
        ("Read File", 0, "Hash Text"),
        ("Hash Text", 0, "Check File"),
        ("Check File", 0, "Send It?"),
        ("Send It?", 0, "Submit"),
        ("Send It?", 1, "Record Answer"),
        ("Submit", 0, "Record Answer"),
        ("Record Answer", 0, "Go On?"),
        ("Go On?", 0, "Loop Over Files"),
        ("Report Problems", 0, "Fail The Run"),
    ),
    errorWorkflow=ALERT_ID,
)

alert = flow(
    ALERT_ID,
    "Vault Export: Relay Alert",
    [
        node("Relay Failed", "errorTrigger", 1, 0, {}),
        # The chat of the alert for missing rounds. No row while it is held.
        sql(
            "Chat",
            200,
            "SELECT d.chat_id FROM research_mail.telegram_destination d, research_mail.telegram_channel c\n"
            " WHERE d.job_id = 'drive-missing' AND d.enabled AND c.channel = 'telegram' AND c.enabled;",
        ),
        code("New Problems", 400, NEW_PROBLEMS),
        node(
            "Send Telegram",
            "telegram",
            1.2,
            600,
            {
                "resource": "message",
                "operation": "sendMessage",
                "chatId": "={{ $json.chat_id }}",
                "text": "={{ $json.text }}",
                # The text is escaped; without a mode n8n sends Markdown.
                "additionalFields": {
                    "appendAttribution": False,
                    "disable_web_page_preview": True,
                    "parse_mode": "HTML",
                },
            },
            onError="continueErrorOutput",
            retryOnFail=False,
        ),
        code("Remember Told", 800, REMEMBER_TOLD),
    ],
    connect(
        ("Relay Failed", 0, "Chat"),
        ("Chat", 0, "New Problems"),
        ("New Problems", 0, "Send Telegram"),
        ("Send Telegram", 0, "Remember Told"),
        ("Send Telegram", 1, "Remember Told"),
    ),
)

for fname, wf in (
    ("vault-export-relay.json", relay),
    ("vault-export-alert.json", alert),
):
    (OUT / fname).write_text(
        json.dumps(wf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
print("written", OUT)
