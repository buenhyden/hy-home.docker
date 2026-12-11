-- General email (E-EMAIL, SPEC-0276 TSK-0046): requests that are not research
-- reports. Owner decision DEC-17 (2026-12-11): a registered producer, purpose,
-- recipient, sender profile and template combination is sent automatically;
-- anything else needs an approval bound to the exact payload hash. The rules
-- live in these functions, so no caller (an n8n workflow included) can skip
-- them. Load after research-mail/ledger.sql: the account budget also counts
-- research Email deliveries from the same sender address.
-- Addresses live only in general_mail.recipient and sender_profile, never in
-- the request ledger, logs or metrics.

CREATE SCHEMA IF NOT EXISTS general_mail;

CREATE TABLE IF NOT EXISTS general_mail.recipient (
  recipient_ref text PRIMARY KEY CHECK (recipient_ref ~ '^[a-z0-9][a-z0-9._-]{0,63}$'),
  address text NOT NULL CHECK (address ~ '^[^@[:space:]]+@[^@[:space:]]+$'),
  enabled boolean NOT NULL DEFAULT true
);

CREATE TABLE IF NOT EXISTS general_mail.sender_profile (
  sender_profile text PRIMARY KEY CHECK (sender_profile ~ '^[a-z0-9][a-z0-9._-]{0,63}$'),
  from_address text NOT NULL CHECK (from_address ~ '^[^@[:space:]]+@[^@[:space:]]+$'),
  enabled boolean NOT NULL DEFAULT true
);

-- One row per sending account (its From address). max_messages NULL means no
-- budget has been set, and then nothing is sent (E-EMAIL-T04).
CREATE TABLE IF NOT EXISTS general_mail.account_budget (
  from_address text PRIMARY KEY,
  window_seconds integer NOT NULL DEFAULT 86400 CHECK (window_seconds > 0),
  max_messages integer CHECK (max_messages >= 0)
);

CREATE TABLE IF NOT EXISTS general_mail.registration (
  producer_id text NOT NULL,
  purpose text NOT NULL CHECK (purpose ~ '^[a-z0-9][a-z0-9_-]{0,63}$'),
  recipient_ref text NOT NULL REFERENCES general_mail.recipient,
  sender_profile text NOT NULL REFERENCES general_mail.sender_profile,
  template_id text NOT NULL,
  template_version integer NOT NULL CHECK (template_version >= 1),
  enabled boolean NOT NULL DEFAULT true,
  PRIMARY KEY (producer_id, purpose, recipient_ref, sender_profile, template_id, template_version)
);

-- Which database role may submit as which producer. submit trusts this map,
-- not the producer name a caller passes.
CREATE TABLE IF NOT EXISTS general_mail.producer_role (
  role_name text NOT NULL,
  producer_id text NOT NULL,
  PRIMARY KEY (role_name, producer_id)
);

-- An approval covers exactly one canonical payload until it expires.
CREATE TABLE IF NOT EXISTS general_mail.approval (
  approval_ref uuid PRIMARY KEY,
  payload_hash text NOT NULL CHECK (payload_hash ~ '^[0-9a-f]{64}$'),
  approved_by text NOT NULL,
  expires_at timestamptz NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS general_mail.request (
  request_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  producer_id text NOT NULL,
  idempotency_key text NOT NULL CHECK (idempotency_key ~ '^[A-Za-z0-9._:-]{8,128}$'),
  payload_hash text NOT NULL CHECK (payload_hash ~ '^[0-9a-f]{64}$'),
  purpose text NOT NULL,
  recipient_ref text NOT NULL REFERENCES general_mail.recipient,
  sender_profile text NOT NULL REFERENCES general_mail.sender_profile,
  template_id text,
  template_version integer,
  subject text NOT NULL,
  body_text text NOT NULL,
  not_before timestamptz,
  expires_at timestamptz NOT NULL,
  authorized_by text NOT NULL CHECK (authorized_by IN ('registered', 'approved')),
  approval_ref uuid REFERENCES general_mail.approval,
  state text NOT NULL DEFAULT 'queued'
    CHECK (state IN ('queued', 'sending', 'sent', 'deferred', 'failed', 'unknown', 'expired')),
  attempts integer NOT NULL DEFAULT 0 CHECK (attempts >= 0),
  generation bigint NOT NULL DEFAULT 1 CHECK (generation >= 1),
  next_attempt_at timestamptz,
  sending_at timestamptz,
  provider_receipt_ref text CHECK (provider_receipt_ref ~ '^smtp:[0-9a-f]{64}$'),
  delivery_confirmed_at timestamptz,
  reason text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (producer_id, idempotency_key)
);
CREATE INDEX IF NOT EXISTS request_due ON general_mail.request (created_at)
  WHERE state IN ('queued', 'deferred');

-- The canonical payload hash: every field that decides what is sent, to whom
-- and from where. jsonb orders its keys, so the text form is stable.
CREATE OR REPLACE FUNCTION general_mail.payload_hash(
  p_producer text, p_purpose text, p_recipient text, p_sender text,
  p_template_id text, p_template_version integer, p_subject text, p_body text,
  p_not_before timestamptz, p_expires_at timestamptz
) RETURNS text LANGUAGE sql IMMUTABLE AS $$
  SELECT encode(sha256(convert_to(jsonb_build_object(
    'producer', p_producer, 'purpose', p_purpose, 'recipient', p_recipient,
    'sender', p_sender, 'template_id', p_template_id,
    'template_version', p_template_version, 'subject', p_subject, 'body', p_body,
    'not_before', p_not_before, 'expires_at', p_expires_at,
    'options', '{}'::jsonb)::text, 'UTF8')), 'hex')
$$;

-- Submit one request. outcome: accepted | duplicate (same key and payload:
-- the original request) | idempotency_conflict (same key, other payload) |
-- needs_approval (payload_hash returned for the approver) | invalid_subject |
-- invalid_body | expired | recipient_not_allowed | sender_not_allowed |
-- producer_not_allowed (the session role is not mapped to that producer).
CREATE OR REPLACE FUNCTION general_mail.submit(
  p_producer text, p_key text, p_purpose text, p_recipient text, p_sender text,
  p_template_id text, p_template_version integer, p_subject text, p_body text,
  p_not_before timestamptz, p_expires_at timestamptz, p_approval uuid
) RETURNS TABLE (request_id uuid, state text, outcome text, payload_hash text)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, general_mail AS $$
DECLARE
  h text := general_mail.payload_hash(p_producer, p_purpose, p_recipient, p_sender,
    p_template_id, p_template_version, p_subject, p_body, p_not_before, p_expires_at);
  existing general_mail.request;
  auth text;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM general_mail.producer_role m
                  WHERE m.role_name = session_user AND m.producer_id = p_producer) THEN
    RETURN QUERY SELECT NULL::uuid, NULL::text, 'producer_not_allowed'::text, h; RETURN;
  END IF;
  SELECT * INTO existing FROM general_mail.request r
   WHERE r.producer_id = p_producer AND r.idempotency_key = p_key;
  IF FOUND THEN
    RETURN QUERY SELECT existing.request_id, existing.state,
      CASE WHEN existing.payload_hash = h THEN 'duplicate' ELSE 'idempotency_conflict' END, h;
    RETURN;
  END IF;
  IF p_subject IS NULL OR p_subject ~ '[\r\n]' OR length(p_subject) NOT BETWEEN 1 AND 200 THEN
    RETURN QUERY SELECT NULL::uuid, NULL::text, 'invalid_subject'::text, h; RETURN;
  END IF;
  IF p_body IS NULL OR octet_length(p_body) NOT BETWEEN 1 AND 100000 THEN
    RETURN QUERY SELECT NULL::uuid, NULL::text, 'invalid_body'::text, h; RETURN;
  END IF;
  IF p_expires_at IS NULL OR p_expires_at <= now() THEN
    RETURN QUERY SELECT NULL::uuid, NULL::text, 'expired'::text, h; RETURN;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM general_mail.recipient x WHERE x.recipient_ref = p_recipient AND x.enabled) THEN
    RETURN QUERY SELECT NULL::uuid, NULL::text, 'recipient_not_allowed'::text, h; RETURN;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM general_mail.sender_profile s WHERE s.sender_profile = p_sender AND s.enabled) THEN
    RETURN QUERY SELECT NULL::uuid, NULL::text, 'sender_not_allowed'::text, h; RETURN;
  END IF;
  IF EXISTS (SELECT 1 FROM general_mail.registration g
              WHERE g.enabled AND g.producer_id = p_producer AND g.purpose = p_purpose
                AND g.recipient_ref = p_recipient AND g.sender_profile = p_sender
                AND g.template_id = p_template_id AND g.template_version = p_template_version) THEN
    auth := 'registered';
  ELSIF p_approval IS NOT NULL AND EXISTS (
          SELECT 1 FROM general_mail.approval a
           WHERE a.approval_ref = p_approval AND a.payload_hash = h AND a.expires_at > now()) THEN
    auth := 'approved';
  ELSE
    RETURN QUERY SELECT NULL::uuid, NULL::text, 'needs_approval'::text, h; RETURN;
  END IF;
  RETURN QUERY
  INSERT INTO general_mail.request AS r (producer_id, idempotency_key, payload_hash, purpose,
      recipient_ref, sender_profile, template_id, template_version, subject, body_text,
      not_before, expires_at, authorized_by, approval_ref)
  VALUES (p_producer, p_key, h, p_purpose, p_recipient, p_sender, p_template_id,
      p_template_version, p_subject, p_body, p_not_before, p_expires_at, auth,
      CASE WHEN auth = 'approved' THEN p_approval END)
  ON CONFLICT (producer_id, idempotency_key) DO NOTHING
  RETURNING r.request_id, r.state, 'accepted'::text, h;
  IF NOT FOUND THEN  -- a concurrent submit with the same key won the insert
    SELECT * INTO existing FROM general_mail.request r
     WHERE r.producer_id = p_producer AND r.idempotency_key = p_key;
    RETURN QUERY SELECT existing.request_id, existing.state,
      CASE WHEN existing.payload_hash = h THEN 'duplicate' ELSE 'idempotency_conflict' END, h;
  END IF;
END
$$;

-- Messages counted against an account in its rolling window: general requests
-- and research Email deliveries from the same From address that were sent,
-- are being sent or have an unknown result (an UNKNOWN is never released).
CREATE OR REPLACE FUNCTION general_mail.account_used(p_from text, p_window integer)
RETURNS bigint LANGUAGE sql STABLE AS $$
  SELECT (SELECT count(*) FROM general_mail.request r
            JOIN general_mail.sender_profile s USING (sender_profile)
           WHERE s.from_address = p_from AND r.state IN ('sending', 'sent', 'unknown')
             AND r.sending_at > now() - make_interval(secs => p_window))
       + (SELECT count(*) FROM research_mail.delivery_ledger l
            JOIN research_mail.email_channel c ON c.channel = l.channel
           WHERE l.channel = 'email' AND c.from_address = p_from
             AND l.state IN ('sending', 'sent', 'unknown')
             AND COALESCE(l.sent_at, l.updated_at) > now() - make_interval(secs => p_window))
$$;

-- Claim the oldest due request for one run of generation p_generation and
-- mark it sending, inside the account budget. Accounts are serialized by an
-- advisory lock, so two runs cannot both take the last slot. Returns the
-- addresses only to the sending run. Expired requests are closed here.
CREATE OR REPLACE FUNCTION general_mail.claim(p_generation bigint)
RETURNS TABLE (request_id uuid, to_address text, from_address text, subject text, body_text text, attempts integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, general_mail AS $$
DECLARE
  cand record;
  budget general_mail.account_budget;
BEGIN
  UPDATE general_mail.request r SET state = 'expired', reason = 'expired', updated_at = now()
   WHERE r.state IN ('queued', 'deferred') AND r.expires_at <= now();
  FOR cand IN
    SELECT r.request_id, s.from_address
      FROM general_mail.request r JOIN general_mail.sender_profile s USING (sender_profile)
     WHERE r.state IN ('queued', 'deferred') AND s.enabled
       AND (r.not_before IS NULL OR r.not_before <= now())
       AND (r.next_attempt_at IS NULL OR r.next_attempt_at <= now())
     ORDER BY r.created_at
  LOOP
    PERFORM pg_advisory_xact_lock(hashtext('general_mail:' || cand.from_address));
    SELECT * INTO budget FROM general_mail.account_budget b WHERE b.from_address = cand.from_address;
    CONTINUE WHEN NOT FOUND OR budget.max_messages IS NULL
      OR general_mail.account_used(cand.from_address, budget.window_seconds) >= budget.max_messages;
    RETURN QUERY
    UPDATE general_mail.request r
       SET state = 'sending', attempts = r.attempts + 1, generation = p_generation,
           sending_at = now(), updated_at = now()
      FROM general_mail.recipient x, general_mail.sender_profile s
     WHERE r.request_id = cand.request_id AND r.state IN ('queued', 'deferred')
       AND x.recipient_ref = r.recipient_ref AND x.enabled
       AND s.sender_profile = r.sender_profile
    RETURNING r.request_id, x.address, s.from_address, r.subject, r.body_text, r.attempts;
    IF FOUND THEN RETURN; END IF;
  END LOOP;
END
$$;

-- Record the result of the run that marked the request sending. A late answer
-- from another generation changes nothing. sent needs a receipt; deferred
-- waits until next_attempt_at; unknown stays unknown (no automatic resend).
CREATE OR REPLACE FUNCTION general_mail.record(
  p_request uuid, p_generation bigint, p_state text, p_reason text,
  p_receipt text, p_retry_after_seconds integer
) RETURNS TABLE (request_id uuid, state text)
LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog, general_mail AS $$
  UPDATE general_mail.request r
     SET state = p_state, reason = NULLIF(p_reason, ''),
         provider_receipt_ref = CASE WHEN p_state = 'sent' THEN p_receipt END,
         next_attempt_at = CASE WHEN p_state = 'deferred'
           THEN now() + make_interval(secs => GREATEST(COALESCE(p_retry_after_seconds, 600), 1)) END,
         updated_at = now()
   WHERE r.request_id = p_request AND r.state = 'sending' AND r.generation = p_generation
     AND p_state IN ('sent', 'deferred', 'failed', 'unknown')
     AND (p_state <> 'sent' OR p_receipt ~ '^smtp:[0-9a-f]{64}$')
  RETURNING r.request_id, r.state
$$;

-- Privilege separation: nobody uses the tables directly. The functions run as
-- their owner (SECURITY DEFINER, fixed search_path). At apply time the owner
-- grants EXECUTE on submit to producer roles (each mapped in producer_role)
-- and on claim and record to the sending role only; approval, registration,
-- recipient, sender and budget rows are written by the owner or an approver
-- role, never by n8n.
REVOKE ALL ON ALL TABLES IN SCHEMA general_mail FROM PUBLIC;
REVOKE ALL ON SCHEMA general_mail FROM PUBLIC;
REVOKE ALL ON FUNCTION general_mail.submit(text, text, text, text, text, text, integer, text, text, timestamptz, timestamptz, uuid),
  general_mail.claim(bigint),
  general_mail.record(uuid, bigint, text, text, text, integer) FROM PUBLIC;
