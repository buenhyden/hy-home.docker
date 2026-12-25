"""Generate the ops error alert n8n workflow.

Usage: python3 generate_flow.py [OUT_DIR]  (default: this folder). The JSON is
generated; edit this file, never the JSON. n8n starts the flow when a published
workflow that names it in `errorWorkflow` fails outside the editor.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from message_templates import TELEGRAM, slack_fallback

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
SETTINGS = {
    "executionOrder": "v1",
    # A Telegram that hangs may take 300 s, and Slack comes after it.
    "executionTimeout": 420,
    "timezone": "Asia/Seoul",
    "saveExecutionProgress": False,
    "saveManualExecutions": False,
    "saveDataErrorExecution": "none",
    "saveDataSuccessExecution": "none",
    "callerPolicy": "workflowsFromSameOwner",
}

# Only a message of our own form is shown: any other one can hold private text. The same
# error is told once an hour. The memory is static data of n8n, which a Code node gives
# back only when it does not throw.
NEW_ERROR = (
    TELEGRAM
    + r"""
const st = $getWorkflowStaticData('global');
const now = Date.now();
st.told = Object.fromEntries(Object.entries(st.told ?? {}).filter(([, at]) => now - at < 3600 * 1000));
const failed = $('Workflow Failed').first().json;
const name = String(failed.workflow?.name ?? '').slice(0, 80);
// The runner adds the line to an error that a Code node throws.
const raw = String((failed.execution ?? failed.trigger)?.error?.message ?? '').replace(/ \[line \d+[^\]]*\]$/, '');
const message = /^(DRIVE_BRIEFING|VAULT_RELAY) [\w:.,\/ -]{1,1500}$/.test(raw) ? raw : '실행 실패(오류 문구는 비공개일 수 있어 싣지 않음)';
const key = `${name}|${message}`;
// Without a chat the channel is held, and then Slack stays silent too.
if (!$input.first().json.chat_id || key in st.told) return [];
const text = tgAlert({ title: `n8n 실행 실패: ${name}`, lines: [message], width: 1500, next: '이 흐름의 README에서 이유별 조치를 확인하세요. 같은 오류는 한 시간에 한 번만 알립니다.' });
return [{ json: { chat_id: $input.first().json.chat_id, text, key } }];
"""
)

# Reached when Telegram or Slack took the alert. If neither did, the next error tells it.
REMEMBER = r"""
const st = $getWorkflowStaticData('global');
st.told = { ...st.told, [$('New Error').first().json.key]: Date.now() };
return [];
"""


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


alert = flow(
    "OpsErrorAlert001",
    "Ops: Error Alert",
    [
        node("Workflow Failed", "errorTrigger", 1, 0, {}),
        # The chat of the alert for missing rounds. No row while it is held.
        sql(
            "Chat",
            200,
            "SELECT d.chat_id FROM research_mail.telegram_destination d, research_mail.telegram_channel c\n"
            " WHERE d.job_id = 'drive-missing' AND d.enabled AND c.channel = 'telegram' AND c.enabled;",
            executeOnce=True,
        ),
        code("New Error", 400, NEW_ERROR),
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
        node(
            "Send Slack",
            "slack",
            2.3,
            800,
            slack_fallback("$('New Error').first().json.text"),
            y=150,
            retryOnFail=False,
        ),
        code("Remember", 1000, REMEMBER),
    ],
    connect(
        ("Workflow Failed", 0, "Chat"),
        ("Chat", 0, "New Error"),
        ("New Error", 0, "Send Telegram"),
        ("Send Telegram", 0, "Remember"),
        ("Send Telegram", 1, "Send Slack"),
        ("Send Slack", 0, "Remember"),
    ),
)
(OUT / "error-alert.json").write_text(
    json.dumps(alert, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print("written", OUT)
