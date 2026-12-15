-- Research mail ledger (SPEC-0276 TSK-0046 W59). Not applied by any
-- automation: the owner runs it in a dedicated mng-pg database whose role is
-- the n8n Postgres credential for these two workflows. No address, message
-- ID, mail text or token is stored here except the owner-entered email
-- destinations and from-address, which never leave this database.

CREATE SCHEMA IF NOT EXISTS research_mail;

-- Gmail label ingestion: one row per Gmail message, keyed by
-- SHA-256('gmail:' || Gmail message ID).
CREATE TABLE IF NOT EXISTS research_mail.gmail_ingest (
    message_sha256 text PRIMARY KEY CHECK (message_sha256 ~ '^[0-9a-f]{64}$'),
    kind text NOT NULL CHECK (kind IN ('news', 'devops', 'business_idea', 'infrastructure')),
    state text NOT NULL CHECK (state IN (
        'claimed', 'released', 'rejected', 'admitted', 'persisted', 'unknown')),
    reason text CHECK (reason IS NULL OR reason ~ '^[a-z0-9_A-Z]{1,80}$'),
    attachments integer CHECK (attachments IS NULL OR attachments >= 0),
    ingestion_id uuid,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

-- Owner-kept sender allowlist: SHA-256 of the lower-case address only.
CREATE TABLE IF NOT EXISTS research_mail.gmail_sender_allow (
    sender_sha256 text PRIMARY KEY CHECK (sender_sha256 ~ '^[0-9a-f]{64}$')
);

-- Owner-kept sender policy per label (owner option B, 2026-12-12). 'allowlist'
-- admits only senders in gmail_sender_allow; 'authenticated' admits any sender
-- the flow already accepted as DMARC-aligned or as the owner's own sent mail,
-- because the owner's manual label is the intent. No row means 'allowlist'.
CREATE TABLE IF NOT EXISTS research_mail.gmail_sender_policy (
    kind text PRIMARY KEY CHECK (kind IN ('news', 'devops', 'business_idea', 'infrastructure')),
    policy text NOT NULL CHECK (policy IN ('allowlist', 'authenticated')),
    updated_at timestamptz NOT NULL DEFAULT now()
);

-- Email channel: one row. last_seq is the Gateway delivery cursor; set it to
-- the current maximum delivery_seq when enabling, so no past report is sent.
-- enabled=false is the hold: no new send starts. generation is the restore
-- fence: a restore sets enabled=false and generation = generation + 1 in one
-- statement, and a ledger row claimed under an older generation never reaches
-- the provider (see README, restore procedure).
CREATE TABLE IF NOT EXISTS research_mail.email_channel (
    channel text PRIMARY KEY CHECK (channel = 'email'),
    enabled boolean NOT NULL DEFAULT false,
    last_seq bigint NOT NULL CHECK (last_seq >= 0),
    from_address text NOT NULL,
    fallback_enabled boolean NOT NULL DEFAULT false,
    generation bigint NOT NULL DEFAULT 1 CHECK (generation >= 1),
    updated_at timestamptz NOT NULL DEFAULT now(),
    -- Reports acknowledged before this time are backfill and never sent.
    activated_at timestamptz NOT NULL DEFAULT now()
);

-- Per-job destination. A job without an enabled row is not_configured.
CREATE TABLE IF NOT EXISTS research_mail.email_destination (
    job_id text PRIMARY KEY CHECK (job_id ~ '^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$'),
    to_address text NOT NULL,
    enabled boolean NOT NULL DEFAULT false
);

-- Telegram channel: one row, its own cursor, set like email_channel.
CREATE TABLE IF NOT EXISTS research_mail.telegram_channel (
    channel text PRIMARY KEY CHECK (channel = 'telegram'),
    enabled boolean NOT NULL DEFAULT false,
    last_seq bigint NOT NULL CHECK (last_seq >= 0),
    generation bigint NOT NULL DEFAULT 1 CHECK (generation >= 1),
    updated_at timestamptz NOT NULL DEFAULT now(),
    activated_at timestamptz NOT NULL DEFAULT now()
);

-- Per-job Telegram chat. The bot is the job's own node credential in the
-- workflow; a job without an enabled row is not_configured.
CREATE TABLE IF NOT EXISTS research_mail.telegram_destination (
    job_id text PRIMARY KEY CHECK (job_id ~ '^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$'),
    chat_id text NOT NULL CHECK (chat_id ~ '^(-?[0-9]{1,20}|@[A-Za-z0-9_]{5,32})$'),
    enabled boolean NOT NULL DEFAULT false
);

-- Delivery ledger: one row per (channel, report). `sending` is the durable
-- intent written before the provider call and is never claimed again.
CREATE TABLE IF NOT EXISTS research_mail.delivery_ledger (
    channel text NOT NULL CHECK (channel IN ('email', 'telegram')),
    report_id uuid NOT NULL,
    delivery_seq bigint NOT NULL CHECK (delivery_seq > 0),
    job_id text NOT NULL,
    state text NOT NULL CHECK (state IN (
        'claimed', 'not_configured', 'not_eligible', 'backfill', 'deferred',
        'sending', 'sent', 'failed', 'unknown')),
    reason text CHECK (reason IS NULL OR reason ~ '^[a-z0-9_A-Z]{1,80}$'),
    attempts integer NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    content_sha256 text CHECK (content_sha256 IS NULL OR content_sha256 ~ '^[0-9a-f]{64}$'),
    destination_sha256 text CHECK (destination_sha256 IS NULL OR destination_sha256 ~ '^[0-9a-f]{64}$'),
    -- The channel generation this row was claimed under (restore fence).
    generation bigint NOT NULL DEFAULT 1 CHECK (generation >= 1),
    intent_at timestamptz,
    sent_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (channel, report_id)
);
CREATE INDEX IF NOT EXISTS delivery_ledger_open
    ON research_mail.delivery_ledger (channel, delivery_seq)
    WHERE state IN ('claimed', 'deferred');

-- Re-run on a ledger created before the restore fence existed.
ALTER TABLE research_mail.email_channel ADD COLUMN IF NOT EXISTS generation bigint NOT NULL DEFAULT 1 CHECK (generation >= 1);
ALTER TABLE research_mail.telegram_channel ADD COLUMN IF NOT EXISTS generation bigint NOT NULL DEFAULT 1 CHECK (generation >= 1);
ALTER TABLE research_mail.delivery_ledger ADD COLUMN IF NOT EXISTS generation bigint NOT NULL DEFAULT 1 CHECK (generation >= 1);

-- D-DELIVERY T03 (v18, additive; re-runnable). sent_at keeps its meaning and
-- is the provider acceptance time; no second acceptance column is added.
-- next_attempt_at: earliest retry of a deferred row. Rows deferred before this
-- column existed keep NULL, which is due at once (their policy was "next run").
-- provider_receipt_ref: bounded secret-free receipt (smtp:<sha256 of messageId>
-- or telegram:<message_id>); NULL for older sent rows, never back-filled.
-- delivery_confirmed_at / delivery_evidence_ref: final arrival, set only by an
-- operator reconciliation with its evidence reference; never derived from sent.
ALTER TABLE research_mail.delivery_ledger ADD COLUMN IF NOT EXISTS next_attempt_at timestamptz;
ALTER TABLE research_mail.delivery_ledger ADD COLUMN IF NOT EXISTS provider_receipt_ref text
    CHECK (provider_receipt_ref IS NULL OR provider_receipt_ref ~ '^(smtp:[0-9a-f]{64}|telegram:[0-9]{1,19})$');
ALTER TABLE research_mail.delivery_ledger ADD COLUMN IF NOT EXISTS delivery_confirmed_at timestamptz;
ALTER TABLE research_mail.delivery_ledger ADD COLUMN IF NOT EXISTS delivery_evidence_ref text
    CHECK (delivery_evidence_ref IS NULL OR delivery_evidence_ref ~ '^[A-Za-z0-9_.:/#-]{1,200}$');
COMMENT ON COLUMN research_mail.delivery_ledger.sent_at IS 'provider acceptance time (SMTP accepted / Telegram ok); not arrival';

-- G-GMAIL (v19, owner decisions DEC-18 and DEC-19, 2026-12-11).
-- DEC-19: the duplicate key is the account plus the Gmail message ID
-- (identity_sha256); the cleaned body is hashed separately (content_sha256).
-- Rows keyed only by the old SHA-256('gmail:' || id) stay valid aliases, so
-- a message already handled is never submitted again under the new key, and
-- a message whose identity is known but whose body changed is not new mail.
ALTER TABLE research_mail.gmail_ingest ADD COLUMN IF NOT EXISTS account_ref text;
ALTER TABLE research_mail.gmail_ingest ADD COLUMN IF NOT EXISTS identity_sha256 text
    CHECK (identity_sha256 IS NULL OR identity_sha256 ~ '^[0-9a-f]{64}$');
ALTER TABLE research_mail.gmail_ingest ADD COLUMN IF NOT EXISTS content_sha256 text
    CHECK (content_sha256 IS NULL OR content_sha256 ~ '^[0-9a-f]{64}$');
CREATE UNIQUE INDEX IF NOT EXISTS gmail_ingest_identity
    ON research_mail.gmail_ingest (identity_sha256) WHERE identity_sha256 IS NOT NULL;

CREATE OR REPLACE FUNCTION research_mail.gmail_identity(p_account text, p_message_id text)
RETURNS text LANGUAGE sql IMMUTABLE AS $$
  SELECT encode(sha256(convert_to('gmail-identity:v2:' || p_account || ':' || p_message_id, 'UTF8')), 'hex')
$$;

-- True when the message is handled or held by a live claim, under either key.
CREATE OR REPLACE FUNCTION research_mail.gmail_seen(p_account text, p_message_id text)
RETURNS boolean LANGUAGE sql STABLE AS $$
  SELECT EXISTS (
    SELECT 1 FROM research_mail.gmail_ingest g
     WHERE (g.identity_sha256 = research_mail.gmail_identity(p_account, p_message_id)
            OR g.message_sha256 = encode(sha256(convert_to('gmail:' || p_message_id, 'UTF8')), 'hex'))
       AND NOT (g.state = 'released' OR (g.state = 'claimed' AND g.updated_at < now() - interval '1 hour')))
$$;

-- DEC-18: each label walks its result pages with Gmail's pageToken inside the
-- same two-day query. A fetched page is stored as pending IDs before anything
-- else happens; the next page token is used only after every pending ID has
-- been decided, so the rest of a half-read page is never skipped. A lease and
-- a scan generation keep two runs off the same label.
CREATE TABLE IF NOT EXISTS research_mail.gmail_label_cursor (
    kind text PRIMARY KEY CHECK (kind IN ('news', 'devops', 'business_idea', 'infrastructure')),
    query_fingerprint text NOT NULL CHECK (query_fingerprint ~ '^[0-9a-f]{64}$'),
    policy_version text NOT NULL,
    scan_started_at timestamptz NOT NULL DEFAULT now(),
    next_page_token text,
    pending_ids text[] NOT NULL DEFAULT '{}',
    scan_generation bigint NOT NULL DEFAULT 0 CHECK (scan_generation >= 0),
    lease_until timestamptz,
    last_outcome text,
    updated_at timestamptz NOT NULL DEFAULT now()
);

-- Lease one label for a run. Returns nothing while another run holds it.
-- action 'pending': decide pending_ids first; 'list': fetch the page at
-- page_token (NULL = first page). A changed query or policy starts a new scan.
CREATE OR REPLACE FUNCTION research_mail.gmail_cursor_lease(
  p_kind text, p_fingerprint text, p_policy text, p_lease_seconds integer)
RETURNS TABLE (scan_generation bigint, action text, page_token text, pending_ids text[])
LANGUAGE plpgsql AS $$
DECLARE c research_mail.gmail_label_cursor;
BEGIN
  INSERT INTO research_mail.gmail_label_cursor (kind, query_fingerprint, policy_version)
  VALUES (p_kind, p_fingerprint, p_policy) ON CONFLICT (kind) DO NOTHING;
  SELECT * INTO c FROM research_mail.gmail_label_cursor x WHERE x.kind = p_kind FOR UPDATE;
  IF c.lease_until IS NOT NULL AND c.lease_until > now() THEN RETURN; END IF;
  IF c.query_fingerprint <> p_fingerprint OR c.policy_version <> p_policy THEN
    c.next_page_token := NULL; c.pending_ids := '{}'; c.scan_started_at := now();
    c.last_outcome := 'RESET_QUERY_CHANGED';
  END IF;
  UPDATE research_mail.gmail_label_cursor x
     SET query_fingerprint = p_fingerprint, policy_version = p_policy,
         scan_started_at = c.scan_started_at, next_page_token = c.next_page_token,
         pending_ids = c.pending_ids, last_outcome = c.last_outcome,
         scan_generation = x.scan_generation + 1,
         lease_until = now() + make_interval(secs => p_lease_seconds), updated_at = now()
   WHERE x.kind = p_kind
  RETURNING x.scan_generation,
            CASE WHEN cardinality(x.pending_ids) > 0 THEN 'pending' ELSE 'list' END,
            x.next_page_token, x.pending_ids
    INTO scan_generation, action, page_token, pending_ids;
  RETURN NEXT;
END
$$;

-- Store a fetched page for the leasing run: its unhandled IDs become pending
-- and its nextPageToken waits behind them. Refused when another generation
-- holds the label or a page is still pending.
CREATE OR REPLACE FUNCTION research_mail.gmail_cursor_save_page(
  p_kind text, p_generation bigint, p_ids text[], p_next_token text)
RETURNS TABLE (pending integer) LANGUAGE sql AS $$
  UPDATE research_mail.gmail_label_cursor x
     SET pending_ids = COALESCE(p_ids, '{}'), next_page_token = NULLIF(p_next_token, ''),
         updated_at = now()
   WHERE x.kind = p_kind AND x.scan_generation = p_generation
     AND x.lease_until > now() AND cardinality(x.pending_ids) = 0
  RETURNING cardinality(x.pending_ids)
$$;

-- One pending ID decided (processed, excluded or expired out of the window).
CREATE OR REPLACE FUNCTION research_mail.gmail_cursor_done(
  p_kind text, p_generation bigint, p_message_id text)
RETURNS TABLE (pending integer) LANGUAGE sql AS $$
  UPDATE research_mail.gmail_label_cursor x
     SET pending_ids = array_remove(x.pending_ids, p_message_id), updated_at = now()
   WHERE x.kind = p_kind AND x.scan_generation = p_generation
  RETURNING cardinality(x.pending_ids)
$$;

-- End the run for a label: COMPLETE when nothing is pending and no page is
-- left (the next run starts again from the first page; the ledger skips what
-- is handled), else DEFERRED_WITH_CURSOR. RESET_TOKEN_EXPIRED drops a token
-- Gmail refused; the pending IDs it covered come back from a fresh listing.
CREATE OR REPLACE FUNCTION research_mail.gmail_cursor_finish(
  p_kind text, p_generation bigint, p_token_refused boolean)
RETURNS TABLE (outcome text) LANGUAGE sql AS $$
  UPDATE research_mail.gmail_label_cursor x
     SET next_page_token = CASE WHEN p_token_refused THEN NULL ELSE x.next_page_token END,
         pending_ids = CASE WHEN p_token_refused THEN '{}'::text[] ELSE x.pending_ids END,
         scan_started_at = CASE WHEN p_token_refused
             OR (cardinality(x.pending_ids) = 0 AND x.next_page_token IS NULL) THEN now()
             ELSE x.scan_started_at END,
         last_outcome = CASE
           WHEN p_token_refused THEN 'RESET_TOKEN_EXPIRED'
           WHEN cardinality(x.pending_ids) = 0 AND x.next_page_token IS NULL THEN 'COMPLETE'
           ELSE 'DEFERRED_WITH_CURSOR' END,
         lease_until = NULL, updated_at = now()
   WHERE x.kind = p_kind AND x.scan_generation = p_generation
  RETURNING x.last_outcome
$$;
