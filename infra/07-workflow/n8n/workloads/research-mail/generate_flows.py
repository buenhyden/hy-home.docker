"""Generate the research-mail n8n workflows (SPEC-0276 TSK-0046 W59).

Usage: python3 generate_flows.py [OUT_DIR]  (default: this folder). The three
JSON files are generated; edit this file, never the JSON.
"""

import itertools
import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
GMAIL = "https://gmail.googleapis.com/gmail/v1/users/me/messages"
GATEWAY = "http://blog-ingestion:8787"
SETTINGS = {
    "executionOrder": "v1",
    "executionTimeout": 300,
    "saveExecutionProgress": False,
    "saveManualExecutions": False,
    "saveDataErrorExecution": "none",
    "saveDataSuccessExecution": "none",
    "callerPolicy": "workflowsFromSameOwner",
}
HTTP_OPTIONS = {
    "redirect": {"redirect": {"followRedirects": False}},
    "response": {
        "response": {"fullResponse": True, "neverError": True, "responseFormat": "json"}
    },
    "timeout": 20000,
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
    opts = {"queryReplacement": params} if params else {}
    # 2.8+: each {{ }} is one bind value, so commas in data never split it.
    return node(
        name,
        "postgres",
        2.9,
        x,
        {"operation": "executeQuery", "query": query.strip(), "options": opts},
    )


def http(name, x, method, url, auth, query=None, body=None):
    p = {"method": method, "url": url}
    if auth == "google":
        p |= {
            "authentication": "predefinedCredentialType",
            "nodeCredentialType": "googleOAuth2Api",
        }
    else:
        p |= {
            "authentication": "genericCredentialType",
            "genericAuthType": "httpHeaderAuth",
        }
    if query:
        p |= {
            "sendQuery": True,
            "queryParameters": {
                "parameters": [{"name": k, "value": v} for k, v in query]
            },
        }
    if body:
        p |= {"sendBody": True, "specifyBody": "json", "jsonBody": body}
    p["options"] = HTTP_OPTIONS
    # neverError covers HTTP statuses only; a dropped connection or a timeout
    # still throws, which would leave a claim stuck. continueRegularOutput turns
    # it into an item without statusCode, which every classifier treats as no
    # answer (found by the isolated boundary run, 2026-12-09).
    return node(
        name,
        "httpRequest",
        4.2,
        x,
        p,
        retryOnFail=False,
        onError="continueRegularOutput",
    )


def chain(c, *names):
    for a, b in itertools.pairwise(names):
        c.setdefault(a, {"main": [[]]})["main"][0].append(
            {"node": b, "type": "main", "index": 0}
        )
    return c


def branch(c, src, index, dst):
    outs = c.setdefault(src, {"main": [[]]})["main"]
    while len(outs) <= index:
        outs.append([])
    outs[index].append({"node": dst, "type": "main", "index": 0})


def if_node(name, x, expr):
    slug = "".join(ch if ch.isalnum() else "-" for ch in name.lower()).strip("-")
    return node(
        name,
        "if",
        2.2,
        x,
        {
            "conditions": {
                "combinator": "and",
                "conditions": [
                    {
                        "id": slug,
                        "leftValue": expr,
                        "operator": {
                            "operation": "true",
                            "singleValue": True,
                            "type": "boolean",
                        },
                        "rightValue": "",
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
    )


def loop_node():
    # One delivery at a time: Recheck, Mark Sending, the provider call and the
    # ledger record of row N finish before row N+1 starts, so a hold or a new
    # generation stops every row that has not reached its own Mark Sending.
    # Output 0 is `done` (unused), output 1 is `loop`.
    return node(
        "Loop Over Items", "splitInBatches", 3, 1400, {"batchSize": 1, "options": {}}
    )


def with_loop(nodes):
    out = []
    for n in nodes:
        out.append(n)
        if n["name"] == "Claimed Deliveries":
            out.append(loop_node())
    for n in out:
        if n["name"] != "Loop Over Items" and n["position"][0] >= 1400:
            n["position"][0] += 200
    return out


def at(n, y):
    n["position"][1] = y
    return n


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


# --- Gmail label ingestion -------------------------------------------------

# v20 G-GMAIL Part B (DEC-18/DEC-19). The one approved Gmail account, by a
# reference name only (never an address); its credential is bound at import.
ACCOUNT_REF = "research-mail-gmail"
# Bumping it starts every label's scan again from the first page.
CURSOR_POLICY = "g-gmail-b1:2d:p100"
# A lease outlives the 300 s execution timeout plus one 20 s request, so no
# node of a run still holding it can act after it lapses.
LEASE_SECONDS = 360

LABEL_QUERIES = r"""
// Owner decision 2026-12-09: only mail the owner labels, one label per item kind.
// No inbox-wide query and no backfill: the last two days, spam and trash excluded.
// Each label is its own query and cursor: a labelIds array would mean AND.
// The query has no per-run epoch, so a scan in progress resumes next run.
const LABELS = {
  news: 'hy-ingest-news',
  devops: 'hy-ingest-devops',
  business_idea: 'hy-ingest-business-idea',
  infrastructure: 'hy-ingest-infrastructure',
};
return Object.entries(LABELS).map(([kind, label]) => ({
  json: { kind, q: `label:${label} newer_than:2d -in:spam -in:trash`, account_ref: '@ACCOUNT_REF@', policy: '@CURSOR_POLICY@' },
}));
""".replace("@ACCOUNT_REF@", ACCOUNT_REF).replace("@CURSOR_POLICY@", CURSOR_POLICY)

LEASE_LABEL = r"""
-- One lease per label and run; a label another run holds returns no row.
-- The fingerprint binds the account reference and the exact query.
SELECT $1::text AS kind, $2::text AS q, $3::text AS account_ref,
       l.scan_generation, l.action, l.page_token
FROM research_mail.gmail_cursor_lease(
  $1, encode(sha256(convert_to('gmail-query:v1:' || $3 || ':' || $2, 'UTF8')), 'hex'),
  $4, @LEASE_SECONDS@) l;
""".replace("@LEASE_SECONDS@", str(LEASE_SECONDS))

LISTS_TO_MAKE = r"""
// At most one list call per label and run (four a run): a label with pending
// IDs decides them first and lists nothing; its next token waits behind them.
return $input.all().filter((i) => i.json.action === 'list');
"""

CHECK_PAGE = r"""
// One page per listed label. A pageToken Gmail refuses (400) resets that
// label; any other failure stops the run before anything is saved or claimed,
// so the cursor keeps its page and the lease lapses.
const asked = $('Lists To Make').all();
return $input.all().map((item, i) => {
  const a = asked[i].json;
  const r = item.json;
  const base = { kind: a.kind, scan_generation: a.scan_generation };
  if (a.page_token && r.statusCode === 400) {
    return { json: { ...base, ids: '', next_page_token: '', token_refused: true } };
  }
  if (r.statusCode !== 200 || !r.body || typeof r.body !== 'object') {
    throw new Error(`GMAIL_LIST_FAILED ${r.statusCode ?? 'none'}`);
  }
  const ids = [];
  for (const m of r.body.messages ?? []) {
    if (typeof m?.id !== 'string' || !/^[0-9a-f]{8,32}$/.test(m.id)) throw new Error('GMAIL_LIST_INVALID');
    if (!ids.includes(m.id)) ids.push(m.id);
  }
  const next = r.body.nextPageToken ?? '';
  if (ids.length > 100 || typeof next !== 'string' || !/^[\x21-\x7e]{0,1024}$/.test(next)) {
    throw new Error('GMAIL_LIST_INVALID');
  }
  return { json: { ...base, ids: ids.join(','), next_page_token: next, token_refused: false } };
});
"""

SAVE_PAGE = r"""
-- The page becomes the label's pending IDs before any is decided; a refused
-- token ends the label's scan instead (RESET_TOKEN_EXPIRED).
SELECT $1::text AS kind,
       CASE WHEN $5::boolean
         THEN (SELECT f.outcome FROM research_mail.gmail_cursor_finish($1, $2::bigint, true) f)
         ELSE (SELECT s.pending::text FROM research_mail.gmail_cursor_save_page(
                 $1, $2::bigint, string_to_array(NULLIF($3, ''), ','), NULLIF($4, '')) s)
       END AS result;
"""

LOAD_PENDING = r"""
-- The leased label's pending IDs in page order, minus what the ledger has
-- already seen under either key (identity or legacy alias).
SELECT x.kind, u.id AS message_id, $3::text AS account_ref
FROM research_mail.gmail_label_cursor x
CROSS JOIN LATERAL unnest(x.pending_ids) WITH ORDINALITY AS u(id, ord)
WHERE x.kind = $1 AND x.scan_generation = $2::bigint AND x.lease_until > now()
  AND NOT research_mail.gmail_seen($3, u.id)
ORDER BY u.ord;
"""

PICK_MESSAGES = r"""
// Unseen pending IDs across the four labels, page order per label, interleaved
// round-robin so one label's backlog never hides another label's new mail
// (v18 G-GMAIL T02). The first label rotates every 15-minute slot so the
// labels share the run cap evenly. Take Ten applies the cap.
const perLabel = new Map();
for (const { json: r } of $input.all()) {
  if (typeof r.message_id !== 'string' || !/^[0-9a-f]{8,32}$/.test(r.message_id)) throw new Error('GMAIL_LIST_INVALID');
  if (!perLabel.has(r.kind)) perLabel.set(r.kind, []);
  perLabel.get(r.kind).push({ kind: r.kind, message_id: r.message_id, account_ref: r.account_ref });
}
const lists = [...perLabel.values()];
const t = Date.parse($('Every 15 Minutes').first().json.timestamp ?? '');
const slot = Number.isFinite(t) ? Math.floor(t / 900000) : 0;
const turn = lists.length ? slot % lists.length : 0;
const order = [...lists.slice(turn), ...lists.slice(0, turn)];
const out = [];
const seen = new Set();
for (let k = 0; order.some((ids) => k < ids.length); k += 1) {
  for (const ids of order) {
    const c = ids[k];
    if (c && !seen.has(c.message_id)) {
      seen.add(c.message_id);
      out.push({ json: c });
    }
  }
}
return out;
"""

TAKE_TEN = r"""
// At most 10 new messages a run, fewer when the 300 s execution budget cannot
// hold them: each message may take a 20 s Gmail get and a 20 s Gateway submit,
// so a run claims only what fits before 270 s (v18 G-GMAIL T02).
const PER_MESSAGE_S = 40;
const started = Date.parse($('Every 15 Minutes').first().json.timestamp ?? '');
const elapsed = Number.isFinite(started) ? (Date.now() - started) / 1000 : 0;
const fit = Math.max(0, Math.floor((270 - elapsed) / PER_MESSAGE_S));
return $input.all().slice(0, Math.min(10, fit));
"""

CLAIM_MESSAGE = r"""
-- New message, or one released after a transient Gmail failure, or a claim
-- left by a run that died over an hour ago. Anything else is already handled.
-- The row key stays the legacy SHA-256('gmail:' || ID), so rows and aliases
-- from before DEC-19 still dedupe and nothing is resent under a new key; the
-- claim also records the account and its identity key (DEC-19).
INSERT INTO research_mail.gmail_ingest AS g (message_sha256, kind, state, account_ref, identity_sha256)
SELECT encode(sha256(convert_to('gmail:' || $1, 'UTF8')), 'hex'), $2, 'claimed', $3,
       research_mail.gmail_identity($3, $1)
WHERE NOT research_mail.gmail_seen($3, $1)
ON CONFLICT (message_sha256) DO UPDATE SET state = 'claimed', reason = NULL, updated_at = now(),
  account_ref = COALESCE(g.account_ref, EXCLUDED.account_ref),
  identity_sha256 = COALESCE(g.identity_sha256, EXCLUDED.identity_sha256)
  WHERE g.state = 'released' OR (g.state = 'claimed' AND g.updated_at < now() - interval '1 hour')
RETURNING g.message_sha256, g.kind, $1::text AS message_id, g.identity_sha256;
"""

CLAIMED_ONLY = r"""
return $input.all().filter((i) =>
  /^[0-9a-f]{64}$/.test(i.json.message_sha256 ?? '') && /^[0-9a-f]{8,32}$/.test(i.json.message_id ?? ''),
);
"""

NORMALIZE_MAIL = r"""
// Mail is untrusted data. Attachments are never downloaded (owner decision
// 2026-12-09): only their count is kept. No address, header or body leaves
// this node except the subject, the cleaned text, the first public https URL
// and the sender, which the next node hashes and drops.
const claims = $('Claimed Only').all();
const MAX_BODY = 32768;
const MAX_SIZE = 1048576;
// base64url characters decoded per message (about 1 MiB of bytes).
const MAX_B64 = 1400000;
const WINDOW_MS = 2 * 86400000;
const b64 = (s) => {
  const bin = atob(s.replace(/-/g, '+').replace(/_/g, '/'));
  return new TextDecoder('utf-8', { fatal: true }).decode(Uint8Array.from(bin, (c) => c.charCodeAt(0)));
};
const header = (h, n) => (h ?? []).find((x) => typeof x?.name === 'string' && x.name.toLowerCase() === n)?.value;
// Images (tracking pixels included) go with every other tag; URLs in them
// are never fetched.
const htmlText = (s) => s
  .replace(/<(script|style|head|title)\b[\s\S]*?<\/\1\s*>/gi, ' ')
  .replace(/<img\b[^>]*>/gi, ' ')
  .replace(/<br\s*\/?>|<\/(p|div|li|tr|h[1-6])\s*>/gi, '\n')
  .replace(/<[^>]*>/g, ' ')
  .replace(/&nbsp;/g, ' ').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
  .replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, '&');
const clean = (s) => s
  .replace(/\r\n?/g, '\n')
  .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f​-‏‪-‮⁦-⁩]/g, '')
  .replace(/[ \t]+/g, ' ')
  .replace(/ *\n */g, '\n')
  .replace(/\n{3,}/g, '\n\n')
  .trim();
// v20 G-GMAIL T03: the trailing signature (RFC 3676 "-- " line), URL query
// strings and fragments, email addresses and phone numbers are removed.
const scrub = (s) => {
  let t = s.replace(/\r\n?/g, '\n');
  const sig = t.lastIndexOf('\n-- \n');
  if (sig >= 0) t = t.slice(0, sig);
  return redact(t.replace(/(https?:\/\/[^\s<>"'?#]+)[?#][^\s<>"']*/g, '$1'));
};
const redact = (s) => s
  .replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+/g, '[email]')
  .replace(/(?<![\w+])(?:\+\d{1,3}[ .-]?)?(?:\(\d{2,4}\)[ .-]?|\d{2,4}[ .-])\d{3,4}[ .-]\d{4}(?!\w)/g, '[phone]');
const LOCAL = /(^|\.)(localhost|local|internal|arpa|home|lan|corp|intranet)$/i;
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
const publicUrl = (u) => {
  try {
    const x = parseUrl(u);
    if (!x) return false;
    return x.protocol === 'https:' && !x.username && !x.password && (x.port === '' || x.port === '443')
      && /^[a-z0-9.-]+\.[a-z]{2,}$/i.test(x.hostname) && !LOCAL.test(x.hostname) && u.length <= 2048;
  } catch {
    return false;
  }
};
// A part with a filename, a Content-Disposition of attachment or only an
// attachmentId is never the body. A text part Gmail moved behind an
// attachmentId (a large body) is counted as detached: it is not downloaded.
const walk = (p, acc) => {
  if (!p) return acc;
  if (p.filename || /^\s*attachment\b/i.test(String(header(p.headers, 'content-disposition') ?? ''))) {
    acc.attachments += 1;
    return acc;
  }
  const text = p.mimeType === 'text/plain' ? acc.plain : p.mimeType === 'text/html' ? acc.html : null;
  if (text && typeof p.body?.data === 'string' && p.body.data) text.push(p.body.data);
  else if (text && p.body?.attachmentId) acc.detached += 1;
  else if (p.body?.attachmentId) acc.attachments += 1;
  for (const c of p.parts ?? []) walk(c, acc);
  return acc;
};
return $input.all().map((item, i) => {
  const claim = claims[i].json;
  const r = item.json;
  const base = { message_id: claim.message_id, message_sha256: claim.message_sha256, kind: claim.kind, identity_sha256: claim.identity_sha256 };
  const stop = (action, reason) => ({ json: { ...base, action, reason } });
  if (!Number.isInteger(r.statusCode) || r.statusCode === 429 || r.statusCode >= 500) {
    return stop('release', `gmail_${r.statusCode ?? 'none'}`);
  }
  if (r.statusCode !== 200 || !r.body || typeof r.body !== 'object') return stop('reject', `gmail_${r.statusCode}`);
  const m = r.body;
  if (m.id !== claim.message_id) return stop('reject', 'gmail_id_mismatch');
  // The two-day window is checked again now, before any body is read: an ID
  // from an older page may have aged out since it was listed.
  const at = new Date(Number(m.internalDate));
  if (Number.isNaN(at.getTime())) return stop('reject', 'no_date');
  if (at.getTime() < Date.now() - WINDOW_MS) return stop('reject', 'EXPIRED_OUT_OF_WINDOW');
  if (!(m.sizeEstimate <= MAX_SIZE)) return stop('reject', 'too_large');
  const acc = walk(m.payload, { plain: [], html: [], attachments: 0, detached: 0 });
  const parts = acc.plain.length ? acc.plain : acc.html;
  if (!parts.length) return stop('reject', acc.detached || acc.attachments ? 'HELD_BODY_INSUFFICIENT' : 'empty');
  if (parts.reduce((n, d) => n + d.length, 0) > MAX_B64) return stop('reject', 'too_large');
  let text;
  try {
    text = acc.plain.length ? parts.map(b64).join('\n') : parts.map(b64).map(htmlText).join('\n');
  } catch {
    return stop('reject', 'undecodable');
  }
  text = clean(scrub(text));
  if (!text) return stop('reject', 'empty');
  if (text.length > MAX_BODY) return stop('reject', 'body_too_large');
  const from = String(header(m.payload?.headers, 'from') ?? '');
  const addr = (from.match(/<([^<>\s,"]+@[^<>\s,"]+)>/) ?? from.match(/([^<>\s,"]+@[^<>\s,"]+)/) ?? [])[1];
  if (!addr) return stop('reject', 'no_sender');
  // One mailbox only: a display name can carry a second, quoted address.
  if ((from.match(/@/g) ?? []).length !== 1) return stop('reject', 'sender_ambiguous');
  // From is forgeable, so the allowlist trusts it only when Gmail's own
  // Authentication-Results (the first one, added by mx.google.com above any
  // forged copy) shows DMARC pass for the same domain, or when this account
  // sent the message itself (label SENT).
  const domain = addr.split('@')[1].toLowerCase();
  // Parsed by clause: comments removed, the authserv-id must be exactly
  // mx.google.com, and the one dmarc clause must pass with its own header.from.
  const ar = (m.payload?.headers ?? []).find((h) => /^authentication-results$/i.test(h?.name ?? ''));
  const clauses = String(ar?.value ?? '').replace(/\([^()]*\)/g, ' ').split(';').map((c) => c.trim());
  const dmarc = clauses.slice(1).filter((c) => /^dmarc\s*=/i.test(c));
  const dm = dmarc.length === 1 ? dmarc[0].match(/^dmarc\s*=\s*pass\s[\s\S]*?\bheader\.from\s*=\s*([a-z0-9.-]+)\s*$/i) : null;
  const aligned = clauses[0].toLowerCase() === 'mx.google.com' && !!dm && dm[1].toLowerCase() === domain;
  const self = Array.isArray(m.labelIds) && m.labelIds.includes('SENT');
  if (!aligned && !self) return stop('reject', 'sender_unauthenticated');
  const title = clean(redact(String(header(m.payload?.headers, 'subject') ?? ''))).slice(0, 300) || '(no subject)';
  const url = (text.match(/https:\/\/[^\s<>"')\]]+/g) ?? []).find(publicUrl) ?? null;
  return {
    json: {
      ...base,
      action: 'screen',
      sender: addr.toLowerCase(),
      received_at: at.toISOString(),
      attachments: acc.attachments,
      title,
      text,
      source_url: url,
    },
  };
});
"""

RECORD_OUTCOME = r"""
UPDATE research_mail.gmail_ingest SET state = $2, reason = $3, updated_at = now()
WHERE message_sha256 = $1 AND state = 'claimed'
RETURNING message_sha256, state;
"""

SCREEN_SENDER = r"""
-- The allowlist holds SHA-256 digests of lower-case sender addresses, kept by
-- the owner in the ledger database, never in this workflow or the repository.
-- A label whose policy is 'authenticated' admits any sender that reached this
-- step (DMARC-aligned or the owner's own sent mail); no row keeps the allowlist.
WITH s AS (
  SELECT EXISTS (
    SELECT 1 FROM research_mail.gmail_sender_allow a
    WHERE a.sender_sha256 = encode(sha256(convert_to($2, 'UTF8')), 'hex')
  ) OR EXISTS (
    SELECT 1 FROM research_mail.gmail_ingest i
    JOIN research_mail.gmail_sender_policy p ON p.kind = i.kind
    WHERE i.message_sha256 = $1 AND p.policy = 'authenticated'
  ) AS ok
)
UPDATE research_mail.gmail_ingest g
SET state = CASE WHEN s.ok THEN 'admitted' ELSE 'rejected' END,
    reason = CASE WHEN s.ok THEN NULL ELSE 'sender_not_allowed' END,
    attachments = $3::int, updated_at = now()
FROM s
WHERE g.message_sha256 = $1 AND g.state = 'claimed'
RETURNING g.message_sha256, g.state;
"""

BUILD_PAYLOAD = r"""
// Producer `gmail` (owner decision 2026-12-09): the Gateway keeps these
// reports for review; the Attester queue is per producer, so they are never
// signed or exported from mail alone. Wire contract: blog-data SPEC-0174 (the
// `mail` kind) with the DEC-19 identity v2 = SHA-256('gmail-identity:v2:' ||
// account || ':' || message ID), computed by the ledger at claim time. The
// label stays visible in job_id only.
const mail = new Map($('Normalize Mail').all().map((i) => [i.json.message_sha256, i.json]));
const LABELS = ['news', 'devops', 'business_idea', 'infrastructure'];
return $input.all().filter((i) => i.json.state === 'admitted').map((i) => {
  const m = mail.get(i.json.message_sha256);
  if (!m || !LABELS.includes(m.kind)) throw new Error('GMAIL_PAYLOAD_INVALID');
  const id = m.identity_sha256;
  if (!/^[0-9a-f]{64}$/.test(id ?? '')) throw new Error('GMAIL_IDENTITY_MISSING');
  const item = { item_id: 'mail-1', kind: 'mail', title: m.title, body: m.text };
  if (m.source_url) item.source_url = m.source_url;
  return {
    json: {
      message_sha256: m.message_sha256,
      payload: {
        schema_version: '1.0',
        producer: 'gmail',
        job_id: `gmail-label-${m.kind.replace('_', '-')}`,
        // The schema needs run_id or fire_id; one message is one run.
        run_id: `gmail-${id.slice(0, 32)}`,
        report_kind: 'mail',
        scheduled_at: m.received_at,
        generated_at: m.received_at,
        collected_at: m.received_at,
        source_ref: `gmail:${id}`,
        source_text: `${m.title}\n\n${m.text}`,
        idempotency_key: `gmail-${id.slice(0, 40)}`,
        items: [item],
      },
    },
  };
});
"""

FINALIZE_PAYLOAD = r"""
return $input.all().map((i) => {
  if (!/^[0-9a-f]{64}$/.test(i.json.source_sha256 ?? '')) throw new Error('GMAIL_SOURCE_HASH_MISSING');
  return { json: { message_sha256: i.json.message_sha256, payload: { ...i.json.payload, source_sha256: i.json.source_sha256 } } };
});
"""

CLASSIFY_GATEWAY = r"""
// Only 200/201 with persisted:true completes a message. A 4xx is a definite
// refusal. RESTORE_HOLD refuses before any write, so the claim is released.
// Anything else (5xx, timeout, no answer) is unknown and is never resent
// automatically: the same idempotency key makes a manual resend safe.
const sent = $('Finalize Payload').all();
return $input.all().map((item, i) => {
  const r = item.json;
  const b = r.body && typeof r.body === 'object' ? r.body : {};
  const code = Number.isInteger(r.statusCode) ? r.statusCode : null;
  const error = typeof b.error === 'string' && /^[A-Z_]{1,40}$/.test(b.error) ? b.error : 'UNKNOWN';
  let state;
  let reason = '';
  let id = '';
  if ((code === 200 || code === 201) && b.persisted === true && /^[0-9a-f-]{36}$/.test(b.id ?? '')) {
    state = 'persisted';
    id = b.id;
    reason = code === 200 ? 'duplicate' : '';
  } else if (code === 503 && error === 'RESTORE_HOLD') {
    state = 'released';
    reason = 'gateway_restore_hold';
  } else if (code !== null && code >= 400 && code < 500 && code !== 408 && code !== 429) {
    state = 'rejected';
    reason = `gateway_${code}_${error}`;
  } else {
    state = 'unknown';
    reason = `gateway_${code ?? 'no_response'}`;
  }
  // The submitted source_text hash (exact UTF-8) is the row's content hash.
  const content = sent[i].json.payload?.source_sha256 ?? '';
  return { json: { message_sha256: sent[i].json.message_sha256, state, reason, ingestion_id: id, content_sha256: content } };
});
"""

# v20 G-GMAIL Part B fence: done and finish check the scan generation, not the
# lease. Only these two nodes call them for a decided ID, and both act only
# while this run's lease is live, so a close after finish (lease cleared) or
# after the lease lapsed changes nothing; a newer lease has a new generation.
SETTLE_PENDING = r"""
-- Every pending ID the ledger now holds as seen (processed, rejected, expired
-- or unknown) is done; released or untaken IDs stay pending for the next run.
WITH s AS MATERIALIZED (
  SELECT x.kind, x.scan_generation, u.id
  FROM research_mail.gmail_label_cursor x
  CROSS JOIN LATERAL unnest(x.pending_ids) AS u(id)
  WHERE x.kind = $1 AND x.scan_generation = $2::bigint AND x.lease_until > now()
    AND research_mail.gmail_seen($3, u.id)
)
SELECT $1::text AS kind, $2::text AS scan_generation, count(d.pending) AS settled
FROM s CROSS JOIN LATERAL research_mail.gmail_cursor_done(s.kind, s.scan_generation, s.id) d;
"""

FINISH_LABEL = r"""
-- COMPLETE only when no ID is pending and no page is left; a cap, the time
-- budget or a released ID leaves DEFERRED_WITH_CURSOR.
SELECT $1::text AS kind,
       CASE WHEN EXISTS (
         SELECT 1 FROM research_mail.gmail_label_cursor x
         WHERE x.kind = $1 AND x.scan_generation = $2::bigint AND x.lease_until > now())
       THEN (SELECT f.outcome FROM research_mail.gmail_cursor_finish($1, $2::bigint, false) f)
       ELSE 'NOT_LEASED' END AS outcome;
"""

RECORD_RESULT = r"""
UPDATE research_mail.gmail_ingest
SET state = $2, reason = NULLIF($3, ''), ingestion_id = NULLIF($4, '')::uuid,
    content_sha256 = COALESCE(NULLIF($5, ''), content_sha256), updated_at = now()
WHERE message_sha256 = $1 AND state = 'admitted'
RETURNING message_sha256, state;
"""

g_nodes = [
    node(
        "Every 15 Minutes",
        "scheduleTrigger",
        1.2,
        0,
        {"rule": {"interval": [{"field": "minutes", "minutesInterval": 15}]}},
    ),
    code("Label Queries", 200, LABEL_QUERIES),
    sql(
        "Lease Label",
        300,
        LEASE_LABEL,
        "={{ $json.kind }},{{ $json.q }},{{ $json.account_ref }},{{ $json.policy }}",
    ),
    # Execution order v1 runs Lease Label's three branches one after another,
    # top to bottom: save the listed pages, decide, then settle and finish.
    at(code("Lists To Make", 400, LISTS_TO_MAKE), -300),
    at(
        http(
            "List Page",
            500,
            "GET",
            "=" + GMAIL + "?q={{ encodeURIComponent($json.q) }}&maxResults=100"
            "{{ $json.page_token ? '&pageToken=' + encodeURIComponent($json.page_token) : '' }}",
            "google",
        ),
        -300,
    ),
    at(code("Check Page", 600, CHECK_PAGE), -300),
    at(
        sql(
            "Save Page",
            700,
            SAVE_PAGE,
            "={{ $json.kind }},{{ $json.scan_generation }},{{ $json.ids }},"
            "{{ $json.next_page_token }},{{ $json.token_refused }}",
        ),
        -300,
    ),
    sql(
        "Load Pending",
        400,
        LOAD_PENDING,
        "={{ $json.kind }},{{ $json.scan_generation }},{{ $json.account_ref }}",
    ),
    code("Pick Messages", 600, PICK_MESSAGES),
    code("Take Ten", 700, TAKE_TEN),
    sql(
        "Claim Message",
        800,
        CLAIM_MESSAGE,
        "={{ $json.message_id }},{{ $json.kind }},{{ $json.account_ref }}",
    ),
    code("Claimed Only", 1000, CLAIMED_ONLY),
    http(
        "Get Message",
        1200,
        "GET",
        "=" + GMAIL + "/{{ $json.message_id }}",
        "google",
        query=[("format", "full")],
    ),
    code("Normalize Mail", 1400, NORMALIZE_MAIL),
    if_node("Screen?", 1600, "={{ $json.action === 'screen' }}"),
    sql(
        "Screen Sender",
        1800,
        SCREEN_SENDER,
        "={{ $json.message_sha256 }},{{ $json.sender }},{{ $json.attachments }}",
    ),
    sql(
        "Record Outcome",
        1800,
        RECORD_OUTCOME,
        "={{ $json.message_sha256 }},{{ $json.action === 'release' ? 'released' : 'rejected' }},{{ $json.reason }}",
    ),
    code("Build Payload", 2000, BUILD_PAYLOAD),
    node(
        "Hash Source",
        "crypto",
        2,
        2200,
        {
            "action": "hash",
            "type": "SHA256",
            "value": "={{ $json.payload.source_text }}",
            "dataPropertyName": "source_sha256",
            "encoding": "hex",
        },
    ),
    code("Finalize Payload", 2400, FINALIZE_PAYLOAD),
    http(
        "Send to Gateway",
        2600,
        "POST",
        GATEWAY + "/v1/ingestions",
        "header",
        body="={{ JSON.stringify($json.payload) }}",
    ),
    code("Classify Gateway", 2800, CLASSIFY_GATEWAY),
    sql(
        "Record Result",
        3000,
        RECORD_RESULT,
        "={{ $json.message_sha256 }},{{ $json.state }},{{ $json.reason }},"
        "{{ $json.ingestion_id }},{{ $json.content_sha256 }}",
    ),
    at(
        sql(
            "Settle Pending",
            400,
            SETTLE_PENDING,
            "={{ $json.kind }},{{ $json.scan_generation }},{{ $json.account_ref }}",
        ),
        300,
    ),
    at(
        sql(
            "Finish Label",
            600,
            FINISH_LABEL,
            "={{ $json.kind }},{{ $json.scan_generation }}",
        ),
        300,
    ),
]
g_conn = chain(
    {},
    "Every 15 Minutes",
    "Label Queries",
    "Lease Label",
    "Lists To Make",
    "List Page",
    "Check Page",
    "Save Page",
)
chain(g_conn, "Lease Label", "Load Pending")
chain(g_conn, "Lease Label", "Settle Pending", "Finish Label")
chain(
    g_conn,
    "Load Pending",
    "Pick Messages",
    "Take Ten",
    "Claim Message",
    "Claimed Only",
    "Get Message",
    "Normalize Mail",
    "Screen?",
)
branch(g_conn, "Screen?", 0, "Screen Sender")
branch(g_conn, "Screen?", 1, "Record Outcome")
chain(
    g_conn,
    "Screen Sender",
    "Build Payload",
    "Hash Source",
    "Finalize Payload",
    "Send to Gateway",
    "Classify Gateway",
    "Record Result",
)

# --- Research report email delivery ---------------------------------------

ADVANCE_CURSOR = r"""
-- The cursor moves past every delivery with a final ledger state; a claimed
-- or deferred row ahead of the cursor holds it, so a deferred report is listed
-- again (an open row at or behind the cursor is never listed again and holds
-- nothing; the restore procedure closes it). Only rows of the channel's
-- current generation move it to the ledger maximum: a restored Gateway may
-- number below the rows of an older generation. A generation bump therefore
-- always needs the cursor reset of the restore procedure (README step 4):
-- without it, reports listed again that older-generation rows already hold
-- cannot move the cursor. No row
-- (channel missing or disabled) stops the run: there is no default channel.
UPDATE research_mail.email_channel c
SET last_seq = GREATEST(c.last_seq, COALESCE(
      (SELECT min(l.delivery_seq) - 1 FROM research_mail.delivery_ledger l
        WHERE l.channel = 'email' AND l.delivery_seq > c.last_seq
          AND (l.state = 'claimed'
            OR (l.state = 'deferred' AND (l.next_attempt_at IS NULL OR l.next_attempt_at <= now())))),
      (SELECT max(l.delivery_seq) FROM research_mail.delivery_ledger l
        WHERE l.channel = 'email' AND l.generation = c.generation),
      c.last_seq)),
    updated_at = now()
WHERE c.channel = 'email' AND c.enabled
RETURNING c.last_seq, c.activated_at,
  -- Deferred rows the cursor already passed (a future retry no longer holds
  -- it, so ten waiting rows cannot fill the first Gateway page and hide newer
  -- reports) come back from the ledger once due, at most 5 a run (v4 §4.2).
  (SELECT COALESCE(json_agg(json_build_object('report_id', d.report_id::text,
      'delivery_seq', d.delivery_seq, 'job_id', d.job_id) ORDER BY d.delivery_seq), '[]'::json)
   FROM (SELECT d0.report_id, d0.delivery_seq, d0.job_id FROM research_mail.delivery_ledger d0
         WHERE d0.channel = 'email' AND d0.state = 'deferred' AND d0.next_attempt_at <= now()
           AND d0.delivery_seq <= c.last_seq
         ORDER BY d0.delivery_seq LIMIT 5) d) AS due_rows;
"""

CHANNEL_ENABLED = r"""
return $input.all().filter((i) => Number.isSafeInteger(Number(i.json.last_seq)) && Number(i.json.last_seq) >= 0).slice(0, 1);
"""

PLAN_DELIVERIES = r"""
// Only GET /v1/deliveries 200 lists work. RESTORE_HOLD (503) ends the run
// quietly; any other answer is an error for the operator, and nothing is claimed.
const r = $input.first().json;
if (r.statusCode === 503) return [];
if (r.statusCode !== 200 || !Array.isArray(r.body?.items)) throw new Error(`DELIVERY_LIST_FAILED ${r.statusCode ?? 'none'}`);
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const listed = r.body.items.map((d) => {
  if (!UUID.test(d?.report_id ?? '') || !Number.isSafeInteger(d.delivery_seq) || !/^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$/.test(d.job_id ?? '')
    || typeof d.acknowledged_at !== 'string' || Number.isNaN(Date.parse(d.acknowledged_at))) {
    throw new Error('DELIVERY_ITEM_INVALID');
  }
  return { json: { report_id: d.report_id, delivery_seq: d.delivery_seq, job_id: d.job_id, acknowledged_at: d.acknowledged_at } };
});
// Due deferred rows behind the cursor, from the ledger. They were claimed
// after activation, so the activation time keeps them out of backfill; the
// Gateway recheck before any send still decides whether they may be sent.
const cur = $('Advance Cursor').first().json;
const seen = new Set(listed.map((i) => i.json.report_id));
const due = (Array.isArray(cur.due_rows) ? cur.due_rows : []).filter((d) =>
  UUID.test(d?.report_id ?? '') && Number.isSafeInteger(d.delivery_seq) && typeof d.job_id === 'string' && !seen.has(d.report_id));
return [...listed, ...due.map((d) => ({ json: { report_id: d.report_id, delivery_seq: d.delivery_seq, job_id: d.job_id,
  acknowledged_at: new Date(cur.activated_at).toISOString() } }))];
"""

CLAIM_DELIVERY = r"""
-- One row per (channel, report). A job without an enabled destination is
-- recorded as not_configured and never sent; no default recipient exists.
-- Re-claimed only when deferred and due (next_attempt_at unset or past: a
-- provider wait such as a Telegram retry_after is never cut short), when a
-- stale claim is over an hour old, or
-- when a not_eligible report reappears with a larger delivery_seq. A report
-- acknowledged before the channel was activated is backfill and never sent:
-- a restored Gateway renumbers every delivery, so the cursor alone cannot
-- keep old reports out (found by the isolated live run, 2026-12-09).
-- The row records the channel generation it is claimed under; a claimed row
-- of an older generation (restore fence) is taken back at once, and a re-claim
-- refreshes the generation.
-- A held (disabled) channel claims nothing. The answer carries the generation
-- the run works under; Mark Sending binds it.
INSERT INTO research_mail.delivery_ledger AS l (channel, report_id, delivery_seq, job_id, state, generation)
SELECT 'email', $1::uuid, $2::bigint, $3,
  CASE WHEN $4::timestamptz < c.activated_at THEN 'backfill'
       WHEN EXISTS (SELECT 1 FROM research_mail.email_destination d WHERE d.job_id = $3 AND d.enabled)
       THEN 'claimed' ELSE 'not_configured' END,
  c.generation
FROM research_mail.email_channel c WHERE c.channel = 'email' AND c.enabled
ON CONFLICT (channel, report_id) DO UPDATE
  SET state = 'claimed', reason = NULL, delivery_seq = GREATEST(l.delivery_seq, EXCLUDED.delivery_seq),
      generation = EXCLUDED.generation, next_attempt_at = NULL, updated_at = now()
  WHERE EXCLUDED.state = 'claimed' AND ((l.state = 'deferred' AND (l.next_attempt_at IS NULL OR l.next_attempt_at <= now()))
     OR (l.state = 'claimed' AND (l.updated_at < now() - interval '1 hour' OR l.generation < EXCLUDED.generation))
     OR (l.state = 'not_eligible' AND EXCLUDED.delivery_seq > l.delivery_seq))
RETURNING l.report_id::text AS report_id, l.state, l.generation;
"""

CLAIMED_DELIVERIES = r"""
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
return $input.all().filter((i) => i.json.state === 'claimed' && UUID.test(i.json.report_id ?? ''));
"""

DECIDE_SEND = r"""
// The last check before a provider call: only 200 for this report may send.
// 503 (restore), a failed or timed-out call and any other answer defer it
// without a provider call; 404 (ACK lost or conflict) makes it not eligible
// until it reappears with a larger delivery_seq.
const claims = $('Claimed Deliveries').all();
// 300 s execution budget (D-DELIVERY T03): a run starts no new delivery after
// START_LIMIT_S of the run. The rest are deferred to the next run without a
// provider call. The SMTP client keeps its own timeouts (Nodemailer 10.1.4 in
// n8n 3.4.4: connect 120 s, greeting 30 s, socket 600 s), so a send cut off by
// the execution timeout stays `sending` and is reconciled as unknown.
const START_LIMIT_S = 180;
const started = Date.parse($('Every 10 Minutes').first().json.timestamp ?? '');
const late = Number.isFinite(started) && Date.now() - started > START_LIMIT_S * 1000;
const JOBS = { '6eabd835f969': '뉴스', '25674fbc0bf3': 'DevOps', '8d0925bc571d': '사업 아이디어' };
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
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
const httpsUrl = (u) => {
  try {
    return typeof u === 'string' && parseUrl(u)?.protocol === 'https:' && u.length <= 2048;
  } catch {
    return false;
  }
};
return $input.all().map((item, i) => {
  // One delivery per loop iteration: the claim of this iteration is the one at
  // this node's run index (a run answers exactly one claimed report).
  const claim = claims[$runIndex + i].json;
  const reportId = claim.report_id;
  const r = item.json;
  const d = r.body;
  const generation = claim.generation;
  if (late) return { json: { report_id: reportId, action: 'deferred', reason: 'time_budget' } };
  if (r.statusCode === 404) return { json: { report_id: reportId, action: 'not_eligible', reason: 'gateway_404' } };
  if (r.statusCode !== 200 || d?.report_id !== reportId || !Array.isArray(d.items)) {
    return { json: { report_id: reportId, action: 'deferred', reason: `recheck_${r.statusCode ?? 'no_response'}` } };
  }
  const label = JOBS[d.job_id] ?? '연구';
  // Count contract (v4 §4.1): every valid item is counted; the message says how
  // many are shown and how many were left out by the 50-item cap (and, for
  // Telegram, the 4,096-character limit) or excluded for an empty title.
  const valid = d.items.filter((x) => typeof x?.title === 'string' && x.title.trim() !== '');
  const excluded = d.items.length - valid.length;
  const items = valid.slice(0, 50);
  const capped = valid.length - items.length;
  const subject = `[${label}] ${d.report_date} 연구 보고서 ${valid.length}건`;
  const note = [capped ? `${capped}건 생략(상한 50)` : '', excluded ? `${excluded}건 제외(제목 없음)` : ''].filter(Boolean).join(', ');
  const text = [
    `${label} 연구 보고서 (${d.report_date})`,
    '',
    ...items.map((x) => `- ${x.title}${httpsUrl(x.source_url) ? `\n  ${x.source_url}` : ''}`),
    ...(note ? ['', `전체 ${valid.length}건 중 ${items.length}건 표시: ${note}`] : []),
  ].join('\n');
  const html = `<p>${esc(label)} 연구 보고서 (${esc(d.report_date)})</p><ul>${items
    .map((x) => `<li>${esc(x.title)}${httpsUrl(x.source_url) ? `<br>${esc(x.source_url)}` : ''}</li>`)
    .join('')}</ul>${note ? `<p>전체 ${valid.length}건 중 ${items.length}건 표시: ${esc(note)}</p>` : ''}`;
  return { json: { report_id: reportId, generation, action: 'send', subject, text, html,
    items_total: d.items.length, items_valid: valid.length, items_shown: items.length, items_excluded: excluded, items_omitted: capped } };
});
"""

RECORD_DEFERRAL = r"""
UPDATE research_mail.delivery_ledger SET state = $2, reason = $3,
  next_attempt_at = CASE WHEN $2 = 'deferred' THEN now() END, updated_at = now()
WHERE channel = 'email' AND report_id = $1::uuid AND state = 'claimed'
RETURNING report_id::text AS report_id, state;
"""

MARK_SENDING = r"""
-- Durable intent before the provider call: from here an interrupted run is
-- `sending`, which no run claims again (no automatic resend). This is also the
-- restore fence and the late hold: no row (channel held, or the claim is of an
-- older generation than the run's, $3, or than the channel's) means no
-- provider call and the row is left as it is.
-- The channel row and this report's destination row are read FOR SHARE: a hold
-- (UPDATE of the channel) or a destination disable waits for this statement,
-- or, if it committed first, this statement sees it. Without
-- the lock a statement waiting on the ledger row lock of an overlapping run
-- kept its older view of the channel and passed a hold that had committed.
-- Account budget (v20 E-EMAIL stage 2): general mail sends from the same Gmail
-- account, so the row goes to `sending` only when general_mail.admit_research
-- admits one more message under the shared account lock, which is held until
-- this statement commits. Otherwise this run's own row is deferred
-- (account_budget) for 30 minutes and no row is returned: no provider call.
WITH c AS (
  SELECT generation, from_address, fallback_enabled FROM research_mail.email_channel
  WHERE channel = 'email' AND enabled FOR SHARE
), dst AS (
  SELECT d.job_id, d.to_address FROM research_mail.email_destination d
  JOIN research_mail.delivery_ledger l0 ON l0.job_id = d.job_id
  WHERE l0.channel = 'email' AND l0.report_id = $1::uuid AND d.enabled FOR SHARE OF d
), own AS (
  SELECT l.report_id, l.job_id FROM research_mail.delivery_ledger l, dst d, c
  WHERE l.channel = 'email' AND l.report_id = $1::uuid AND l.state = 'claimed'
    AND d.job_id = l.job_id
    AND l.generation = $3::bigint AND l.generation = c.generation
  FOR UPDATE OF l
), adm AS (
  SELECT own.report_id, own.job_id, general_mail.admit_research(c.from_address) AS ok FROM own, c
), held AS (
  UPDATE research_mail.delivery_ledger l
  SET state = 'deferred', reason = 'account_budget',
      next_attempt_at = now() + interval '30 minutes', updated_at = now()
  FROM adm
  WHERE NOT adm.ok AND l.channel = 'email' AND l.report_id = adm.report_id AND l.state = 'claimed'
)
UPDATE research_mail.delivery_ledger l
SET state = 'sending', attempts = l.attempts + 1, content_sha256 = $2,
    destination_sha256 = encode(sha256(convert_to(d.to_address, 'UTF8')), 'hex'),
    intent_at = now(), updated_at = now()
FROM dst d, c, adm
WHERE adm.ok AND l.channel = 'email' AND l.report_id = adm.report_id AND l.state = 'claimed'
  AND d.job_id = adm.job_id
RETURNING l.report_id::text AS report_id, l.attempts, d.to_address, c.from_address, c.fallback_enabled, l.generation;
"""

JOIN_MESSAGE = r"""
// Mark Sending answers only for a row it moved to `sending`. Anything else
// (held channel, older generation) reaches no provider node.
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const render = new Map($('Hash Content').all().map((i) => [i.json.report_id, i.json]));
return $input.all().filter((i) => UUID.test(i.json.report_id ?? '') && Number.isInteger(i.json.attempts) && i.json.attempts >= 1).map((i) => {
  const m = render.get(i.json.report_id);
  if (!m) throw new Error('DELIVERY_RENDER_MISSING');
  return { json: { ...m, to_address: i.json.to_address, from_address: i.json.from_address,
    fallback_enabled: i.json.fallback_enabled === true, attempts: i.json.attempts, generation: i.json.generation } };
});
"""

CLASSIFY_SEND = r"""
// accepted -> sent. A failure the SMTP client reports before the server took
// the message (connect, DNS, TLS, greeting, login, a 4xx before DATA) is
// definite: the fallback SMTP may try once when the owner enabled it,
// otherwise the report is deferred to the next run (failed after 3 attempts).
// A 5xx refusal is final. Anything else, above all a timeout or a dropped
// connection after DATA, is unknown and is never resent automatically.
// Success and error outputs run this node separately; the loop handles one
// delivery at a time, so the message is the source node's latest item.
const FALLBACK = __FALLBACK__;
// An SMTP reply code opens the message or follows ": " and is followed by a
// space or '-'; a port such as ":587" at the end of an address is not one.
const reply = (e) => Number((e.match(/(?:^|:\s+)([2-5]\d\d)(?=[\s-])/) ?? [])[1] ?? 0);
return $input.all().map((item) => {
  const m = $('__SOURCE__').last().json;
  const r = item.json;
  const e = typeof r.error === 'string' ? r.error : typeof r.error?.message === 'string' ? r.error.message : '';
  let state;
  let reason = '';
  let receipt = '';
  if (!e && Array.isArray(r.accepted) && r.accepted.length === 1 && (r.rejected ?? []).length === 0) {
    state = 'sent';
    reason = FALLBACK ? 'fallback_smtp' : '';
    // The provider's acceptance receipt; Record Send stores only its SHA-256.
    receipt = typeof r.messageId === 'string' ? r.messageId.replace(/,/g, '').slice(0, 998) : '';
  } else if (reply(e) >= 500 && !/ETIMEDOUT|timeout/i.test(e)) {
    state = 'failed';
    reason = 'smtp_5xx';
  } else if (reply(e) >= 400 || /ECONNREFUSED|ENOTFOUND|EAI_AGAIN|EHOSTUNREACH|ENETUNREACH|Greeting never received|EAUTH|Invalid login|certificate|self[- ]signed/i.test(e)) {
    state = m.attempts >= 3 ? 'failed' : 'deferred';
    reason = FALLBACK ? 'fallback_smtp_definite' : 'smtp_definite';
  } else {
    state = 'unknown';
    reason = FALLBACK ? 'fallback_smtp_unknown' : 'smtp_unknown';
  }
  const next = !FALLBACK && reason === 'smtp_definite' && m.fallback_enabled === true ? 'fallback' : 'record';
  return { json: { ...(next === 'fallback' ? m : {}), report_id: m.report_id, generation: m.generation, state, reason, next, receipt, retry_after: '' } };
});
"""

RECORD_SEND = r"""
-- sent_at is the provider acceptance time; delivery to the mailbox or chat is
-- confirmed separately (delivery_confirmed_at). The receipt is a bounded,
-- secret-free reference: SMTP messageId as its SHA-256, Telegram message_id.
-- A deferral carries its earliest retry time ($5 seconds, 0 = next run).
UPDATE research_mail.delivery_ledger
SET state = $2, reason = NULLIF($3, ''), sent_at = CASE WHEN $2 = 'sent' THEN now() END,
    provider_receipt_ref = CASE WHEN $2 = 'sent' AND $4 <> '' THEN __RECEIPT__ END,
    next_attempt_at = CASE WHEN $2 = 'deferred' THEN now() + make_interval(secs => COALESCE(NULLIF($5, '')::integer, 0)) END,
    updated_at = now()
WHERE channel = 'email' AND report_id = $1::uuid AND state = 'sending'
  -- Only the run that moved the row to sending records it: after a restore a
  -- late answer of an older-generation run cannot land on a newer run's row.
  AND generation = $6::bigint
RETURNING report_id::text AS report_id, state;
"""
EMAIL_RECORD_SEND = RECORD_SEND.replace(
    "__RECEIPT__", "'smtp:' || encode(sha256(convert_to($4, 'UTF8')), 'hex')"
)
TG_RECORD_SEND = RECORD_SEND.replace(
    "__RECEIPT__", "CASE WHEN $4 ~ '^[0-9]{1,19}$' THEN 'telegram:' || $4 END"
)


FALLBACK_INTENT = r"""
-- The fallback SMTP is a second provider call: it needs the same fence as the
-- first. Only a row still `sending` under this run's generation, in an enabled
-- channel of that generation, may go on. Otherwise no fallback call is made and,
-- when the row is this run's own, it is recorded `deferred` (fallback_held) so
-- it is re-claimable after the resume (also when the fallback was switched off): the primary SMTP definitely failed
-- before the server took the message, so a later send is not a second delivery.
-- A row of another generation or no longer `sending` is left as it is.
-- The channel row and this report's destination row are read FOR SHARE: a hold
-- (UPDATE of the channel) or a destination disable waits for this statement,
-- or, if it committed first, this statement sees it. Without
-- the lock a statement waiting on the ledger row lock of an overlapping run
-- kept its older view of the channel and passed a hold that had committed.
WITH c AS (
  SELECT generation, from_address FROM research_mail.email_channel
  WHERE channel = 'email' AND enabled AND fallback_enabled FOR SHARE
), dst AS (
  SELECT d.job_id, d.to_address FROM research_mail.email_destination d
  JOIN research_mail.delivery_ledger l0 ON l0.job_id = d.job_id
  WHERE l0.channel = 'email' AND l0.report_id = $1::uuid AND d.enabled FOR SHARE OF d
), ok AS (
  UPDATE research_mail.delivery_ledger l
  SET updated_at = now()
  FROM dst d, c
  WHERE l.channel = 'email' AND l.report_id = $1::uuid AND l.state = 'sending'
    AND d.job_id = l.job_id
    AND l.generation = $2::bigint AND l.generation = c.generation
  RETURNING l.report_id::text AS report_id, d.to_address, c.from_address
), held AS (
  UPDATE research_mail.delivery_ledger l
  SET state = 'deferred', reason = 'fallback_held', updated_at = now()
  WHERE l.channel = 'email' AND l.report_id = $1::uuid AND l.state = 'sending'
    AND l.generation = $2::bigint AND NOT EXISTS (SELECT 1 FROM ok)
)
SELECT report_id, to_address, from_address FROM ok;
"""

JOIN_FALLBACK = r"""
// Only a row the fallback guard answered for goes on to the fallback SMTP.
const msg = new Map($('Use Fallback?').all().map((i) => [i.json.report_id, i.json]));
return $input.all().filter((i) => msg.has(i.json.report_id)).map((i) => ({
  json: { ...msg.get(i.json.report_id), to_address: i.json.to_address, from_address: i.json.from_address },
}));
"""


def email(name, x):
    return node(
        name,
        "emailSend",
        2.1,
        x,
        {
            "fromEmail": "={{ $json.from_address }}",
            "toEmail": "={{ $json.to_address }}",
            "subject": "={{ $json.subject }}",
            "emailFormat": "both",
            "text": "={{ $json.text }}",
            "html": "={{ $json.html }}",
            "options": {"appendAttribution": False},
        },
        onError="continueErrorOutput",
        retryOnFail=False,
    )


def classifier(name, x, fallback, source):
    js = CLASSIFY_SEND.replace("__FALLBACK__", "true" if fallback else "false").replace(
        "__SOURCE__", source
    )
    return code(name, x, js)


d_nodes = [
    node(
        "Every 10 Minutes",
        "scheduleTrigger",
        1.2,
        0,
        {"rule": {"interval": [{"field": "minutes", "minutesInterval": 10}]}},
    ),
    sql("Advance Cursor", 200, ADVANCE_CURSOR, ""),
    code("Channel Enabled", 400, CHANNEL_ENABLED),
    http(
        "List Deliveries",
        600,
        "GET",
        GATEWAY + "/v1/deliveries",
        "header",
        query=[("after", "={{ $json.last_seq }}"), ("limit", "10")],
    ),
    code("Plan Deliveries", 800, PLAN_DELIVERIES),
    sql(
        "Claim Delivery",
        1000,
        CLAIM_DELIVERY,
        "={{ $json.report_id }},{{ $json.delivery_seq }},{{ $json.job_id }},{{ $json.acknowledged_at }}",
    ),
    code("Claimed Deliveries", 1200, CLAIMED_DELIVERIES),
    http(
        "Recheck Delivery",
        1400,
        "GET",
        "=" + GATEWAY + "/v1/deliveries/{{ $json.report_id }}",
        "header",
    ),
    code("Decide Send", 1600, DECIDE_SEND),
    if_node("Send?", 1800, "={{ $json.action === 'send' }}"),
    sql(
        "Record Deferral",
        2000,
        RECORD_DEFERRAL,
        "={{ $json.report_id }},{{ $json.action }},{{ $json.reason }}",
    ),
    node(
        "Hash Content",
        "crypto",
        2,
        2000,
        {
            "action": "hash",
            "type": "SHA256",
            "value": "={{ $json.text }}",
            "dataPropertyName": "content_sha256",
            "encoding": "hex",
        },
    ),
    sql(
        "Mark Sending",
        2200,
        MARK_SENDING,
        "={{ $json.report_id }},{{ $json.content_sha256 }},{{ $json.generation }}",
    ),
    code("Join Message", 2400, JOIN_MESSAGE),
    email("Send Email", 2600),
    classifier("Classify Send", 2800, False, "Join Message"),
    if_node("Use Fallback?", 3000, "={{ $json.next === 'fallback' }}"),
    sql(
        "Fallback Intent",
        3200,
        FALLBACK_INTENT,
        "={{ $json.report_id }},{{ $json.generation }}",
    ),
    code("Join Fallback", 3400, JOIN_FALLBACK),
    email("Send Email (Fallback)", 3600),
    classifier("Classify Fallback", 3800, True, "Join Fallback"),
    sql(
        "Record Send",
        4000,
        EMAIL_RECORD_SEND,
        "={{ $json.report_id }},{{ $json.state }},{{ $json.reason }},{{ $json.receipt || '' }},{{ $json.retry_after || '' }},{{ $json.generation }}",
    ),
]
d_conn = chain(
    {},
    "Every 10 Minutes",
    "Advance Cursor",
    "Channel Enabled",
    "List Deliveries",
    "Plan Deliveries",
    "Claim Delivery",
    "Claimed Deliveries",
    "Loop Over Items",
)
branch(d_conn, "Loop Over Items", 1, "Recheck Delivery")
chain(d_conn, "Recheck Delivery", "Decide Send", "Send?")
branch(d_conn, "Send?", 0, "Hash Content")
branch(d_conn, "Send?", 1, "Record Deferral")
chain(
    d_conn,
    "Hash Content",
    "Mark Sending",
    "Join Message",
    "Send Email",
    "Classify Send",
    "Use Fallback?",
)
branch(d_conn, "Send Email", 1, "Classify Send")
branch(d_conn, "Use Fallback?", 0, "Fallback Intent")
chain(d_conn, "Fallback Intent", "Join Fallback", "Send Email (Fallback)")
branch(d_conn, "Use Fallback?", 1, "Record Send")
chain(d_conn, "Send Email (Fallback)", "Classify Fallback", "Record Send")
branch(d_conn, "Record Send", 0, "Loop Over Items")
branch(d_conn, "Record Deferral", 0, "Loop Over Items")
branch(d_conn, "Send Email (Fallback)", 1, "Classify Fallback")

# --- Research report Telegram delivery (one bot per job) -----------------

BOTS = [
    ("news", "6eabd835f969", "Send Telegram (News)"),
    ("devops", "25674fbc0bf3", "Send Telegram (DevOps)"),
    ("business", "8d0925bc571d", "Send Telegram (Business)"),
]


def tg(query):
    return (
        query.replace("email_channel", "telegram_channel")
        .replace("email_destination", "telegram_destination")
        .replace("'email'", "'telegram'")
    )


TG_DECIDE = DECIDE_SEND.replace(
    """  const note = [capped ? `${capped}건 생략(상한 50)` : '', excluded ? `${excluded}건 제외(제목 없음)` : ''].filter(Boolean).join(', ');
  const text = [
    `${label} 연구 보고서 (${d.report_date})`,
    '',
    ...items.map((x) => `- ${x.title}${httpsUrl(x.source_url) ? `\\n  ${x.source_url}` : ''}`),
    ...(note ? ['', `전체 ${valid.length}건 중 ${items.length}건 표시: ${note}`] : []),
  ].join('\\n');""",
    """  // Telegram takes 4,096 characters: keep whole lines and say exactly how many
  // valid items are shown and how many the cap or the length left out.
  const head = [`${esc(label)} 연구 보고서 (${esc(d.report_date)})`, ''];
  // n8n sends Markdown when parse_mode is empty, which breaks on '_' or '*' in a
  // title; HTML with &, < and > escaped is exact.
  const lines = items.map((x) => `- ${esc(x.title)}${httpsUrl(x.source_url) ? `\\n  ${esc(x.source_url)}` : ''}`);
  const tail = (k) => {
    const omitted = capped + (lines.length - k);
    const parts = [omitted ? `${omitted}건 생략` : '', excluded ? `${excluded}건 제외(제목 없음)` : ''].filter(Boolean);
    return parts.length ? ['', `전체 ${valid.length}건 중 ${k}건 표시: ${parts.join(', ')}`] : [];
  };
  let kept = lines.length;
  while (kept > 0 && [...head, ...lines.slice(0, kept), ...tail(kept)].join('\\n').length > 4000) kept -= 1;
  const note = tail(kept).join('');
  const text = [...head, ...lines.slice(0, kept), ...tail(kept)].join('\\n');""",
).replace(
    "items_shown: items.length, items_excluded: excluded, items_omitted: capped",
    "items_shown: kept, items_excluded: excluded, items_omitted: capped + (lines.length - kept)",
)
assert TG_DECIDE != DECIDE_SEND

TG_MARK_SENDING = r"""
-- Durable intent before the provider call; `sending` is never claimed again.
-- Restore fence and late hold: no row means no provider call (see email flow).
-- The channel row and this report's destination row are read FOR SHARE, so a
-- committed channel hold or destination disable is never passed.
WITH c AS (
  SELECT generation FROM research_mail.telegram_channel
  WHERE channel = 'telegram' AND enabled FOR SHARE
), dst AS (
  SELECT d.job_id, d.chat_id FROM research_mail.telegram_destination d
  JOIN research_mail.delivery_ledger l0 ON l0.job_id = d.job_id
  WHERE l0.channel = 'telegram' AND l0.report_id = $1::uuid AND d.enabled FOR SHARE OF d
)
UPDATE research_mail.delivery_ledger l
SET state = 'sending', attempts = l.attempts + 1, content_sha256 = $2,
    destination_sha256 = encode(sha256(convert_to(d.chat_id, 'UTF8')), 'hex'),
    intent_at = now(), updated_at = now()
FROM dst d, c
WHERE l.channel = 'telegram' AND l.report_id = $1::uuid AND l.state = 'claimed'
  AND d.job_id = l.job_id
  AND l.generation = $3::bigint AND l.generation = c.generation
RETURNING l.report_id::text AS report_id, l.attempts, l.job_id, d.chat_id, l.generation;
"""

TG_JOIN = r"""
// Mark Sending answers only for a row it moved to `sending`. Anything else
// (held channel, older generation) reaches no provider node.
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const render = new Map($('Hash Content').all().map((i) => [i.json.report_id, i.json]));
return $input.all().filter((i) => UUID.test(i.json.report_id ?? '') && Number.isInteger(i.json.attempts) && i.json.attempts >= 1).map((i) => {
  const m = render.get(i.json.report_id);
  if (!m) throw new Error('DELIVERY_RENDER_MISSING');
  return { json: { report_id: m.report_id, text: m.text, chat_id: i.json.chat_id, job_id: i.json.job_id, attempts: i.json.attempts, generation: i.json.generation } };
});
"""

TG_CLASSIFY = r"""
// ok -> sent. Telegram refusing the request (400 chat not found, 401, 403
// bot blocked, 404) is final. 429 and a failure before the connection
// (connect, DNS, TLS) are definite: deferred to the next run, failed after
// 3 attempts. A timeout, a 5xx or a dropped connection may have delivered
// the message: unknown, never resent automatically. Success and error
// outputs run this node separately; the loop handles one delivery at a time,
// so the message is Join Message's latest item.
return $input.all().map((item) => {
  const m = $('Join Message').last().json;
  const r = item.json;
  const e = typeof r.error === 'string' ? r.error : typeof r.error?.message === 'string' ? r.error.message : '';
  let state;
  let reason = '';
  let receipt = '';
  let retryAfter = '';
  if (!e && r.ok === true && Number.isInteger(r.result?.message_id)) {
    state = 'sent';
    receipt = String(r.result.message_id);
  } else if (/Too Many Requests|retry after|\b429\b/i.test(e)) {
    // n8n 3.4.4 passes the Bot API description ("Too Many Requests: retry
    // after N") as the error. The wait is persisted as next_attempt_at and is
    // not an attempt failure; without a usable N a conservative 600 s is used
    // and marked estimated. Never sooner than Telegram asked.
    const n = Number((e.match(/retry after (\d+)/i) ?? [])[1]);
    // A known positive wait is kept as given (never shortened to the estimate).
    const known = Number.isInteger(n) && n > 0;
    state = 'deferred';
    reason = known ? 'telegram_429' : 'telegram_429_estimated';
    retryAfter = String(known ? Math.min(n, 2147483647) : 600);
  } else if (/Bad Request|Unauthorized|Forbidden|Not Found|chat not found|bot was blocked|\b40[0134]\b/i.test(e)) {
    state = 'failed';
    reason = 'telegram_refused';
  } else if (/ECONNREFUSED|ENOTFOUND|EAI_AGAIN|EHOSTUNREACH|ENETUNREACH|certificate|self[- ]signed/i.test(e)) {
    state = m.attempts >= 3 ? 'failed' : 'deferred';
    reason = 'telegram_definite';
  } else {
    state = 'unknown';
    reason = 'telegram_unknown';
  }
  return { json: { report_id: m.report_id, generation: m.generation, state, reason, receipt, retry_after: retryAfter } };
});
"""

TG_NO_BOT = r"""
// A destination for a job that has no bot node: recorded, never sent.
return $input.all().map((i) => ({ json: { report_id: i.json.report_id, generation: i.json.generation, state: 'failed', reason: 'no_bot_for_job' } }));
"""


def telegram(name, x):
    return node(
        name,
        "telegram",
        1.2,
        x,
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
        onError="continueErrorOutput",
        retryOnFail=False,
    )


def route_rule(key, job):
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
                    "id": f"job-{key}",
                    "leftValue": "={{ $json.job_id }}",
                    "rightValue": job,
                    "operator": {"type": "string", "operation": "equals"},
                }
            ],
            "combinator": "and",
        },
        "renameOutput": True,
        "outputKey": key,
    }


t_nodes = [
    node(
        "Every 10 Minutes",
        "scheduleTrigger",
        1.2,
        0,
        {"rule": {"interval": [{"field": "minutes", "minutesInterval": 10}]}},
    ),
    sql("Advance Cursor", 200, tg(ADVANCE_CURSOR), ""),
    code("Channel Enabled", 400, CHANNEL_ENABLED),
    http(
        "List Deliveries",
        600,
        "GET",
        GATEWAY + "/v1/deliveries",
        "header",
        query=[("after", "={{ $json.last_seq }}"), ("limit", "10")],
    ),
    code("Plan Deliveries", 800, PLAN_DELIVERIES),
    sql(
        "Claim Delivery",
        1000,
        tg(CLAIM_DELIVERY),
        "={{ $json.report_id }},{{ $json.delivery_seq }},{{ $json.job_id }},{{ $json.acknowledged_at }}",
    ),
    code("Claimed Deliveries", 1200, CLAIMED_DELIVERIES),
    http(
        "Recheck Delivery",
        1400,
        "GET",
        "=" + GATEWAY + "/v1/deliveries/{{ $json.report_id }}",
        "header",
    ),
    code("Decide Send", 1600, TG_DECIDE),
    if_node("Send?", 1800, "={{ $json.action === 'send' }}"),
    sql(
        "Record Deferral",
        2000,
        tg(RECORD_DEFERRAL),
        "={{ $json.report_id }},{{ $json.action }},{{ $json.reason }}",
    ),
    node(
        "Hash Content",
        "crypto",
        2,
        2000,
        {
            "action": "hash",
            "type": "SHA256",
            "value": "={{ $json.text }}",
            "dataPropertyName": "content_sha256",
            "encoding": "hex",
        },
    ),
    sql(
        "Mark Sending",
        2200,
        TG_MARK_SENDING,
        "={{ $json.report_id }},{{ $json.content_sha256 }},{{ $json.generation }}",
    ),
    code("Join Message", 2400, TG_JOIN),
    node(
        "Route Job",
        "switch",
        3.2,
        2600,
        {
            "rules": {"values": [route_rule(k, j) for k, j, _ in BOTS]},
            "options": {"fallbackOutput": "extra"},
        },
    ),
    *[telegram(n, 2800) for _, _, n in BOTS],
    *[
        code(
            f"Classify Telegram ({k.capitalize() if k != 'devops' else 'DevOps'})",
            3000,
            TG_CLASSIFY,
        )
        for k, j, _ in BOTS
    ],
    code("No Bot", 3000, TG_NO_BOT),
    sql(
        "Record Send",
        3200,
        tg(TG_RECORD_SEND),
        "={{ $json.report_id }},{{ $json.state }},{{ $json.reason }},{{ $json.receipt || '' }},{{ $json.retry_after || '' }},{{ $json.generation }}",
    ),
]
t_conn = chain(
    {},
    "Every 10 Minutes",
    "Advance Cursor",
    "Channel Enabled",
    "List Deliveries",
    "Plan Deliveries",
    "Claim Delivery",
    "Claimed Deliveries",
    "Loop Over Items",
)
branch(t_conn, "Loop Over Items", 1, "Recheck Delivery")
chain(t_conn, "Recheck Delivery", "Decide Send", "Send?")
branch(t_conn, "Send?", 0, "Hash Content")
branch(t_conn, "Send?", 1, "Record Deferral")
chain(t_conn, "Hash Content", "Mark Sending", "Join Message", "Route Job")
for index, (k, _, send) in enumerate(BOTS):
    cls = f"Classify Telegram ({k.capitalize() if k != 'devops' else 'DevOps'})"
    branch(t_conn, "Route Job", index, send)
    branch(t_conn, send, 0, cls)
    branch(t_conn, send, 1, cls)
    branch(t_conn, cls, 0, "Record Send")
branch(t_conn, "Route Job", len(BOTS), "No Bot")
branch(t_conn, "No Bot", 0, "Record Send")
branch(t_conn, "Record Send", 0, "Loop Over Items")
branch(t_conn, "Record Deferral", 0, "Loop Over Items")

for fname, wf in (
    (
        "research-telegram-delivery.json",
        flow(
            "ResearchTelgSend",
            "Research Mail: Report Telegram Delivery",
            with_loop(t_nodes),
            t_conn,
        ),
    ),
    (
        "gmail-ingestion.json",
        flow(
            "ResearchMailRecv", "Research Mail: Gmail Label Ingestion", g_nodes, g_conn
        ),
    ),
    (
        "research-email-delivery.json",
        flow(
            "ResearchMailSend",
            "Research Mail: Report Email Delivery",
            with_loop(d_nodes),
            d_conn,
        ),
    ),
):
    (OUT / fname).write_text(
        json.dumps(wf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
print("written", OUT)
