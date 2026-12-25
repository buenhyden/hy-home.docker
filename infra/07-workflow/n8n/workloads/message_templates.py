"""The Telegram templates that several workload generators put into their Code nodes.

A Telegram message is a summary: one message, whose first line says it all, because the
notification and the chat list show only that. The whole content goes by email, whose
template is in general-mail/generate_flow.py. What the layout rests on is in README.md.
"""

TELEGRAM = r"""
// Telegram counts the characters that remain after the tags are read: at most 4096.
const TG_CHARS = 4000;
// The addresses do not count there, but a request can be too large as a whole.
const TG_BYTES = 30000;
const tgEsc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const tgSize = (html) => html.replace(/<[^>]*>/g, '').replace(/&(?:amp|lt|gt|quot);/g, '&').length;
const tgFits = (html) => tgSize(html) <= TG_CHARS && new TextEncoder().encode(html).length <= TG_BYTES;
const tgCut = (s, n) => { const c = [...String(s ?? '')]; return c.length > n ? `${c.slice(0, n - 1).join('').trimEnd()}…` : c.join(''); };
const tgLink = (url, text) => (/^https:\/\/[^\s"<>]+$/.test(url ?? '') ? `<a href="${tgEsc(url)}">${tgEsc(text)}</a>` : tgEsc(text));
// The word stays beside the mark, which alone would say nothing to some readers.
const TG_MARKS = { '높음': '🔴', '보통': '🟡', '낮음': '⚪' };
const tgRank = (rank) => (TG_MARKS[rank] ? `${TG_MARKS[rank]} ` : rank ? `<b>[${tgEsc(rank)}]</b> ` : '');
// A digest: headline, one line of numbers, the first items with one sentence each, the
// others as titles behind a fold, then where the rest is. Items are never cut in the
// middle: sentences go first, then titles, and the text says how many are left out.
const tgDigest = ({ title, facts = [], items = [], top = 5, link, linkText, foot = [] }) => {
  const line = (x, i, note) => `${i + 1}. ${tgRank(x.rank)}${tgLink(x.url, tgCut(x.title, 120))}${note && x.note ? `\n${tgEsc(tgCut(x.note, 110))}` : ''}`;
  const make = (notes, shown) => {
    const first = items.slice(0, Math.min(top, shown));
    const rest = items.slice(first.length, shown);
    const gone = items.length - shown;
    return [
      `<b>${tgEsc(tgCut(title, 110))}</b>`,
      ...facts.filter(Boolean).map(tgEsc),
      ...(first.length ? ['', ...(items.length > first.length ? ['<b>먼저 볼 것</b>'] : []),
        // A sentence needs air around it; bare titles are a list.
        first.map((x, i) => line(x, i, i < notes)).join(notes && first.some((x) => x.note) ? '\n\n' : '\n')] : []),
      ...(rest.length ? ['', `<blockquote expandable><b>그 밖 ${rest.length}건</b>\n${rest.map((x, i) => line(x, first.length + i, false)).join('\n')}</blockquote>`] : []),
      ...(gone > 0 ? [`(나머지 ${gone}건은 메일에 있습니다)`] : []),
      '', ...(link ? [`📄 ${tgLink(link, linkText)}`] : []), ...foot.map((f) => `<i>${tgEsc(f)}</i>`),
    ].join('\n');
  };
  let notes = top;
  let shown = items.length;
  while (!tgFits(make(notes, shown)) && (notes || shown)) { if (notes) notes -= 1; else shown -= 1; }
  return make(notes, shown);
};
// An alert: what failed, what it means and the first thing to do.
const tgAlert = ({ title, lines = [], impact, next, width = 300 }) => {
  const make = (n) => [`🔴 <b>${tgEsc(tgCut(title, 110))}</b>`, ...lines.slice(0, n).map((l) => `• ${tgEsc(tgCut(l, width))}`), ...(n < lines.length ? [`(그 밖 ${lines.length - n}건)`] : []),
    ...(impact ? ['', `<b>영향</b> ${tgEsc(impact)}`] : []), ...(next ? [`<b>할 일</b> ${tgEsc(next)}`] : [])].join('\n');
  let n = lines.length;
  while (n > 0 && !tgFits(make(n))) n -= 1;
  return make(n);
};
"""


def slack_fallback(source):
    """Parameters of the Slack node that takes an alert which Telegram did not take.

    `source` is the expression of the Telegram text. Slack reads the same three escapes,
    so only the tags and the escaped quote go. No Code node: the runner may be down.
    """
    return {
        "authentication": "accessToken",
        "resource": "message",
        "operation": "post",
        "select": "channel",
        "channelId": {"__rl": True, "mode": "name", "value": "#n8n-notification"},
        "messageType": "text",
        "text": "={{ '(Telegram 발송 실패로 Slack에 보냄)\\n' + "
        + source
        + """.replace(/<[^>]*>/g, '').replace(/&quot;/g, '"') }}""",
        "otherOptions": {"includeLinkToWorkflow": False, "mrkdwn": False},
    }
