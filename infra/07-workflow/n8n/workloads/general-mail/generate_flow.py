"""Generate the general-mail sender n8n workflow (E-EMAIL stage 2).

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

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from message_templates import slack_fallback

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
SETTINGS = {
    "executionOrder": "v1",
    # Bounds the run. A run that ends before Begin Send gives its request back to
    # the next one; later the request becomes unknown and is never resent.
    # A Telegram that hangs may take 300 s, and Slack comes after it. The ledger gives
    # a mail back after 400 s, so this stays below.
    "executionTimeout": 390,
    "saveExecutionProgress": False,
    "saveManualExecutions": False,
    "saveDataErrorExecution": "none",
    "saveDataSuccessExecution": "none",
    "callerPolicy": "workflowsFromSameOwner",
}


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


def code(name, x, js):
    return node(name, "code", 2, x, {"jsCode": js.strip() + "\n"})


def sql(name, x, query, params="", y=0, **extra):
    # 2.8+: each {{ }} is one bind value, so commas in data never split it.
    return node(
        name,
        "postgres",
        2.9,
        x,
        {
            "operation": "executeQuery",
            "query": query.strip(),
            "options": {"queryReplacement": params} if params else {},
        },
        y,
        **extra,
    )


# The run's execution id is its generation: record() lands only on the row
# this run's prepare() marked sending, so a late answer of another run changes
# nothing. ponytail: one request per run (every 10 minutes, at most 144 a day,
# above the 50/day budget); loop with Loop Over Items if a backlog appears.
CLAIM = r"""
SELECT request_id::text AS request_id, to_address, from_address, subject, body_text,
       attempts, $1::bigint::text AS generation
FROM general_mail.prepare($1::bigint);
"""

# Fails when the request no longer belongs to this run, and nothing is sent. A
# Postgres node, because the Code nodes need the task runner, and its outage is what
# this step guards against.
BEGIN_SEND = "SELECT general_mail.begin_send($1::uuid, $2::bigint)::text AS request_id;"

# The mail carries the text of the ledger and an HTML form of the same text. The ledger
# keeps, hashes and approves the text only, so a producer has nothing to learn: the
# form follows the lines that the producers write. All text is escaped, a link is
# https only and shows its host, and nothing is loaded from outside. This is the
# template of the whole content; what its layout rests on is in ../README.md.
CLAIMED = r"""
// Postgres answers an empty claim with a status item; only a claimed request
// with one address goes on to the SMTP node.
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
// The host of a plain https address, or '' for one that could mislead.
const hostOf = (url) => (/^https:\/\/(?:www\.)?([^\s\/?#:@\\<>"']+)(?::\d+)?(?:[\/?#][^\s\\<>"]*)?$/.exec(url) ?? [])[1] ?? '';
const a = (url, label, style) => `<a href="${esc(url)}" style="${style}">${label}</a>`;
const LINK = 'color:#1d4ed8;text-decoration:underline';
const inline = (s) => s.split(/(https:\/\/[^\s<>"]*[^\s<>"'.,;:!?)\]])/).map((part) => (hostOf(part) ? a(part, esc(part), `${LINK};word-break:break-all`) : esc(part))).join('');
const badge = (s) => {
  const [ink, back] = new Map(Object.entries({ '높음': ['#991b1b', '#fee2e2'], '보통': ['#1e40af', '#dbeafe'] })).get(s) ?? (/^\d+$/.test(s) ? ['#065f46', '#d1fae5'] : ['#374151', '#f3f4f6']);
  return `<span style="display:inline-block;padding:1px 7px;margin-right:5px;border-radius:9px;font-size:13px;line-height:19px;color:${ink};background:${back}">${esc(s)}</span>`;
};
const MUTED = 'color:#4b5563;font-size:14px;line-height:21px';
// These fields are the sentence that a reader wants first, so they are no table row.
const LEAD = new Set(['핵심 내용', '가치 제안', '조건']);
const page = (preview, title, blocks) => `<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(title)}</title></head>`
  + '<body lang="ko" dir="ltr" style="margin:0;padding:0;background:#f3f4f6"><div lang="ko" dir="ltr">'
  + `<div style="display:none;max-height:0;overflow:hidden">${esc(preview)}</div>`
  + '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f3f4f6"><tr><td align="center" style="padding:16px 8px">'
  + '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:640px;background:#ffffff;border-radius:8px"><tr>'
  + `<td style="padding:20px;font-family:-apple-system,'Segoe UI','Malgun Gothic','Apple SD Gothic Neo',sans-serif;font-size:16px;line-height:25px;color:#111827;word-break:keep-all;overflow-wrap:anywhere">`
  + `<h1 style="margin:0 0 12px;font-size:22px;line-height:30px">${esc(title)}</h1>${blocks}</td></tr></table></td></tr></table></div></body></html>`;
const toHtml = (subject, text) => {
  // A briefing starts with its warning; its title is the next line. Its sections start
  // with a square, those of the status mail are in brackets.
  const lines = text.split('\n');
  const briefing = /^\[확인 전\] /.test(lines[0]);
  let title = '';
  let html = '';
  let open = '';
  let part = '';
  const heads = [];
  // A card has no table before its first line of facts.
  let fresh = false;
  const end = () => ({ ul: '</ul>', sub: '</ul></ul>', card: fresh ? '</div>' : '</table></div>', facts: '</table>' })[open] ?? '';
  const TABLE = '<table role="presentation" width="100%" cellpadding="0" cellspacing="0"';
  const enter = (kind, tag) => { if (open !== kind) { html += end() + tag; open = kind; fresh = false; } };
  // The numbers of the round as tiles: how much there is, and how much of it matters.
  const tiles = (pairs) => `<table role="presentation" cellpadding="0" cellspacing="0" style="margin:0 0 12px"><tr>${pairs.map(([name, value]) => `<td align="center" style="padding:8px 14px;border:1px solid #e5e7eb;background:#f9fafb"><div style="font-size:22px;line-height:28px;font-weight:bold">${esc(value)}</div><div style="${MUTED}">${esc(name)}</div></td>`).join('')}</tr></table>`;
  const row = (name, value) => `<tr><td width="84" valign="top" style="padding:3px 8px 3px 0;${MUTED};white-space:nowrap">${esc(name)}</td><td valign="top" style="padding:3px 0;font-size:15px;line-height:23px">${value}</td></tr>`;
  const linked = (value) => (hostOf(value) ? a(value, `열기 · ${esc(hostOf(value))}`, LINK) : inline(value));
  const section = (name, rest) => {
    enter('', '');
    part = name;
    html += `<h2 style="margin:22px 0 8px;padding-bottom:6px;border-bottom:2px solid #1f2937;font-size:18px;line-height:26px">${esc(name)}<span style="font-weight:normal;${MUTED}">${esc(rest)}</span></h2>`;
  };
  lines.forEach((line, i) => {
    let m;
    if (!line.trim()) return;
    if (briefing && i === 0) html += `<p style="margin:0 0 14px;padding:10px 12px;border-left:4px solid #d97706;background:#fffbeb;color:#78350f;font-size:14px;line-height:21px">${inline(line)}</p>`;
    else if (briefing && !title) title = line;
    else if ((m = /^분석 보고서: (.+)$/.exec(line))) {
      enter('', '');
      html += hostOf(m[1]) ? `<p style="margin:0 0 6px">${a(m[1], `분석 보고서 열기 · ${esc(hostOf(m[1]))}`, 'display:inline-block;padding:11px 18px;border-radius:6px;background:#1d4ed8;color:#ffffff;font-weight:bold;text-decoration:none')}</p>`
        : `<p style="margin:0 0 6px;${MUTED}">${inline(line)}</p>`;
    } else if ((m = briefing ? /^■ (.+?)( \(\d+건\))?$/.exec(line) : /^\[([^\[\]]{1,40})\](.*)$/.exec(line))) section(m[1], m[2] ?? '');
    else if (briefing && (m = /^(\d+)\. (.+)$/.exec(line))) {
      const [, rank, rest] = /^\[([^\[\]]{1,12})\] (.+)$/.exec(m[2]) ?? [null, '', m[2]];
      enter('', '');
      enter('card', `<div style="margin:0 0 12px;padding:12px 14px;border:1px solid #e5e7eb;border-radius:8px"><h3 style="margin:0 0 6px;font-size:16px;line-height:24px">${rank ? badge(rank) : ''}${m[1]}. ${esc(rest)}</h3>`);
      fresh = true;
    } else if (open === 'card' && (m = /^ {3}([^:]{1,14}): (.+)$/.exec(line))) {
      if (fresh && LEAD.has(m[1])) html += `<p style="margin:0 0 8px">${inline(m[2])}</p>${TABLE}>`;
      else html += (fresh ? `${TABLE}>` : '') + (m[1] === '원문' && hostOf(m[2])
        ? `<tr><td colspan="2" style="padding:6px 0 0">${a(m[2], `원문 보기 · ${esc(hostOf(m[2]))}`, `display:inline-block;padding:8px 0;font-weight:bold;${LINK}`)}</td></tr>` : row(m[1], linked(m[2])));
      fresh = false;
    }
    else if (briefing && part === '개요' && (m = /^- 항목: (\d+)건(?: \(중요도 (.+)\))?$/.exec(line))) {
      enter('', '');
      html += tiles([['전체', m[1]], ...(m[2] ?? '').split(' · ').map((x) => /^(높음|보통|낮음|미정) (\d+)$/.exec(x)).filter(Boolean).map((x) => [x[1], x[2]])]);
      // A rank of another kind has no tile.
      if ((m[2] ?? '').split(' · ').some((x) => x && !/^(높음|보통|낮음|미정) \d+$/.test(x))) html += `<p style="margin:0 0 10px;${MUTED}">중요도: ${esc(m[2])}</p>`;
    } else if (briefing && part === '개요' && (m = /^- ([^:]{1,14}): (.+)$/.exec(line))) { enter('facts', `${TABLE} style="background:#f9fafb;border-radius:8px;padding:8px 12px">`); html += row(m[1], linked(m[2])); }
    else if ((m = /^( {2})?- (.+)$/.exec(line))) {
      if (m[1] && open === 'ul') { html += `<ul style="margin:2px 0 6px;padding-left:18px;${MUTED}">`; open = 'sub'; }
      if (!m[1] && open === 'sub') { html += '</ul>'; open = 'ul'; }
      if (open !== 'sub') enter('ul', '<ul style="margin:0 0 10px;padding-left:20px">');
      // The verdict of the status mail is a banner, not one more line of a list.
      if ((m[2].match(/^이상 (?:\d+건|없음)/)) && part === '요약') {
        const good = /^이상 없음/.test(m[2]);
        enter('', '');
        html += `<p style="margin:0 0 10px;padding:12px 14px;border-radius:8px;font-size:18px;line-height:26px;font-weight:bold;color:${good ? '#065f46' : '#991b1b'};background:${good ? '#d1fae5' : '#fee2e2'}">${inline(m[2])}</p>`;
        heads.push(m[2]);
        return;
      }
      const ranked = /^\[(높음|보통|낮음)\] (.+)$/.exec(m[2]);
      if (ranked) { html += `<li>${badge(ranked[1])}${inline(ranked[2])}</li>`; heads.push(ranked[2]); return; }
      html += `<li>${inline(m[2])}</li>`;
      heads.push(m[2]);
    } else { enter('', ''); html += `<p style="margin:0 0 10px">${inline(line)}</p>`; heads.push(line); }
  });
  enter('', '');
  // What the list of mails shows beside the subject.
  return page(heads.slice(0, 3).join(' · ').slice(0, 200), title || subject, html);
};
// A mail must go out in any case, and Gmail cuts a page above 102 kB.
const plain = (subject, text) => page(text.slice(0, 150), subject, `<div style="white-space:pre-wrap">${esc(text)}</div>`);
const render = (subject, text) => {
  try {
    const html = toHtml(subject, text);
    if (new TextEncoder().encode(html).length <= 100000) return html;
  } catch {}
  return plain(subject, text);
};
return $input.all().filter((i) => UUID.test(i.json.request_id ?? '') && typeof i.json.to_address === 'string'
  && !/[,;\s]/.test(i.json.to_address))
  .map((i) => ({ json: { ...i.json, html: render(String(i.json.subject ?? ''), String(i.json.body_text ?? '')) } }));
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

# The alert has a trigger and so a run of its own: a run of the mail that fails does not
# keep it back, and a Telegram that hangs keeps back no mail. None of it is a Code node,
# because the task runner may be what is down.
ALERT = [
    node(
        "Every 10 Minutes (Alert)",
        "scheduleTrigger",
        1.2,
        0,
        {"rule": {"interval": [{"field": "minutes", "minutesInterval": 10}]}},
        y=-250,
    ),
    sql(
        "Mails To Tell",
        200,
        "SELECT chat_id, alert, told::text AS told FROM general_mail.mail_alert();",
        y=-250,
    ),
    node(
        "Any?",
        "if",
        2.2,
        400,
        {
            "conditions": {
                "combinator": "and",
                "conditions": [
                    {
                        "id": "yes",
                        "leftValue": "={{ !!$json.alert }}",
                        "rightValue": "",
                        "operator": {
                            "type": "boolean",
                            "operation": "true",
                            "singleValue": True,
                        },
                    }
                ],
                "options": {
                    "caseSensitive": True,
                    "leftValue": "",
                    "typeValidation": "strict",
                    "version": 2,
                },
            },
            "options": {},
        },
        y=-250,
    ),
    node(
        "Send Telegram",
        "telegram",
        1.2,
        600,
        {
            "resource": "message",
            "operation": "sendMessage",
            "chatId": "={{ $json.chat_id }}",
            "text": "={{ $json.alert }}",
            "additionalFields": {
                "appendAttribution": False,
                "disable_web_page_preview": True,
                "parse_mode": "HTML",
            },
        },
        y=-250,
        onError="continueErrorOutput",
        retryOnFail=False,
    ),
    # A Slack that refuses too fails the run, so the next one tells the alert again.
    node(
        "Send Slack",
        "slack",
        2.3,
        800,
        slack_fallback("$('Mails To Tell').first().json.alert"),
        y=-400,
        retryOnFail=False,
    ),
    sql(
        "Told",
        1000,
        "SELECT general_mail.mail_alert_told($1::jsonb) AS told;",
        "={{ $('Mails To Tell').first().json.told }}",
        y=-250,
    ),
]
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
    sql(
        "Begin Send",
        600,
        BEGIN_SEND,
        "={{ $json.request_id }},{{ $json.generation }}",
    ),
    node(
        "Send Email",
        "emailSend",
        2.1,
        800,
        {
            "fromEmail": "={{ $('Claimed Request').first().json.from_address }}",
            "toEmail": "={{ $('Claimed Request').first().json.to_address }}",
            "subject": "={{ $('Claimed Request').first().json.subject }}",
            "emailFormat": "both",
            "text": "={{ $('Claimed Request').first().json.body_text }}",
            "html": "={{ $('Claimed Request').first().json.html }}",
            "options": {"appendAttribution": False, "allowUnauthorizedCerts": False},
        },
        onError="continueErrorOutput",
        retryOnFail=False,
    ),
    code("Classify Send", 1000, CLASSIFY),
    sql(
        "Record Result",
        1200,
        RECORD,
        "={{ $json.request_id }},{{ $json.generation }},{{ $json.state }},{{ $json.reason }},{{ $json.receipt }}",
    ),
]
connections = {
    "Every 10 Minutes (Alert)": {
        "main": [[{"node": "Mails To Tell", "type": "main", "index": 0}]]
    },
    "Mails To Tell": {"main": [[{"node": "Any?", "type": "main", "index": 0}]]},
    "Any?": {"main": [[{"node": "Send Telegram", "type": "main", "index": 0}]]},
    "Send Telegram": {
        "main": [
            [{"node": "Told", "type": "main", "index": 0}],
            [{"node": "Send Slack", "type": "main", "index": 0}],
        ]
    },
    "Send Slack": {"main": [[{"node": "Told", "type": "main", "index": 0}]]},
}
for a, b in itertools.pairwise(
    [
        "Every 10 Minutes",
        "Claim Request",
        "Claimed Request",
        "Begin Send",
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
    "nodes": nodes + ALERT,
    "connections": connections,
    "active": False,
    "settings": SETTINGS,
    "pinData": {},
}
(OUT / "general-mail-send.json").write_text(
    json.dumps(flow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print("written", OUT)
