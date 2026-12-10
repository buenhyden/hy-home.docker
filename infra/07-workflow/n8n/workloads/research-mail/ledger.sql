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
