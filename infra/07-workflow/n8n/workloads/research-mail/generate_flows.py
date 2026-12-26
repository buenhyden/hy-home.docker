"""Generate the research-mail n8n workflow.

Usage: python3 generate_flows.py [OUT_DIR]  (default: this folder). The
gmail-ingestion.json file is generated; edit this file, never the JSON.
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

for fname, wf in (
    (
        "gmail-ingestion.json",
        flow(
            "ResearchMailRecv", "Research Mail: Gmail Label Ingestion", g_nodes, g_conn
        ),
    ),
):
    (OUT / fname).write_text(
        json.dumps(wf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
print("written", OUT)
