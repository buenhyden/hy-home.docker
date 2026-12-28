"""Generate the vault-export-relay, study-note-relay and personal-report-relay workflows.

Usage: python3 generate_flows.py [OUT_DIR]  (default: this folder). The JSON is
generated; edit this file, never the JSON. The ledger of the drive-briefing workload
holds what is due and what became of it, and notes.sql does so for the study notes and the
personal reports; the flows keep nothing themselves.
"""

import copy
import json
import sys
from pathlib import Path
from urllib.parse import quote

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
DRIVE = "https://www.googleapis.com/drive/v3/files"
# Every folder that is shared with the service account. One list for each run is enough to
# walk up from a report.
FOLDERS = (
    "?q=mimeType%3D%27application%2Fvnd.google-apps.folder%27%20and%20trashed%3Dfalse"
    "&fields=nextPageToken,files(id,name,parents)&pageSize=1000"
    "&supportsAllDrives=true&includeItemsFromAllDrives=true"
)

# Google answers 403 for a document that is not shared, and also for a rate limit or an
# API that is switched off. Only the first concerns the report.
DENIED = r"""
const denied = (code, body) => code === 404 || (code === 403 && /^(insufficientFilePermissions|cannotExportFile|exportSizeLimitExceeded|cannotDownloadFile)$/.test(body?.error?.errors?.[0]?.reason ?? ''));
"""

# The nodes of the loop run once for each report, so the run index names it. A verdict
# ends the way of a report: same, again, refused or down (see record_export). A folder is
# no part of the document, so a report that is refused for it is looked at in every run.
CHECK_INFO = (
    DENIED
    + r"""
const report = $('Due Reports').all()[$runIndex].json;
const r = $input.first().json;
const code = Number(r.statusCode) || 0;
const info = r.body && typeof r.body === 'object' ? r.body : {};
const out = (verdict, error = '') => [{ json: { report, modified: /^(archived|folder_unknown)$/.test(error) ? '' : String(info.modifiedTime ?? ''), fetch: verdict === '', verdict, error } }];
if (denied(code, info)) return out('again', 'doc_unreadable');
if (code !== 200) return out('down', `drive_${code || 'no_answer'}`);
if (info.trashed || info.mimeType !== 'application/vnd.google-apps.document' || Number.isNaN(Date.parse(info.modifiedTime))) return out('again', 'doc_unusable');
if (['done', 'failed'].includes(report.export_state) && report.doc_modified === info.modifiedTime) return out('same');
// The receiver cannot see the folder, so an archived report has to stop here.
const list = $('List Folders').first().json;
const listed = Number(list.statusCode) || 0;
if (listed !== 200 || !Array.isArray(list.body?.files) || list.body.nextPageToken) return out('down', listed === 200 ? 'drive_folders_incomplete' : `drive_folders_${listed || 'no_answer'}`);
const folders = new Map(list.body.files.map((f) => [f.id, f]));
let folder = folders.get(info.parents?.[0]);
if (!folder) return out('refused', 'folder_unknown');
for (let n = 0; folder && n < 50; n += 1) {
  if (folder.name === '_archive') return out('refused', 'archived');
  folder = folders.get(folder.parents?.[0]);
}
return out('');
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
# (openapi-drive-v1.json of the Gateway, tag ingestion-gateway-a7be17e694).
CHECK_TEXT = r"""
const BUNDLES = __BUNDLES__;
const { report, modified, text, sha256, verdict, error } = $input.first().json;
const bundle = BUNDLES[report.job_id];
const payload = { run_id: report.run_key, bundle, doc_id: report.doc_id, doc_modified: modified,
  source_url: `https://docs.google.com/document/d/${report.doc_id}/edit`, sha256, content: text };
// The first line names the key of the round log. The Gateway refuses another key, but it
// takes a report that names none.
const first = String(text ?? '').replace(/^\uFEFF/, '').trimStart().split(/[\r\n]/, 1)[0].slice(0, 300).replace(/[\\*`]/g, '');
const stated = /^run_id:\s*([\w-]+)/.exec(first)?.[1] ?? '';
const [end, why] = verdict ? [verdict, error] : !bundle ? ['refused', 'no_bundle']
  : stated !== report.run_key ? ['refused', stated ? 'wrong_run_id' : 'no_run_id'] : sha256 === report.export_sha256 ? ['final', '']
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
let [result, why, answer] = [verdict, error, ''];
if (!result) {
  const r = $input.first().json;
  const code = Number(r.statusCode) || 0;
  if ([200, 201].includes(code) && FINAL.includes(r.body?.result)) [result, answer] = ['final', r.body.result];
  // The Gateway keeps a newer document of this key, so the one that the tracker names is
  // not in the vault. An edit of the document makes it the newer one.
  else if ([200, 201].includes(code) && r.body?.result === 'superseded') [result, why] = ['refused', 'superseded'];
  else if (code === 400 && r.body?.error === 'RUN_ID_MISMATCH') [result, why] = ['refused', 'wrong_run_id'];
  else if ([400, 409, 413, 415, 422].includes(code)) [result, why] = ['refused', `refused_${code}`];
  else if (code === 500) [result, why] = ['again', 'gateway_500'];
  else [result, why] = ['down', `gateway_${code || 'no_answer'}`];
}
const inTime = (Date.now() - Date.parse($('In The Windows').first().json.timestamp)) / 1000 < __BUDGET__;
return [{ json: { report_id: report.report_id, run_key: report.run_key, doc_id: report.doc_id, result, answer, sha256: result === 'final' ? sha256 : '',
  modified, error: why, go: result !== 'down' && inTime } }];
"""


# The Gateway tells only by its metrics how many reports the receiver took, and the receiver
# tells by a signal how its daily backup went. n8n cannot reach either, so one query of
# Prometheus gives them all, each under its name. A daily value is no present one there, so
# the last one of 14 days counts; Prometheus keeps 15.
VAULT_STATE = " or ".join(
    f'label_replace(max({series}), "of", "{name}", "", "")'
    for name, series in {
        "written": 'blog_ingestion_drive_exports{state="written"}',
        "stalled": "last_over_time(blog_receiver_backup_stalled_notes[14d])",
        "outcome": "last_over_time(blog_receiver_backup_last_outcome[14d])",
        "backup": "last_over_time(blog_receiver_backup_last_run_timestamp_seconds[14d])",
    }.items()
)
READ_VAULT = r"""
const found = new Map(($input.first().json.body?.data?.result ?? []).map((r) => [r.metric?.of, r.value?.[1]]));
const count = (name) => (/^\d{1,9}$/.test(found.get(name) ?? '') ? found.get(name) : '');
// 0 to 4 are the outcomes of a backup; any other number is an unknown one, not no news.
const ended = found.get('outcome') ?? 'NaN';
const outcome = /^[0-4]$/.test(ended) ? ended : ended === 'NaN' ? '' : '-1';
const at = Number(found.get('backup') ?? NaN) * 1000;
return [{ json: { written: count('written'), stalled: count('stalled'), outcome, backup: at > 0 && at < 253402300800000 ? new Date(at).toISOString() : '' } }];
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


def drive(name, x, path, once=False, **response):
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
        **({"executeOnce": True} if once else {}),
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
        drive("List Folders", 300, FOLDERS, once=True, responseFormat="json"),
        code("Each Report", 350, "return $('Due Reports').all();"),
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
            "/{{ $json.doc_id }}?fields=mimeType,modifiedTime,trashed,parents&supportsAllDrives=true",
            responseFormat="json",
        ),
        code("Check Info", 800, CHECK_INFO),
        when("Changed?", 1000, "={{ $json.fetch }}"),
        drive(
            "Get Text",
            1200,
            "/{{ $json.report.doc_id }}/export?mimeType=text%2Fmarkdown",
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
            "SELECT state FROM drive_briefing.record_export($1::uuid, $2, $3, $4, $5, $6, $7, $8);",
            "={{ $json.report_id }},{{ $json.run_key }},{{ $json.doc_id }},{{ $json.result }},"
            "{{ $json.sha256 }},{{ $json.modified }},{{ $json.error }},{{ $json.answer }}",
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
        # Between the two: a run that fails for its problems has kept the number before.
        node(
            "Get Vault State",
            "httpRequest",
            4.2,
            200,
            {
                "method": "GET",
                "url": f"http://prometheus:9090/api/v1/query?query={quote(VAULT_STATE)}",
                "options": {
                    "redirect": {"redirect": {"followRedirects": False}},
                    "response": {
                        "response": {
                            "fullResponse": True,
                            "neverError": True,
                            "responseFormat": "json",
                        }
                    },
                    "timeout": 10000,
                },
            },
            200,
            retryOnFail=False,
            onError="continueRegularOutput",
        ),
        code("Read Vault State", 400, READ_VAULT, 200),
        sql(
            "Keep Vault State",
            600,
            "SELECT kept FROM drive_briefing.record_vault(NULLIF($1, '')::integer, "
            "NULLIF($2, '')::integer, NULLIF($3, '')::integer, NULLIF($4, '')::timestamptz);",
            "={{ $json.written }},{{ $json.stalled }},{{ $json.outcome }},{{ $json.backup }}",
            200,
        ),
    ],
    connect(
        ("In The Windows", 0, "Due Reports"),
        ("In The Windows", 0, "Get Vault State"),
        ("In The Windows", 0, "Problems"),
        ("Due Reports", 0, "List Folders"),
        ("List Folders", 0, "Each Report"),
        ("Each Report", 0, "Loop Over Reports"),
        ("Get Vault State", 0, "Read Vault State"),
        ("Read Vault State", 0, "Keep Vault State"),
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
# The study notes. One round can bring several documents, which stand in a list of their
# own, so this flow reads the trackers itself. From the due documents on it is the relay
# above: a "report" is a note here, and only the request and the ledger are others.
SHEETS = "https://sheets.googleapis.com/v4/spreadsheets"
STUDY_TABS = ("회차 로그", "노트 목록")
# Notes made before this day are not received (owner decision, blog-data SPEC-0187).
STUDY_FROM = "2026-12-26"
PERSONAL_BUNDLE = "R-Personal-Briefing"
FIND_NOTES = r"""
const FROM = __FROM__;
// The keys that the Gateway takes (openapi-drive-notes-v1.json, blog-data commit 351e6dde47).
const RUN = /^(civil|english|ai|cs)-(20\d{6})-(?:[01]\d|2[0-3])[0-5]\d-(?!r\d)[A-Za-z0-9]{1,20}(?:-r(?:[2-9]|[1-9]\d{1,3}))?$/;
const NOTE = /^(civil|english|ai|cs)-(20\d{6})-E?W\d{2}-(?:D\d{2}|00)(?:-(LAW|ADM|KOR|ENG|ALL(?=-(?:review|mock|exam)$)))?(?:-(?:gate|experiment|adr|weekly|review|mock|exam|interview))?$/;
const dayOf = (s) => {
  const day = `${s.slice(0, 4)}-${s.slice(4, 6)}-${s.slice(6)}`;
  const at = Date.parse(`${day}T00:00:00Z`);
  return Number.isFinite(at) && new Date(at).toISOString().startsWith(day) ? day : '';
};
// The rows of a tab by the headings of its first row, or null when one of them is missing.
const table = (range, names) => {
  const [head = [], ...rows] = range?.values ?? [];
  const at = names.map((n) => head.findIndex((h) => String(h).trim() === n));
  return at.includes(-1) ? null : rows.map((r) => at.map((i) => String(r[i] ?? '').trim()));
};
const trackers = $('Trackers').all();
return $input.all().map((item, n) => {
  const job = trackers[n].json.job_id;
  const out = (problem, notes) => ({ json: { job_id: job, problem, notes: notes ? JSON.stringify(notes) : '' } });
  const code = Number(item.json.statusCode) || 0;
  const ranges = item.json.body?.valueRanges;
  // 400 is the answer for a tab that does not exist.
  if (code === 400) return out('no_tab');
  if (code !== 200 || !Array.isArray(ranges)) return out(`read_${code || 'no_answer'}`);
  const log = table(ranges[0], ['회차 키', '건수']);
  const list = table(ranges[1], ['회차 키', '노트 키', '노트 URL']);
  if (!log || !list) return out('columns_changed');
  let bad = '';
  // A key of another form or name, such as eng-, is told when it stands for a note.
  const dayIn = (key) => dayOf(/-(20\d{6})-/.exec(`${key}-`)?.[1] ?? '') || FROM;
  const isOurs = (key) => { const r = RUN.exec(key); return Boolean(r) && r[1] === job && dayOf(r[2]) !== ''; };
  // The jobs write the round log last, so a round that is not in it is not finished.
  const rounds = new Map();
  for (const [key, count] of log) {
    if (!key || dayIn(key) < FROM) continue;
    if (isOurs(key)) rounds.set(key, count);
    else if (Number(count) > 0) bad = 'bad_run_key';
  }
  const rows = [];
  const owners = new Map();
  for (const [run, key, url] of list) {
    if (!run && !key && !url) continue;
    const doc = /^https:\/\/docs\.google\.com\/document\/d\/([A-Za-z0-9_-]{20,128})(?:[/?#]|$)/.exec(url)?.[1];
    // The first row that names a document owns it, also when that row cannot be sent.
    if (doc && !owners.has(doc)) owners.set(doc, run);
    if (dayIn(run) < FROM) continue;
    if (!isOurs(run)) bad = 'bad_run_key';
    else rows.push({ run, key, doc, id: `${run} ${key}`, base: run.replace(/-r\d+$/, '') });
  }
  const times = (name, value) => rows.filter((x) => x[name] === value).length;
  // Without any row there is no note that could tell the wrong number.
  for (const [run, count] of rounds) if (count !== '0' && times('run', run) === 0) bad ||= 'bad_count';
  const notes = new Map();
  for (const { run, key, id, doc, base } of rows) {
    // The key becomes a file name in the vault and stands in our messages.
    if (!/^[A-Za-z0-9-]{1,128}$/.test(key)) { bad = 'bad_note_key'; continue; }
    const k = NOTE.exec(key);
    // One document is one note. Two rows of one round leave open which is right, and a
    // later round that names the document again adds nothing.
    const twice = doc && (rows.filter((x) => x.run === run && x.doc === doc).length > 1 || owners.get(doc) !== run);
    // Only a repeat adds to a note. Another round with its key leaves open which is right.
    const again = times('id', id) > 1 || rows.some((x) => x.key === key && x.base !== base);
    const invalid = !k || !dayOf(k[2]) || k[1] !== job || (job === 'civil') !== Boolean(k[3]) ? 'bad_note_key'
      : !doc ? 'bad_url' : again ? 'key_twice' : twice ? 'doc_twice' : !rounds.has(run) ? 'no_round'
      // The number in the round log is the number of notes. If it differs, none of them goes.
      : String(times('run', run)) !== rounds.get(run) ? 'bad_count' : null;
    notes.set(id, { run_key: run, note_key: key, doc_id: doc ?? null, invalid });
  }
  return out(bad, [...notes.values()]);
});
"""

# The contract with the Gateway is in this node and in the keys above.
CHECK_NOTE = r"""
const { report, modified, text, sha256, verdict, error } = $input.first().json;
const title = String($('Get Info').last().json.body?.name ?? '').trim();
const payload = { run_id: report.run_key, note_key: report.note_key, title, doc_id: report.doc_id, doc_modified: modified,
  sha256, source_url: `https://docs.google.com/document/d/${report.doc_id}/edit`, content: text };
const first = String(text ?? '').replace(/^\uFEFF/, '').trimStart().split(/[\r\n]/, 1)[0].slice(0, 300).replace(/[\\*`]/g, '');
const stated = /^run_id:\s*([\w-]+)/.exec(first)?.[1] ?? '';
const [end, why] = verdict === 'down' ? [verdict, error] : title.startsWith('[예정]') ? ['wait', 'planned'] : verdict ? [verdict, error]
  : !title || title.length > 200 || /\p{Cc}/u.test(title) ? ['refused', 'bad_title']
  : stated !== report.run_key ? ['refused', stated ? 'wrong_run_id' : 'no_run_id'] : sha256 === report.export_sha256 && report.answer !== 'held' ? ['final', '']
  : Buffer.byteLength(JSON.stringify(payload)) > 1048576 ? ['refused', 'too_large'] : ['', ''];
return [{ json: { report, modified, sha256, send: end === '', payload: end ? null : payload, verdict: end, error: why } }];
"""


# The personal reports. Each job has one document for each round, named by the round log of
# its tracker. They go to the queue of the reports, but no briefing tells them: only this
# flow knows them (blog-data SPEC-0188). Other rows of the same log are none of its rounds.
FIND_PERSONAL = r"""
const ENDS = { brief: '0710-am', 'daily-review': '2000-night', 'weekly-review': '2100-night' };
const dayOf = (s) => {
  const day = `${s.slice(0, 4)}-${s.slice(4, 6)}-${s.slice(6)}`;
  const at = Date.parse(`${day}T00:00:00Z`);
  return Number.isFinite(at) && new Date(at).toISOString().startsWith(day) ? day : '';
};
const trackers = $('Trackers').all();
return $input.all().map((item, n) => {
  const job = trackers[n].json.job_id;
  const out = (problem, notes) => ({ json: { job_id: job, problem, notes: notes ? JSON.stringify(notes) : '' } });
  const code = Number(item.json.statusCode) || 0;
  const ranges = item.json.body?.valueRanges;
  if (code === 400) return out('no_tab');
  if (code !== 200 || !Array.isArray(ranges)) return out(`read_${code || 'no_answer'}`);
  const [head = [], ...lines] = ranges[0]?.values ?? [];
  const at = ['회차 키', '건수', '보고서 URL'].map((name) => head.findIndex((h) => String(h).trim() === name));
  if (at.includes(-1)) return out('columns_changed');
  const RUN = new RegExp(`^${job}-(20\\d{6})-${ENDS[job]}(?:-r(?:[2-9]|[1-9]\\d{1,3}))?$`);
  const owners = new Map();
  const rows = [];
  for (const line of lines) {
    const [run, count, url] = at.map((i) => String(line[i] ?? '').trim());
    const doc = /^https:\/\/docs\.google\.com\/document\/d\/([A-Za-z0-9_-]{20,128})(?:[/?#]|$)/.exec(url)?.[1];
    if (doc && !owners.has(doc)) owners.set(doc, run);
    if (!dayOf(RUN.exec(run)?.[1] ?? '')) continue;
    // No document: the round had nothing to say, or its row is not finished.
    if (!url && (count === '0' || !count)) continue;
    rows.push({ run, doc });
  }
  const notes = new Map(rows.map(({ run, doc }) => [run, { run_key: run, note_key: 'report', doc_id: doc ?? null,
    invalid: !doc ? 'bad_url' : rows.filter((x) => x.run === run).length > 1 ? 'key_twice' : owners.get(doc) !== run ? 'doc_twice' : null }]));
  return out('', [...notes.values()]);
});
"""


def direct_flow(kind, wid, name, cron, tab_names, find):
    """The relay above, but it reads its trackers itself and has the ledger of notes.sql."""
    vault = ("Get Vault State", "Read Vault State", "Keep Vault State")
    nodes = {
        n["name"]: n for n in copy.deepcopy(relay["nodes"]) if n["name"] not in vault
    }
    links = {k: v for k, v in relay["connections"].items() if k not in vault}
    trigger = nodes["In The Windows"]
    trigger["parameters"]["rule"]["interval"] = [
        {"field": "cronExpression", "expression": expression} for expression in cron
    ]
    due = nodes["Due Reports"]["parameters"]
    due["query"] = f"SELECT * FROM vault_note.due('{kind}', {REPORTS_PER_RUN});"
    record = nodes["Record Result"]["parameters"]
    record["query"] = record["query"].replace(
        "drive_briefing.record_export", "vault_note.record"
    )
    nodes["Problems"]["parameters"]["query"] = (
        f"SELECT message FROM vault_note.problems('{kind}');"
    )
    ranges = "&".join(f"ranges={quote(tab)}" for tab in tab_names)
    tabs = drive("Read Tabs", -600, "", responseFormat="json")
    tabs["parameters"]["url"] = (
        f"={SHEETS}/{{{{ $json.document_id }}}}/values:batchGet?{ranges}"
        "&majorDimension=ROWS&valueRenderOption=FORMATTED_VALUE"
    )
    first = [
        sql(
            "Trackers",
            -800,
            f"SELECT * FROM vault_note.sources('{kind}');",
            executeOnce=True,
        ),
        tabs,
        code("Find Notes", -400, find),
        sql(
            "Register Notes",
            -200,
            "SELECT added FROM vault_note.register($1, $2, NULLIF($3, '')::jsonb);",
            "={{ $json.job_id }},{{ $json.problem }},{{ $json.notes }}",
        ),
    ]
    trigger["position"] = [-1000, 0]
    chain = connect(
        ("In The Windows", 0, "Trackers"),
        ("In The Windows", 0, "Problems"),
        ("Trackers", 0, "Read Tabs"),
        ("Read Tabs", 0, "Find Notes"),
        ("Find Notes", 0, "Register Notes"),
        ("Register Notes", 0, "Due Reports"),
    )
    return flow(
        wid,
        name,
        [trigger, *first, *(n for n in nodes.values() if n is not trigger)],
        {**links, **chain},
    )


def study_flow():
    # A study round has no fixed time and may be run by hand.
    made = direct_flow(
        "study",
        "StudyNoteRelay01",
        "Vault Export: Study Notes",
        ["25 6-23 * * *"],
        STUDY_TABS,
        fill(FIND_NOTES, FROM=STUDY_FROM),
    )
    nodes = {n["name"]: n["parameters"] for n in made["nodes"]}
    info, submit = nodes["Get Info"], nodes["Submit"]
    info["url"] = info["url"].replace("?fields=", "?fields=name,")
    nodes["Check Text"]["jsCode"] = CHECK_NOTE.strip() + "\n"
    submit["url"] = "http://blog-ingestion:8787/v1/drive-notes"
    submit["headerParameters"]["parameters"][0]["value"] = (
        "={{ $json.payload.run_id }}:{{ $json.payload.note_key }}:{{ $json.payload.sha256 }}"
    )
    return made


def personal_flow():
    # The windows of the reports hold all three times: 07:18, 20:08 and 23:08.
    made = direct_flow(
        "personal",
        "PersonalRelay001",
        "Vault Export: Personal Reports",
        WINDOWS,
        STUDY_TABS[:1],
        FIND_PERSONAL,
    )
    nodes = {n["name"]: n["parameters"] for n in made["nodes"]}
    bundles = dict.fromkeys(("brief", "daily-review", "weekly-review"), PERSONAL_BUNDLE)
    nodes["Check Text"]["jsCode"] = fill(CHECK_TEXT, BUNDLES=bundles).strip() + "\n"
    return made


for slug, made in (
    ("study-note-relay", study_flow()),
    ("personal-report-relay", personal_flow()),
):
    (OUT / f"{slug}.json").write_text(
        json.dumps(made, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
print("written", OUT)
