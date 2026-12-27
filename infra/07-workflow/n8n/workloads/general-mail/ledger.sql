-- General email (E-EMAIL): requests that are not research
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

-- One row per sending account (its From address). An account without a row
-- has the owner default of 50 messages per rolling 86,400 s (v20 DEC); a row
-- with max_messages NULL stops all sending from it (E-EMAIL-T04).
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

-- A registered (automatic) request must be exactly the rendering of its
-- registered template version: {{name}} placeholders filled from the caller's
-- variables, only names in allowed_vars. Written by the owner only.
CREATE TABLE IF NOT EXISTS general_mail.template (
  template_id text NOT NULL,
  template_version integer NOT NULL CHECK (template_version >= 1),
  subject_template text NOT NULL,
  body_template text NOT NULL,
  allowed_vars text[] NOT NULL DEFAULT '{}',
  PRIMARY KEY (template_id, template_version)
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
-- False only between prepare() and begin_send(): no mail server was contacted, so
-- the request may go out again. True is the safe default: a row that another
-- caller took with claim() is never sent twice.
ALTER TABLE general_mail.request
  ADD COLUMN IF NOT EXISTS send_started boolean NOT NULL DEFAULT true;
-- What the owner was told about this request: late, failed, unknown or expired.
ALTER TABLE general_mail.request ADD COLUMN IF NOT EXISTS told text;
CREATE INDEX IF NOT EXISTS request_due ON general_mail.request (created_at)
  WHERE state IN ('queued', 'deferred');

-- The canonical payload hash: every field that decides what is sent, to whom
-- and from where. jsonb orders its keys, so the text form is stable. The
-- times are written in UTC: a timestamptz in jsonb follows the session
-- TimeZone, which changed the hash of one payload between sessions.
CREATE OR REPLACE FUNCTION general_mail.payload_hash(
  p_producer text, p_purpose text, p_recipient text, p_sender text,
  p_template_id text, p_template_version integer, p_subject text, p_body text,
  p_not_before timestamptz, p_expires_at timestamptz
) RETURNS text LANGUAGE sql IMMUTABLE AS $$
  SELECT encode(sha256(convert_to(jsonb_build_object(
    'producer', p_producer, 'purpose', p_purpose, 'recipient', p_recipient,
    'sender', p_sender, 'template_id', p_template_id,
    'template_version', p_template_version, 'subject', p_subject, 'body', p_body,
    'not_before', to_char(p_not_before AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),
    'expires_at', to_char(p_expires_at AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),
    'options', '{}'::jsonb)::text, 'UTF8')), 'hex')
$$;

-- The one renderer: fill {{name}} from p_vars. NULL (no match possible) when
-- a variable is not allowed, a value is NULL or itself holds '{{', or a
-- placeholder is left unfilled.
CREATE OR REPLACE FUNCTION general_mail.render(p_tpl text, p_vars jsonb, p_allowed text[])
RETURNS text LANGUAGE plpgsql IMMUTABLE AS $$
DECLARE
  out text := p_tpl;
  kv record;
BEGIN
  IF jsonb_typeof(p_vars) IS DISTINCT FROM 'object' THEN RETURN NULL; END IF;
  FOR kv IN SELECT key, value FROM jsonb_each_text(p_vars) LOOP
    IF NOT kv.key = ANY (p_allowed) OR kv.value IS NULL OR strpos(kv.value, '{{') > 0 THEN
      RETURN NULL;
    END IF;
    out := replace(out, '{{' || kv.key || '}}', kv.value);
  END LOOP;
  RETURN CASE WHEN out ~ '\{\{[^}]*\}\}' THEN NULL ELSE out END;
END
$$;

-- Submit one request. outcome: accepted | duplicate (same key and payload:
-- the original request) | idempotency_conflict (same key, other payload) |
-- needs_approval (payload_hash returned for the approver) | template_mismatch
-- (a registered combination whose subject or body is not the rendering of its
-- template with p_vars; an approval of that payload hash still covers it) |
-- invalid_subject |
-- invalid_body | expired | recipient_not_allowed | sender_not_allowed |
-- producer_not_allowed (the session role is not mapped to that producer).
-- A NULL subject or body is taken from the template rendering, so a producer
-- needs no renderer of its own; the hash covers the final text either way.
DROP FUNCTION IF EXISTS general_mail.submit(text, text, text, text, text, text, integer,
  text, text, timestamptz, timestamptz, uuid);
CREATE OR REPLACE FUNCTION general_mail.submit(
  p_producer text, p_key text, p_purpose text, p_recipient text, p_sender text,
  p_template_id text, p_template_version integer, p_subject text, p_body text,
  p_not_before timestamptz, p_expires_at timestamptz, p_approval uuid,
  p_vars jsonb DEFAULT NULL
) RETURNS TABLE (request_id uuid, state text, outcome text, payload_hash text)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, general_mail AS $$
DECLARE
  tpl general_mail.template;
  r_subject text;
  r_body text;
  v_subject text;
  v_body text;
  h text;
  existing general_mail.request;
  auth text;
BEGIN
  SELECT * INTO tpl FROM general_mail.template t
   WHERE t.template_id = p_template_id AND t.template_version = p_template_version;
  IF FOUND THEN
    r_subject := general_mail.render(tpl.subject_template, COALESCE(p_vars, '{}'), tpl.allowed_vars);
    r_body := general_mail.render(tpl.body_template, COALESCE(p_vars, '{}'), tpl.allowed_vars);
  END IF;
  v_subject := COALESCE(p_subject, r_subject);
  v_body := COALESCE(p_body, r_body);
  h := general_mail.payload_hash(p_producer, p_purpose, p_recipient, p_sender,
    p_template_id, p_template_version, v_subject, v_body, p_not_before, p_expires_at);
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
  IF v_subject IS NULL OR v_subject ~ '[\r\n]' OR length(v_subject) NOT BETWEEN 1 AND 200 THEN
    RETURN QUERY SELECT NULL::uuid, NULL::text, 'invalid_subject'::text, h; RETURN;
  END IF;
  IF v_body IS NULL OR octet_length(v_body) NOT BETWEEN 1 AND 100000 THEN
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
                AND g.template_id = p_template_id AND g.template_version = p_template_version)
     AND r_subject IS NOT NULL AND r_body IS NOT NULL
     AND v_subject = r_subject AND v_body = r_body THEN
    auth := 'registered';
  ELSIF p_approval IS NOT NULL AND EXISTS (
          SELECT 1 FROM general_mail.approval a
           WHERE a.approval_ref = p_approval AND a.payload_hash = h AND a.expires_at > now()) THEN
    auth := 'approved';
  ELSIF EXISTS (SELECT 1 FROM general_mail.registration g
                 WHERE g.enabled AND g.producer_id = p_producer AND g.purpose = p_purpose
                   AND g.recipient_ref = p_recipient AND g.sender_profile = p_sender
                   AND g.template_id = p_template_id AND g.template_version = p_template_version) THEN
    RETURN QUERY SELECT NULL::uuid, NULL::text, 'template_mismatch'::text, h; RETURN;
  ELSE
    RETURN QUERY SELECT NULL::uuid, NULL::text, 'needs_approval'::text, h; RETURN;
  END IF;
  RETURN QUERY
  INSERT INTO general_mail.request AS r (producer_id, idempotency_key, payload_hash, purpose,
      recipient_ref, sender_profile, template_id, template_version, subject, body_text,
      not_before, expires_at, authorized_by, approval_ref)
  VALUES (p_producer, p_key, h, p_purpose, p_recipient, p_sender, p_template_id,
      p_template_version, v_subject, v_body, p_not_before, p_expires_at, auth,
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

-- Admit one more message from an account, for general mail and research Email
-- alike: both send from the same Gmail account and share one lock and one
-- budget. The advisory lock serializes every admission for the account until
-- the caller's transaction ends; the budget and account_used are then read in
-- separate statements, so the count is taken after the lock and sees a
-- competitor's committed slot (one SQL statement would keep its older view).
-- No budget row: the owner default, 50 per 86,400 s. max_messages NULL: false.
CREATE OR REPLACE FUNCTION general_mail.admit_research(p_from text)
RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, general_mail AS $$
DECLARE
  budget general_mail.account_budget;
BEGIN
  PERFORM pg_advisory_xact_lock(hashtext('general_mail:' || p_from));
  SELECT * INTO budget FROM general_mail.account_budget b WHERE b.from_address = p_from;
  IF NOT FOUND THEN
    budget.window_seconds := 86400;
    budget.max_messages := 50;
  END IF;
  RETURN budget.max_messages IS NOT NULL
     AND general_mail.account_used(p_from, budget.window_seconds) < budget.max_messages;
END
$$;

-- Claim the oldest due request for one run of generation p_generation and
-- mark it sending, inside the account budget. Accounts are serialized by the
-- advisory lock admit_research takes, so two runs, general or research, cannot
-- both take the last slot. Returns the
-- addresses only to the sending run. Expired requests are closed here. The
-- sender flow's run is cut off at 390 s, so a request still `sending` later has
-- lost its run. If the send had not begun (400 s), nothing went out: it is due
-- again at once, the attempt does not count, and only expires_at ends it. If it
-- had begun (600 s), it becomes unknown (execution_timeout): it keeps its budget
-- slot and is never resent automatically. The request tried longest ago goes
-- first and a new one before all, so one that never gets through blocks no other.
CREATE OR REPLACE FUNCTION general_mail.claim(p_generation bigint)
RETURNS TABLE (request_id uuid, to_address text, from_address text, subject text, body_text text, attempts integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, general_mail AS $$
DECLARE
  cand record;
BEGIN
  UPDATE general_mail.request r
     SET state = 'deferred', reason = 'not_started', attempts = r.attempts - 1,
         next_attempt_at = now(), updated_at = now()
   WHERE r.state = 'sending' AND NOT r.send_started
     AND r.sending_at < now() - interval '400 seconds';
  UPDATE general_mail.request r SET state = 'expired', reason = 'expired', updated_at = now()
   WHERE r.state IN ('queued', 'deferred') AND r.expires_at <= now();
  UPDATE general_mail.request r SET state = 'unknown', reason = 'execution_timeout', updated_at = now()
   WHERE r.state = 'sending' AND r.send_started AND r.sending_at < now() - interval '600 seconds';
  FOR cand IN
    SELECT r.request_id, s.from_address
      FROM general_mail.request r JOIN general_mail.sender_profile s USING (sender_profile)
     WHERE r.state IN ('queued', 'deferred') AND s.enabled
       AND (r.not_before IS NULL OR r.not_before <= now())
       AND (r.next_attempt_at IS NULL OR r.next_attempt_at <= now())
     ORDER BY r.sending_at NULLS FIRST, r.created_at
  LOOP
    CONTINUE WHEN NOT general_mail.admit_research(cand.from_address);
    RETURN QUERY
    UPDATE general_mail.request r
       SET state = 'sending', attempts = r.attempts + 1, generation = p_generation,
           send_started = true, sending_at = now(), updated_at = now()
      FROM general_mail.recipient x, general_mail.sender_profile s
     WHERE r.request_id = cand.request_id AND r.state IN ('queued', 'deferred')
       AND x.recipient_ref = r.recipient_ref AND x.enabled
       AND s.sender_profile = r.sender_profile
    RETURNING r.request_id, x.address, s.from_address, r.subject, r.body_text, r.attempts;
    IF FOUND THEN RETURN; END IF;
  END LOOP;
END
$$;

-- Claim for a run that calls begin_send() right before the mail server.
CREATE OR REPLACE FUNCTION general_mail.prepare(p_generation bigint)
RETURNS TABLE (request_id uuid, to_address text, from_address text, subject text, body_text text, attempts integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, general_mail AS $$
#variable_conflict use_column
BEGIN
  FOR request_id, to_address, from_address, subject, body_text, attempts IN
    SELECT * FROM general_mail.claim(p_generation)
  LOOP
    UPDATE general_mail.request r SET send_started = false
     WHERE r.request_id = prepare.request_id;
    RETURN NEXT;
  END LOOP;
END
$$;

-- The last step before the mail server. An error stops the run: the request was
-- given back meanwhile, belongs to another run, or has begun already.
CREATE OR REPLACE FUNCTION general_mail.begin_send(p_request uuid, p_generation bigint)
RETURNS uuid
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, general_mail AS $$
BEGIN
  UPDATE general_mail.request r SET send_started = true, sending_at = now(), updated_at = now()
   WHERE r.request_id = p_request AND r.generation = p_generation
     AND r.state = 'sending' AND NOT r.send_started;
  IF NOT FOUND THEN RAISE EXCEPTION 'general_mail: this run may not send the request'; END IF;
  RETURN p_request;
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

-- The Telegram alert about mails that did not go out. It is written here and not in a
-- Code node, because an outage of the task runner is what stops the mails. One message
-- for at most ten mails; no row when there is nothing new, or while the chat of the
-- operations bot or the channel is off. A mail is told again only when its state gets
-- worse. The text has the subject, never the body or an address.
CREATE OR REPLACE FUNCTION general_mail.mail_alert()
RETURNS TABLE (chat_id text, alert text, told jsonb)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, general_mail AS $$
  WITH bad AS (
    SELECT r.request_id, r.subject, r.created_at, k.kind
      FROM general_mail.request r,
           LATERAL (SELECT CASE WHEN r.state IN ('failed', 'unknown', 'expired') THEN r.state
                                WHEN r.state IN ('queued', 'deferred', 'sending')
                                 AND GREATEST(r.created_at, r.not_before) < now() - interval '60 minutes' THEN 'late' END) k(kind)
     WHERE k.kind IS NOT NULL AND r.told IS DISTINCT FROM k.kind
       AND (k.kind = 'late' OR r.updated_at > now() - interval '2 days')
     ORDER BY r.created_at LIMIT 10)
  SELECT d.chat_id,
         '🔴 <b>메일 발송 문제 ' || count(*) || '건</b>' || E'\n\n'
         || string_agg('<b>' || replace(replace(replace(left(b.subject, 150), '&', '&amp;'), '<', '&lt;'), '>', '&gt;')
              || E'</b>\n' || to_char(b.created_at AT TIME ZONE 'Asia/Seoul', 'MM-DD HH24:MI') || ' 접수 · '
              || CASE b.kind WHEN 'late' THEN '1시간 넘게 대기 중. 계속 다시 시도합니다'
                             WHEN 'failed' THEN '메일 서버가 거부했습니다. 다시 보내지 않습니다'
                             WHEN 'expired' THEN '기한이 지나 보내지 않습니다'
                             ELSE '결과를 모릅니다. 이미 도착했을 수 있어 다시 보내지 않습니다' END,
              E'\n\n' ORDER BY b.created_at)
         || E'\n\n<b>영향</b> 위 제목의 전체 내용을 메일로 받지 못했을 수 있습니다.'
         || E'\n<b>할 일</b> 메일함을 먼저 보고, 없으면 general_mail.request에서 이 제목의 state와 reason을 확인하세요.',
         jsonb_object_agg(b.request_id, b.kind)
    FROM bad b, research_mail.telegram_destination d, research_mail.telegram_channel c
   WHERE d.job_id = 'drive-missing' AND d.enabled AND c.channel = 'telegram' AND c.enabled
   GROUP BY d.chat_id
$$;

-- After Telegram or Slack took the message. Without this call the next run tells it again.
CREATE OR REPLACE FUNCTION general_mail.mail_alert_told(p_told jsonb)
RETURNS integer LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog, general_mail AS $$
  WITH done AS (
    UPDATE general_mail.request r SET told = t.value
      FROM jsonb_each_text(p_told) t WHERE r.request_id = t.key::uuid RETURNING 1)
  SELECT count(*)::integer FROM done
$$;

-- Privilege separation: nobody uses the tables directly. The functions run as
-- their owner (SECURITY DEFINER, fixed search_path). At apply time the owner
-- grants schema USAGE and:
--   - each producer role (mapped in producer_role): EXECUTE on submit only;
--   - the general-mail sending role (the Postgres credential of
--     general-mail-send): EXECUTE on prepare, begin_send, record,
--     mail_alert and mail_alert_told only;
--   - any legacy research Email sending role (workflow retired 2026-12-26;
--     function kept for shared account-budget compatibility): EXECUTE on admit_research only.
-- Template rows are written by the owner only. Approval, registration,
-- recipient, sender and budget rows are written by the owner or an approver
-- role, never by n8n.
REVOKE ALL ON ALL TABLES IN SCHEMA general_mail FROM PUBLIC;
REVOKE ALL ON SCHEMA general_mail FROM PUBLIC;
REVOKE ALL ON FUNCTION general_mail.submit(text, text, text, text, text, text, integer, text, text, timestamptz, timestamptz, uuid, jsonb),
  general_mail.render(text, jsonb, text[]),
  general_mail.admit_research(text),
  general_mail.claim(bigint),
  general_mail.prepare(bigint),
  general_mail.begin_send(uuid, bigint),
  general_mail.mail_alert(),
  general_mail.mail_alert_told(jsonb),
  general_mail.record(uuid, bigint, text, text, text, integer) FROM PUBLIC;
