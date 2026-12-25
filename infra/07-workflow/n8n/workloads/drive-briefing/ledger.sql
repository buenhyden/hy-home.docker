-- Drive briefing ledger. Not applied by any automation: the owner runs it in
-- the research_mail database, after research-mail/ledger.sql and
-- general-mail/ledger.sql, as the role of the n8n Postgres credential.
-- The spreadsheet IDs are entered by the owner and never leave this database.
-- Email goes through general_mail.submit, so the account budget, the retry and
-- the result of a mail live there. Telegram uses the channel switch, the restore
-- generation and the per-job chat of research_mail.

CREATE SCHEMA IF NOT EXISTS drive_briefing;

-- One tracker per job. seeded: the rounds that were in the log at the first
-- successful read are history and are never sent.
CREATE TABLE IF NOT EXISTS drive_briefing.source (
    job_id text PRIMARY KEY,
    document_id text NOT NULL CHECK (document_id ~ '^[A-Za-z0-9_-]{20,100}$'),
    enabled boolean NOT NULL DEFAULT false,
    seeded boolean NOT NULL DEFAULT false
);

-- Outside the table, so that the file also changes a schema that exists.
ALTER TABLE drive_briefing.source DROP CONSTRAINT IF EXISTS source_job_id_check;
ALTER TABLE drive_briefing.source ADD CONSTRAINT source_job_id_check CHECK (job_id IN (
    'drive-world-news-briefing', 'drive-it-news-briefing', 'drive-business-ideas-briefing', 'drive-email-dev',
    'drive-jobs-briefing', 'drive-money-briefing'));

-- The trackers keep one spreadsheet over the years, so this stays empty. A row here
-- would take the place of source.document_id for the rounds of that year.
CREATE TABLE IF NOT EXISTS drive_briefing.source_year (
    job_id text NOT NULL REFERENCES drive_briefing.source,
    year integer NOT NULL CHECK (year BETWEEN 2026 AND 2100),
    document_id text NOT NULL CHECK (document_id ~ '^[A-Za-z0-9_-]{20,100}$'),
    PRIMARY KEY (job_id, year)
);

CREATE OR REPLACE FUNCTION drive_briefing.document_of(p_job text, p_day date)
RETURNS text LANGUAGE sql STABLE AS $$
  SELECT COALESCE(
    (SELECT y.document_id FROM drive_briefing.source_year y WHERE y.job_id = p_job AND y.year = extract(year FROM p_day)),
    (SELECT s.document_id FROM drive_briefing.source s WHERE s.job_id = p_job))
$$;

-- The day whose month tab is read (KST). It turns at 07:15, so the first run of a month,
-- at 07:05, reads the last tab once more and finds rounds written late on its last day.
CREATE OR REPLACE FUNCTION drive_briefing.source_day(p_at timestamptz) RETURNS date LANGUAGE sql STABLE AS $$
  SELECT ((p_at AT TIME ZONE 'Asia/Seoul') - interval '7 hours 15 minutes')::date
$$;

-- The name of the month tab. Up to December 2026 it carries the year; from 2027 on a
-- spreadsheet has the tabs 01 to 12 and uses them again each year. The rows have dates.
CREATE OR REPLACE FUNCTION drive_briefing.month_tab(p_day date) RETURNS text LANGUAGE sql IMMUTABLE AS $$
  SELECT to_char(p_day, CASE WHEN p_day < DATE '2027-01-01' THEN 'YYYY-MM' ELSE 'MM' END)
$$;

-- The enabled trackers with the spreadsheet and the month tab of that day.
CREATE OR REPLACE FUNCTION drive_briefing.sources()
RETURNS TABLE (job_id text, document_id text, month_tab text) LANGUAGE sql STABLE AS $$
  SELECT s.job_id, drive_briefing.document_of(s.job_id, t.day), drive_briefing.month_tab(t.day)
    FROM drive_briefing.source s, (SELECT drive_briefing.source_day(now()) AS day) t
   WHERE s.enabled ORDER BY s.job_id
$$;

-- One row per round. `rows` and the texts are the snapshot of the first read of
-- the month tab: the business tracker overwrites its rows in the next round.
CREATE TABLE IF NOT EXISTS drive_briefing.round (
    round_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id text NOT NULL REFERENCES drive_briefing.source,
    round_date date NOT NULL,
    slot text NOT NULL CHECK (slot ~ '^[a-z][a-z0-9]{0,15}$'),
    state text NOT NULL CHECK (state IN ('backfill', 'recorded', 'pending', 'ready', 'failed')),
    reason text CHECK (reason IS NULL OR reason ~ '^[a-z0-9_]{1,80}$'),
    log_count integer NOT NULL DEFAULT 0 CHECK (log_count >= 0),
    item_count integer CHECK (item_count > 0),
    rows jsonb,
    mail_text text,
    telegram_text text,
    mail_outcome text,
    telegram_state text NOT NULL DEFAULT 'pending' CHECK (telegram_state IN (
        'pending', 'sending', 'sent', 'deferred', 'failed', 'unknown')),
    telegram_reason text CHECK (telegram_reason IS NULL OR telegram_reason ~ '^[a-z0-9_]{1,80}$'),
    telegram_attempts integer NOT NULL DEFAULT 0 CHECK (telegram_attempts >= 0),
    telegram_generation bigint,
    telegram_receipt text CHECK (telegram_receipt IS NULL OR telegram_receipt ~ '^telegram:[0-9]{1,19}$'),
    telegram_intent_at timestamptz,
    next_attempt_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (job_id, round_date, slot)
);

-- Only for a round that is read from a month tab: does every row name the report,
-- and since when has the number of rows been the same. A log row has no such state.
ALTER TABLE drive_briefing.round ADD COLUMN IF NOT EXISTS complete boolean;
ALTER TABLE drive_briefing.round ADD COLUMN IF NOT EXISTS counted_at timestamptz NOT NULL DEFAULT now();

-- The report of a round on its way to the vault. The key, the revision and the address
-- come from the round log of the tracker. `new` and `retry` wait, `done` has a final
-- answer of the Gateway, and `failed` needs a person. A repeat replaces the earlier one.
ALTER TABLE drive_briefing.round ADD COLUMN IF NOT EXISTS run_key text
    CHECK (run_key ~ '^[A-Za-z0-9-]{1,128}$');
ALTER TABLE drive_briefing.round ADD COLUMN IF NOT EXISTS revision integer CHECK (revision >= 1);
ALTER TABLE drive_briefing.round ADD COLUMN IF NOT EXISTS doc_id text CHECK (doc_id ~ '^[A-Za-z0-9_-]{20,128}$');
ALTER TABLE drive_briefing.round ADD COLUMN IF NOT EXISTS export_state text
    CHECK (export_state IN ('new', 'retry', 'done', 'failed'));
ALTER TABLE drive_briefing.round ADD COLUMN IF NOT EXISTS export_sha256 text CHECK (export_sha256 ~ '^[0-9a-f]{64}$');
ALTER TABLE drive_briefing.round ADD COLUMN IF NOT EXISTS doc_modified text;
ALTER TABLE drive_briefing.round ADD COLUMN IF NOT EXISTS attempts integer NOT NULL DEFAULT 0;
ALTER TABLE drive_briefing.round ADD COLUMN IF NOT EXISTS last_error text CHECK (last_error ~ '^[a-z0-9_]{1,80}$');
ALTER TABLE drive_briefing.round ADD COLUMN IF NOT EXISTS export_since timestamptz;
ALTER TABLE drive_briefing.round ADD COLUMN IF NOT EXISTS checked_at timestamptz;

-- The switch of the relay. No row or false: nothing is due.
CREATE TABLE IF NOT EXISTS drive_briefing.relay (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    enabled boolean NOT NULL DEFAULT false,
    told text,
    told_at timestamptz
);

-- One row per missing round or unreadable tracker and day, so it is told once.
CREATE TABLE IF NOT EXISTS drive_briefing.missing_alert (
    job_id text NOT NULL,
    round_date date NOT NULL,
    slot text NOT NULL CHECK (slot ~ '^[a-z][a-z0-9]{0,15}$'),
    state text NOT NULL CHECK (state IN ('sending', 'sent', 'failed', 'unknown')),
    run_id text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (job_id, round_date, slot)
);

-- Store what one read of a log tab found. p_rounds: [{date, slot, count,
-- record, complete}] where record names why a round is only recorded, or is null
-- ('history': found at the first read, so it is never sent),
-- and complete is given for a month tab only. A failed read (p_read_ok false) stores nothing and does not end the seeding.
CREATE OR REPLACE FUNCTION drive_briefing.register_rounds(p_job text, p_read_ok boolean, p_rounds jsonb)
RETURNS TABLE (added integer) LANGUAGE plpgsql AS $$
DECLARE
  s drive_briefing.source;
  today date := (now() AT TIME ZONE 'Asia/Seoul')::date;
BEGIN
  added := 0;
  SELECT * INTO s FROM drive_briefing.source x WHERE x.job_id = p_job AND x.enabled FOR UPDATE;
  IF FOUND AND p_read_ok THEN
    INSERT INTO drive_briefing.round AS x (job_id, round_date, slot, state, reason, log_count, complete)
    SELECT p_job, (r->>'date')::date, r->>'slot',
      CASE WHEN NOT s.seeded OR (r->>'date')::date < today - 1 OR r->>'record' = 'history' THEN 'backfill'
           WHEN r->>'record' IS NOT NULL THEN 'recorded' ELSE 'pending' END,
      r->>'record', (r->>'count')::integer, (r->>'complete')::boolean
    FROM jsonb_array_elements(p_rounds) r
    -- An audit row with 0 items, or marked rows, can come before the real round.
    ON CONFLICT (job_id, round_date, slot) DO UPDATE
      SET state = EXCLUDED.state, reason = CASE WHEN x.state = 'pending' THEN x.reason WHEN EXCLUDED.state = 'backfill' THEN EXCLUDED.reason END,
          log_count = EXCLUDED.log_count, complete = EXCLUDED.complete,
          counted_at = CASE WHEN x.log_count = EXCLUDED.log_count THEN x.counted_at ELSE now() END,
          created_at = CASE WHEN x.state = 'pending' THEN x.created_at ELSE now() END, updated_at = now()
      -- The report of the same run can have put a round of the first read here as recorded.
      WHERE (EXCLUDED.reason = 'history' AND x.state = 'recorded')
        OR EXCLUDED.state = 'pending' AND (x.state = 'recorded'
        OR x.state = 'pending' AND EXCLUDED.complete IS NOT NULL
           AND (x.log_count, x.complete) IS DISTINCT FROM (EXCLUDED.log_count, EXCLUDED.complete));
    GET DIAGNOSTICS added = ROW_COUNT;
    UPDATE drive_briefing.source x SET seeded = true WHERE x.job_id = p_job AND NOT x.seeded;
  END IF;
  RETURN NEXT;
END
$$;

-- Rounds with work left, oldest first. An interrupted Telegram call becomes
-- unknown and is never repeated. A round whose rows never appear is closed. A
-- round that only waits for a held channel or a disabled chat is left out, so it
-- does not take the place of a round that can move. A round of a month tab may
-- still be written: it waits until its number of rows has rested for 5 minutes and
-- every row names the report, or for an hour if the report does not come. The log of the
-- jobs has no address of the report, so a round of it gives the common log one more run,
-- and so does an extra round of the business tracker, whose address can come later.
-- The result has new columns, which REPLACE alone refuses.
DROP FUNCTION IF EXISTS drive_briefing.open_rounds();
CREATE FUNCTION drive_briefing.open_rounds()
RETURNS TABLE (round_id text, job_id text, round_date text, slot text, document_id text, month_tab text, doc_id text,
  run_key text, log_count integer)
LANGUAGE plpgsql AS $$
BEGIN
  UPDATE drive_briefing.round r SET telegram_state = 'unknown', telegram_reason = 'execution_timeout', updated_at = now()
   WHERE r.telegram_state = 'sending' AND r.telegram_intent_at < now() - interval '600 seconds';
  UPDATE drive_briefing.round r SET state = 'failed', reason = COALESCE(r.reason, 'no_rows'), updated_at = now()
   WHERE r.state = 'pending' AND r.created_at < now() - interval '26 hours';
  RETURN QUERY
  SELECT r.round_id::text, r.job_id, r.round_date::text, r.slot, drive_briefing.document_of(r.job_id, r.round_date),
         drive_briefing.month_tab(r.round_date), r.doc_id, r.run_key, r.log_count
    FROM drive_briefing.round r JOIN drive_briefing.source s USING (job_id)
   WHERE s.enabled AND r.created_at > now() - interval '48 hours'
     AND ((r.state = 'pending' AND ((r.complete IS NULL AND ((r.job_id <> 'drive-jobs-briefing' AND r.slot !~ '^adhoc[0-9]{4}$')
            OR r.doc_id IS NOT NULL OR r.created_at <= now() - interval '5 minutes')) OR (r.counted_at <= now() - interval '5 minutes'
            AND (r.complete OR r.created_at <= now() - interval '1 hour'))))
          OR (r.state = 'ready' AND (
          COALESCE(r.mail_outcome, '') NOT IN ('accepted', 'expired')
          OR ((r.telegram_state = 'pending' OR (r.telegram_state = 'deferred' AND r.next_attempt_at <= now()))
              AND EXISTS (SELECT 1 FROM research_mail.telegram_channel c WHERE c.channel = 'telegram' AND c.enabled)
              AND EXISTS (SELECT 1 FROM research_mail.telegram_destination d WHERE d.job_id = r.job_id AND d.enabled)))))
   ORDER BY r.created_at, r.job_id, r.slot LIMIT 20;
END
$$;

-- Everything one round needs before the Telegram call, in one transaction: keep
-- the first snapshot, submit the mail from it and claim the Telegram send.
-- p_problem says why the month tab could not be used; it is kept for the error of
-- the run. Always returns one row. route is the job when this run may call Telegram, else
-- 'none': no rows yet, already sent, the channel is held or no chat is enabled.
CREATE OR REPLACE FUNCTION drive_briefing.prepare_round(
  p_round uuid, p_problem text, p_count integer, p_rows jsonb, p_label text, p_slot_label text, p_mail text, p_telegram text)
RETURNS TABLE (round_id text, route text, chat_id text, telegram_text text, attempts integer, generation text)
LANGUAGE plpgsql AS $$
DECLARE
  r drive_briefing.round;
  mail text;
  gen bigint;
  chat text;
BEGIN
  round_id := p_round::text; route := 'none';
  SELECT * INTO r FROM drive_briefing.round x WHERE x.round_id = p_round FOR UPDATE;
  IF NOT FOUND THEN RETURN NEXT; RETURN; END IF;
  IF r.state = 'pending' AND p_count > 0 THEN
    UPDATE drive_briefing.round x
       SET state = 'ready', reason = NULL, item_count = p_count, rows = p_rows, mail_text = p_mail,
           telegram_text = p_telegram, updated_at = now()
     WHERE x.round_id = p_round RETURNING * INTO r;
  ELSIF r.state = 'pending' THEN
    UPDATE drive_briefing.round x SET reason = NULLIF(p_problem, ''), updated_at = now() WHERE x.round_id = p_round;
  END IF;
  IF r.state <> 'ready' THEN RETURN NEXT; RETURN; END IF;

  -- An expired mail stays expired; Telegram goes on without it.
  IF COALESCE(r.mail_outcome, '') NOT IN ('accepted', 'expired') THEN
    SELECT m.outcome INTO mail FROM general_mail.submit('n8n-ops',
      'drive-briefing:' || r.job_id || ':' || r.round_date || ':' || r.slot,
      'drive-briefing', 'owner', 'main', 'drive-briefing', 1, NULL, NULL, NULL,
      ((r.round_date + 1)::text || 'T23:59:59+09:00')::timestamptz, NULL,
      jsonb_build_object('label', p_label, 'date', r.round_date::text, 'slot', p_slot_label,
        'count', r.item_count::text, 'body', r.mail_text)) m;
    -- A duplicate is this round's own earlier request.
    UPDATE drive_briefing.round x
       SET mail_outcome = CASE WHEN mail = 'duplicate' THEN 'accepted' ELSE mail END, updated_at = now()
     WHERE x.round_id = p_round;
  END IF;

  IF r.telegram_state = 'pending' OR (r.telegram_state = 'deferred' AND r.next_attempt_at <= now()) THEN
    -- FOR SHARE: a hold or a disabled chat that is being committed is waited for.
    SELECT c.generation INTO gen FROM research_mail.telegram_channel c
     WHERE c.channel = 'telegram' AND c.enabled FOR SHARE;
    SELECT d.chat_id INTO chat FROM research_mail.telegram_destination d
     WHERE d.job_id = r.job_id AND d.enabled FOR SHARE;
    IF gen IS NOT NULL AND chat IS NOT NULL THEN
      UPDATE drive_briefing.round x
         SET telegram_state = 'sending', telegram_reason = NULL, telegram_attempts = x.telegram_attempts + 1,
             telegram_generation = gen, telegram_intent_at = now(), next_attempt_at = NULL, updated_at = now()
       WHERE x.round_id = p_round RETURNING x.telegram_attempts INTO attempts;
      route := r.job_id; chat_id := chat; telegram_text := r.telegram_text; generation := gen::text;
    END IF;
  END IF;
  RETURN NEXT;
END
$$;

-- Only the run that claimed the send records it.
CREATE OR REPLACE FUNCTION drive_briefing.record_telegram(
  p_round uuid, p_generation bigint, p_attempts integer, p_state text, p_reason text, p_receipt text, p_retry integer)
RETURNS TABLE (round_id text, state text) LANGUAGE sql AS $$
  WITH done AS (
    UPDATE drive_briefing.round x
       SET telegram_state = p_state, telegram_reason = NULLIF(p_reason, ''),
           telegram_receipt = CASE WHEN p_state = 'sent' AND p_receipt ~ '^[0-9]{1,19}$' THEN 'telegram:' || p_receipt END,
           next_attempt_at = CASE WHEN p_state = 'deferred' THEN now() + make_interval(secs => GREATEST(p_retry, 0)) END,
           updated_at = now()
     WHERE x.round_id = p_round AND x.telegram_state = 'sending'
       AND x.telegram_generation = p_generation AND x.telegram_attempts = p_attempts
       AND p_state IN ('sent', 'deferred', 'failed', 'unknown')
    RETURNING x.telegram_state)
  SELECT p_round::text, COALESCE((SELECT telegram_state FROM done), 'not_recorded')
$$;

-- Store the newest report of each round. p_reports: [{date, slot, run_key, revision,
-- doc_id}]. Reports before the first day of the vault path are left out. A round that
-- the trackers did not show yet is only recorded, so its briefing can still follow.
CREATE OR REPLACE FUNCTION drive_briefing.register_reports(p_job text, p_reports jsonb)
RETURNS TABLE (added integer) LANGUAGE sql AS $$
  WITH stored AS (
    INSERT INTO drive_briefing.round AS x
      (job_id, round_date, slot, state, reason, run_key, revision, doc_id, export_state, export_since)
    SELECT p_job, (r->>'date')::date, r->>'slot', 'recorded', 'report_only', r->>'run_key',
           (r->>'revision')::integer, r->>'doc_id', 'new', now()
      FROM jsonb_array_elements(p_reports) r
     WHERE (r->>'date')::date >= '2026-12-24'
       AND EXISTS (SELECT 1 FROM drive_briefing.source s WHERE s.job_id = p_job AND s.enabled AND s.seeded)
    ON CONFLICT (job_id, round_date, slot) DO UPDATE
      SET run_key = EXCLUDED.run_key, revision = EXCLUDED.revision, doc_id = EXCLUDED.doc_id,
          export_state = 'new', export_since = now(), attempts = 0, last_error = NULL,
          doc_modified = NULL, export_sha256 = NULL
      WHERE (EXCLUDED.revision >= COALESCE(x.revision, 0)
             OR regexp_replace(EXCLUDED.run_key, '-r[0-9]+$', '') <> regexp_replace(x.run_key, '-r[0-9]+$', ''))
        AND (x.run_key, x.doc_id) IS DISTINCT FROM (EXCLUDED.run_key, EXCLUDED.doc_id)
    RETURNING 1)
  SELECT count(*)::integer FROM stored
$$;

-- What the relay looks at: waiting reports first, then failed ones of the last 30 days
-- and all of the last week, because a report can be corrected in Drive without a new row in the tracker.
CREATE OR REPLACE FUNCTION drive_briefing.due_exports(p_limit integer)
RETURNS TABLE (round_id text, job_id text, run_key text, doc_id text, export_state text, export_sha256 text, doc_modified text)
LANGUAGE sql STABLE AS $$
  SELECT r.round_id::text, r.job_id, r.run_key, r.doc_id, r.export_state, r.export_sha256, r.doc_modified
    FROM drive_briefing.round r
   WHERE EXISTS (SELECT 1 FROM drive_briefing.relay s WHERE s.enabled)
     AND (r.export_state IN ('new', 'retry')
          OR (r.export_state = 'failed' AND r.round_date >= (now() AT TIME ZONE 'Asia/Seoul')::date - 30)
          OR r.round_date >= (now() AT TIME ZONE 'Asia/Seoul')::date - 7)
     AND r.export_state IS NOT NULL
   ORDER BY r.export_state NOT IN ('new', 'retry'), r.checked_at NULLS FIRST, r.export_since
   LIMIT p_limit
$$;

-- The result of one look. p_result: final (the Gateway knows this text), same (the
-- document did not change since the last result), again (this report only; the seventh
-- time in a row it has failed, and it is still tried), refused (this version is not
-- accepted) or down (Drive or the Gateway, so no fault of the report). A newer report that came in meanwhile is not touched.
CREATE OR REPLACE FUNCTION drive_briefing.record_export(
  p_round uuid, p_run_key text, p_doc text, p_result text, p_sha text, p_modified text, p_error text)
RETURNS TABLE (state text) LANGUAGE sql AS $$
  WITH done AS (
    UPDATE drive_briefing.round x
       SET checked_at = now(),
           export_state = CASE p_result
             WHEN 'final' THEN 'done' WHEN 'refused' THEN 'failed'
             WHEN 'same' THEN CASE WHEN x.export_state = 'failed' THEN 'failed' ELSE 'done' END
             WHEN 'again' THEN CASE WHEN x.export_state = 'failed' OR x.attempts >= 6 THEN 'failed' ELSE 'retry' END
             ELSE CASE WHEN x.export_state = 'new' THEN 'retry' ELSE x.export_state END END,
           export_since = CASE WHEN p_result = 'again' AND x.export_state = 'done' THEN now() ELSE x.export_since END,
           attempts = CASE p_result WHEN 'again' THEN x.attempts + 1 WHEN 'down' THEN x.attempts ELSE 0 END,
           export_sha256 = CASE WHEN p_result = 'final' THEN p_sha ELSE x.export_sha256 END,
           doc_modified = CASE p_result WHEN 'again' THEN NULL WHEN 'down' THEN x.doc_modified ELSE p_modified END,
           last_error = CASE WHEN p_result IN ('again', 'refused') OR (p_result = 'down' AND x.export_state <> 'failed') THEN p_error
                             WHEN p_result = 'final' THEN NULL ELSE x.last_error END
     WHERE x.round_id = p_round AND x.run_key = p_run_key AND x.doc_id = p_doc
    RETURNING x.export_state)
  SELECT COALESCE((SELECT export_state FROM done), 'not_recorded')
$$;

-- Why a run of the relay has to fail: reports that need a person, or that wait for more
-- than an hour. The same problem fails one run a day. No row when nothing is new.
CREATE OR REPLACE FUNCTION drive_briefing.export_problems()
RETURNS TABLE (message text) LANGUAGE sql AS $$
  -- Late ones first, then the newest failures. After 30 days nobody can mend them.
  WITH found AS (
    SELECT concat_ws(' ', 'VAULT_RELAY', CASE WHEN r.export_state = 'failed' THEN r.run_key ELSE 'late' END,
                     COALESCE(r.last_error, 'waiting')) AS line,
           bool_or(r.export_state = 'failed') AS failed, max(r.round_date) AS day
      FROM drive_briefing.round r
     WHERE r.round_date >= (now() AT TIME ZONE 'Asia/Seoul')::date - 30
       AND (r.export_state = 'failed' OR (r.export_state IN ('new', 'retry') AND r.export_since < now() - interval '60 minutes'))
     GROUP BY 1 ORDER BY 2, 3 DESC, 1 LIMIT 10), problem AS (
    SELECT string_agg(line, ' / ' ORDER BY failed, day DESC, line) AS text FROM found), told AS (
    -- No problem clears the memory, so the next one is told at once.
    UPDATE drive_briefing.relay s SET told = p.text, told_at = now()
      FROM problem p
     WHERE s.enabled AND (s.told IS DISTINCT FROM p.text OR s.told_at < now() - interval '23 hours 55 minutes')
    RETURNING p.text)
  SELECT text FROM told WHERE text IS NOT NULL
$$;

-- Rounds this run could not finish, for the error of the run.
CREATE OR REPLACE FUNCTION drive_briefing.recent_problems()
RETURNS TABLE (problems integer) LANGUAGE sql STABLE AS $$
  SELECT count(*)::integer FROM drive_briefing.round r
   WHERE r.updated_at > now() - interval '5 minutes'
     AND (r.state = 'failed' OR (r.state = 'pending' AND r.reason IS NOT NULL) OR r.telegram_state IN ('failed', 'unknown')
          OR (r.state = 'ready' AND r.mail_outcome IS DISTINCT FROM 'accepted'))
$$;

-- Claim the missing rounds nobody was told about. p_missing: [{job_id, date,
-- slot}]. No row while the channel is held or the chat 'drive-missing' is not
-- enabled, and then nothing is claimed either. An interrupted send is unknown.
CREATE OR REPLACE FUNCTION drive_briefing.claim_missing(p_missing jsonb, p_run text)
RETURNS TABLE (chat_id text, items jsonb, run_id text) LANGUAGE plpgsql AS $$
BEGIN
  UPDATE drive_briefing.missing_alert a SET state = 'unknown', updated_at = now()
   WHERE a.state = 'sending' AND a.updated_at < now() - interval '600 seconds';
  SELECT d.chat_id INTO chat_id FROM research_mail.telegram_destination d, research_mail.telegram_channel c
   WHERE d.job_id = 'drive-missing' AND d.enabled AND c.channel = 'telegram' AND c.enabled FOR SHARE;
  IF NOT FOUND THEN RETURN; END IF;
  WITH claimed AS (
    INSERT INTO drive_briefing.missing_alert AS a (job_id, round_date, slot, state, run_id)
    SELECT m->>'job_id', (m->>'date')::date, m->>'slot', 'sending', p_run FROM jsonb_array_elements(p_missing) m
    ON CONFLICT (job_id, round_date, slot) DO UPDATE SET state = 'sending', run_id = p_run, updated_at = now()
      WHERE a.state = 'failed'
    RETURNING a.job_id, a.round_date, a.slot)
  SELECT jsonb_agg(jsonb_build_object('job_id', c.job_id, 'date', c.round_date::text, 'slot', c.slot)
                   ORDER BY c.job_id, c.slot) INTO items FROM claimed c;
  run_id := p_run;
  IF items IS NOT NULL THEN RETURN NEXT; END IF;
END
$$;

CREATE OR REPLACE FUNCTION drive_briefing.record_missing(p_run text, p_state text)
RETURNS TABLE (recorded integer) LANGUAGE sql AS $$
  WITH done AS (
    UPDATE drive_briefing.missing_alert a SET state = p_state, updated_at = now()
     WHERE a.run_id = p_run AND a.state = 'sending' AND p_state IN ('sent', 'failed', 'unknown')
    RETURNING 1)
  SELECT count(*)::integer FROM done
$$;

-- The template and registration of the mail. A template version is never edited
-- in place. 'owner' and 'main' are the references the owner already entered.
INSERT INTO general_mail.template (template_id, template_version, subject_template, body_template, allowed_vars)
VALUES ('drive-briefing', 1, '[확인 전] {{label}} {{date}} {{slot}} 브리핑 {{count}}건', '{{body}}',
  '{label,date,slot,count,body}')
ON CONFLICT (template_id, template_version) DO NOTHING;

INSERT INTO general_mail.registration (producer_id, purpose, recipient_ref, sender_profile, template_id, template_version, enabled)
VALUES ('n8n-ops', 'drive-briefing', 'owner', 'main', 'drive-briefing', 1, true)
ON CONFLICT (producer_id, purpose, recipient_ref, sender_profile, template_id, template_version) DO NOTHING;
