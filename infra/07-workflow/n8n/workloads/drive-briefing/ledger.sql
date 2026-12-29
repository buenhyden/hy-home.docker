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

-- The report that the briefing links: the first run of the round in the round log.
ALTER TABLE drive_briefing.round ADD COLUMN IF NOT EXISTS run_key text
    CHECK (run_key ~ '^[A-Za-z0-9-]{1,128}$');
ALTER TABLE drive_briefing.round ADD COLUMN IF NOT EXISTS revision integer CHECK (revision >= 1);
ALTER TABLE drive_briefing.round ADD COLUMN IF NOT EXISTS doc_id text CHECK (doc_id ~ '^[A-Za-z0-9_-]{20,128}$');

-- One report on its way to the vault for each key of the round log. A repeat (-rN) adds
-- to its round and is a report of its own. `new` and `retry` wait, `done` has a final
-- answer of the Gateway, and `failed` needs a person. `invalid` names what is wrong with
-- the row of the round log; such a report is never sent.
CREATE TABLE IF NOT EXISTS drive_briefing.report (
    report_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id text NOT NULL REFERENCES drive_briefing.source,
    round_date date NOT NULL,
    run_key text NOT NULL CHECK (run_key ~ '^[A-Za-z0-9-]{1,128}$'),
    doc_id text CHECK (doc_id ~ '^[A-Za-z0-9_-]{20,128}$'),
    invalid text CHECK (invalid ~ '^[a-z0-9_]{1,80}$'),
    export_state text NOT NULL CHECK (export_state IN ('new', 'retry', 'done', 'failed')),
    export_sha256 text CHECK (export_sha256 ~ '^[0-9a-f]{64}$'),
    doc_modified text,
    attempts integer NOT NULL DEFAULT 0,
    last_error text CHECK (last_error ~ '^[a-z0-9_]{1,80}$'),
    answer text CHECK (answer IN ('accepted', 'duplicate', 'held')),
    answered_at timestamptz,
    failed_at timestamptz,
    export_since timestamptz NOT NULL DEFAULT now(),
    checked_at timestamptz,
    UNIQUE (job_id, run_key),
    CHECK (doc_id IS NOT NULL OR invalid IS NOT NULL)
);

-- The last look that Google and the Gateway answered; before the first one it says nothing.
-- An outage does not count as a look, so
-- a delivered document whose days end meanwhile is looked at once more.
ALTER TABLE drive_briefing.report ADD COLUMN IF NOT EXISTS looked_at timestamptz;

-- The switch of the relay. No row or false: nothing is due.
CREATE TABLE IF NOT EXISTS drive_briefing.relay (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    enabled boolean NOT NULL DEFAULT false,
    told text,
    told_at timestamptz
);
-- For the line about the vault in the next briefing email: the reports that the receiver
-- took, as the Gateway counts them (NULL: not known now), and what the last email has told.
ALTER TABLE drive_briefing.relay ADD COLUMN IF NOT EXISTS written integer;
ALTER TABLE drive_briefing.relay ADD COLUMN IF NOT EXISTS mailed_written integer NOT NULL DEFAULT 0;
ALTER TABLE drive_briefing.relay ADD COLUMN IF NOT EXISTS mailed_at timestamptz;
-- The backup of the vault on the host of the receiver: the notes that the last one left
-- out, how it ended (0 ok, 1 notes stalled, 2 tool missing, 3 push failed, 4 error,
-- -1 any other number; the receiver sends 0 to 4, so they stay), and when it ran. The time stays here when Prometheus has forgotten it.
ALTER TABLE drive_briefing.relay ADD COLUMN IF NOT EXISTS backup_stalled integer;
ALTER TABLE drive_briefing.relay ADD COLUMN IF NOT EXISTS backup_outcome integer;
ALTER TABLE drive_briefing.relay ADD COLUMN IF NOT EXISTS backup_at timestamptz;
-- The last look that gave an answer. The backup runs after the last look of a day, so its
-- age counts from there and not from the briefing.
ALTER TABLE drive_briefing.relay ADD COLUMN IF NOT EXISTS looked_at timestamptz;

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
  note text;
  gen bigint;
  chat text;
BEGIN
  round_id := p_round::text; route := 'none';
  SELECT * INTO r FROM drive_briefing.round x WHERE x.round_id = p_round FOR UPDATE;
  IF NOT FOUND THEN RETURN NEXT; RETURN; END IF;
  IF r.state = 'pending' AND p_count > 0 THEN
    note := drive_briefing.vault_note();
    UPDATE drive_briefing.round x
       SET state = 'ready', reason = NULL, item_count = p_count, rows = p_rows,
           -- Both texts are kept as they go out, so the lines about the vault are told once.
           mail_text = p_mail || COALESCE(E'\n\n' || note, ''),
           telegram_text = p_telegram || COALESCE(E'\n\n' || split_part(note, E'\n', 1), ''), updated_at = now()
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

-- Store the reports of the round log. p_reports: [{date, slot, run_key, revision, doc_id,
-- invalid}]. Reports before the first day of the vault path are left out. A round that
-- the trackers did not show yet is only recorded, so its briefing can still follow. With
-- p_whole the list holds every key of the round log, so an undelivered report whose key is
-- gone goes too. A delivered one stays as it is, whatever happens to its row.
DROP FUNCTION IF EXISTS drive_briefing.register_reports(text, jsonb);
CREATE OR REPLACE FUNCTION drive_briefing.register_reports(p_job text, p_reports jsonb, p_whole boolean DEFAULT false)
RETURNS TABLE (added integer) LANGUAGE sql AS $$
  WITH given AS (
    SELECT (r->>'date')::date AS day, r->>'slot' AS slot, r->>'run_key' AS run_key,
           (r->>'revision')::integer AS revision, r->>'doc_id' AS doc_id, r->>'invalid' AS invalid
      FROM jsonb_array_elements(p_reports) r
     WHERE (r->>'date')::date >= '2026-12-24'
       AND EXISTS (SELECT 1 FROM drive_briefing.source s WHERE s.job_id = p_job AND s.enabled AND s.seeded)
  ), linked AS (
    INSERT INTO drive_briefing.round AS x (job_id, round_date, slot, state, reason, run_key, revision, doc_id)
    SELECT DISTINCT ON (g.day, g.slot) p_job, g.day, g.slot, 'recorded', 'report_only', g.run_key, g.revision, g.doc_id
      FROM given g WHERE g.doc_id IS NOT NULL ORDER BY g.day, g.slot, g.revision
    ON CONFLICT (job_id, round_date, slot) DO UPDATE
      SET run_key = EXCLUDED.run_key, revision = EXCLUDED.revision, doc_id = EXCLUDED.doc_id
      WHERE (EXCLUDED.revision <= COALESCE(x.revision, EXCLUDED.revision)
             OR regexp_replace(EXCLUDED.run_key, '-r[0-9]+$', '') <> regexp_replace(x.run_key, '-r[0-9]+$', ''))
        AND (x.run_key, x.doc_id) IS DISTINCT FROM (EXCLUDED.run_key, EXCLUDED.doc_id)
  ), gone AS (
    DELETE FROM drive_briefing.report x
     WHERE p_whole AND x.job_id = p_job AND x.export_state <> 'done'
       AND NOT EXISTS (SELECT 1 FROM given g WHERE g.run_key = x.run_key)
  ), stored AS (
    INSERT INTO drive_briefing.report AS x (job_id, round_date, run_key, doc_id, invalid, export_state, last_error, failed_at)
    SELECT p_job, g.day, g.run_key, g.doc_id, g.invalid, CASE WHEN g.invalid IS NULL THEN 'new' ELSE 'failed' END,
           g.invalid, CASE WHEN g.invalid IS NOT NULL THEN now() END
      FROM given g
    ON CONFLICT (job_id, run_key) DO UPDATE
      SET doc_id = EXCLUDED.doc_id, invalid = EXCLUDED.invalid, export_state = EXCLUDED.export_state,
          last_error = EXCLUDED.last_error, failed_at = EXCLUDED.failed_at, export_since = now(), attempts = 0,
          doc_modified = NULL, export_sha256 = CASE WHEN x.doc_id = EXCLUDED.doc_id THEN x.export_sha256 END
      WHERE (x.doc_id, x.invalid) IS DISTINCT FROM (EXCLUDED.doc_id, EXCLUDED.invalid)
        AND NOT (x.export_state = 'done' AND x.doc_id IS NOT DISTINCT FROM EXCLUDED.doc_id)
    RETURNING 1)
  SELECT count(*)::integer FROM stored
$$;

-- What the relay looks at: waiting reports first, then failed and held ones of the last 30
-- days and all of the last seven days, because a document can be corrected without a new row.
-- A report leaves after an answered look that came later than its seven days, or after 30 days.
DROP FUNCTION IF EXISTS drive_briefing.due_exports(integer);
CREATE FUNCTION drive_briefing.due_exports(p_limit integer)
RETURNS TABLE (report_id text, job_id text, run_key text, doc_id text, export_state text, export_sha256 text, doc_modified text)
LANGUAGE sql STABLE AS $$
  SELECT r.report_id::text, r.job_id, r.run_key, r.doc_id, r.export_state, r.export_sha256, r.doc_modified
    FROM drive_briefing.report r
   WHERE EXISTS (SELECT 1 FROM drive_briefing.relay s WHERE s.enabled)
     AND r.invalid IS NULL
     AND (r.export_state IN ('new', 'retry')
          OR ((r.export_state = 'failed' OR r.answer = 'held') AND r.round_date >= (now() AT TIME ZONE 'Asia/Seoul')::date - 30)
          OR (COALESCE(r.looked_at, r.checked_at) < (r.round_date + 8)::timestamp AT TIME ZONE 'Asia/Seoul'
              AND r.round_date >= (now() AT TIME ZONE 'Asia/Seoul')::date - 30))
   ORDER BY r.export_state NOT IN ('new', 'retry'), r.checked_at NULLS FIRST, r.export_since, r.run_key
   LIMIT p_limit
$$;

-- What one look at a report gave. p_result: final (p_answer says which), same, again,
-- refused or down. A report that changed meanwhile is left alone.
DROP FUNCTION IF EXISTS drive_briefing.record_export(uuid, text, text, text, text, text, text);
CREATE OR REPLACE FUNCTION drive_briefing.record_export(
  p_report uuid, p_run_key text, p_doc text, p_result text, p_sha text, p_modified text, p_error text, p_answer text)
RETURNS TABLE (state text) LANGUAGE sql AS $$
  WITH next AS (
    SELECT x.report_id AS id, CASE p_result
             WHEN 'final' THEN 'done' WHEN 'refused' THEN 'failed'
             WHEN 'same' THEN CASE WHEN x.export_state = 'failed' THEN 'failed' ELSE 'done' END
             WHEN 'again' THEN CASE WHEN x.export_state = 'failed' OR x.attempts >= 6 THEN 'failed' ELSE 'retry' END
             ELSE CASE WHEN x.export_state = 'new' THEN 'retry' ELSE x.export_state END END AS state
      FROM drive_briefing.report x
     WHERE x.report_id = p_report AND x.run_key = p_run_key AND x.doc_id = p_doc AND x.invalid IS NULL FOR UPDATE
  ), done AS (
    UPDATE drive_briefing.report x
       SET checked_at = now(), looked_at = CASE WHEN p_result = 'down' THEN COALESCE(x.looked_at, x.checked_at) ELSE now() END,
           export_state = n.state,
           export_since = CASE WHEN p_result = 'again' AND x.export_state = 'done' THEN now() ELSE x.export_since END,
           attempts = CASE p_result WHEN 'again' THEN x.attempts + 1 WHEN 'down' THEN x.attempts ELSE 0 END,
           export_sha256 = CASE WHEN p_result = 'final' THEN p_sha ELSE x.export_sha256 END,
           doc_modified = CASE p_result WHEN 'again' THEN NULL WHEN 'down' THEN x.doc_modified ELSE p_modified END,
           answer = CASE WHEN p_result = 'final' THEN COALESCE(NULLIF(p_answer, ''), x.answer) ELSE x.answer END,
           answered_at = CASE WHEN p_result = 'final' AND p_answer <> '' THEN now() ELSE x.answered_at END,
           -- The time of this failure, so that one email tells it.
           failed_at = CASE WHEN n.state <> 'failed' THEN NULL
                            WHEN x.export_state <> 'failed' OR (p_result = 'refused' AND x.last_error IS DISTINCT FROM p_error) THEN now()
                            ELSE x.failed_at END,
           last_error = CASE WHEN p_result IN ('again', 'refused') OR (p_result = 'down' AND x.export_state <> 'failed') THEN p_error
                             WHEN p_result = 'final' OR (p_result = 'same' AND n.state = 'done') THEN NULL ELSE x.last_error END
      FROM next n WHERE x.report_id = n.id
    RETURNING x.export_state)
  SELECT COALESCE((SELECT export_state FROM done), 'not_recorded')
$$;

-- What the Gateway and the receiver tell about the vault: the reports written into it, or
-- NULL when unknown, and the last backup, or NULL when there is no news of one.
DROP FUNCTION IF EXISTS drive_briefing.record_written(integer);
CREATE OR REPLACE FUNCTION drive_briefing.record_vault(
  p_written integer, p_stalled integer, p_outcome integer, p_backup timestamptz)
RETURNS TABLE (kept integer) LANGUAGE sql AS $$
  WITH done AS (UPDATE drive_briefing.relay s SET written = p_written,
                backup_stalled = COALESCE(p_stalled, s.backup_stalled),
                backup_outcome = COALESCE(p_outcome, s.backup_outcome),
                -- LEAST would take now() for no news.
                backup_at = GREATEST(s.backup_at, CASE WHEN p_backup > now() THEN now() ELSE p_backup END),
                looked_at = CASE WHEN p_written IS NULL AND p_backup IS NULL THEN s.looked_at ELSE now() END
                WHERE s.enabled RETURNING 1)
  SELECT count(*)::integer FROM done
$$;

-- The lines about the vault for the next briefing email, or NULL while the relay is off.
-- They tell what is new since the last one, so each is told in one email. The first line
-- also tells the state of the backup, which runs once a day, and goes to Telegram as well.
CREATE OR REPLACE FUNCTION drive_briefing.vault_note() RETURNS text LANGUAGE plpgsql AS $$
DECLARE
  s drive_briefing.relay;
  since timestamptz;
  held integer;
  refused integer;
  wrong text;
  more integer;
BEGIN
  SELECT * INTO s FROM drive_briefing.relay x WHERE x.enabled FOR UPDATE;
  IF NOT FOUND THEN RETURN NULL; END IF;
  since := COALESCE(s.mailed_at, now() - interval '1 day');
  SELECT count(*) FILTER (WHERE r.answer = 'held' AND r.answered_at > since),
         count(*) FILTER (WHERE r.export_state = 'failed' AND r.failed_at > since)
    INTO held, refused FROM drive_briefing.report r;
  SELECT string_agg(E'\n검증 실패: ' || f.why || ' ' || f.run_key, '' ORDER BY f.run_key) FILTER (WHERE f.n <= 10),
         count(*) FILTER (WHERE f.n > 10) INTO wrong, more
    FROM (SELECT r.run_key, w.why, row_number() OVER (ORDER BY r.failed_at DESC, r.run_key) AS n FROM drive_briefing.report r JOIN (VALUES
            ('bad_columns', '회차 로그의 열'), ('bad_key', '회차 키 형식'), ('bad_slot', '시간대'), ('bad_span', '수집 구간'), ('bad_url', '보고서 URL'),
            ('doc_twice', '같은 문서가 두 회차에 있음'), ('no_run_id', '문서에 run_id 없음'),
            ('wrong_run_id', '문서의 run_id가 다름'), ('archived', '_archive 안 보고서'),
            ('folder_unknown', '폴더 확인 못 함')) w (error, why) ON w.error = r.last_error
           WHERE r.export_state = 'failed' AND r.failed_at > since) f;
  UPDATE drive_briefing.relay x SET mailed_at = now(), mailed_written = COALESCE(x.written, x.mailed_written);
  RETURN format('vault: 반영 %s · 보류 %s · 거절 %s', CASE WHEN s.written IS NULL THEN '확인 못 함' ELSE greatest(s.written - s.mailed_written, 0)::text END, held, refused)
    -- A number that is not known is no success.
    || CASE WHEN s.backup_outcome = 1 OR (s.backup_outcome IS NULL AND s.backup_stalled > 0)
              THEN format(' · 백업 멈춤 %s건', COALESCE(s.backup_stalled, 0))
            WHEN s.backup_outcome <> 0 THEN format(' · 백업 실패(%s)', CASE s.backup_outcome
              WHEN 2 THEN '도구 없음' WHEN 3 THEN '올리기 실패' WHEN 4 THEN '오류' ELSE '알 수 없는 값' END)
            ELSE '' END
    || CASE WHEN s.backup_at < s.looked_at - interval '26 hours' THEN ' · 백업 안 돎' ELSE '' END
    || COALESCE(wrong, '') || CASE WHEN more > 0 THEN format(E'\n검증 실패: 그 밖 %s건', more) ELSE '' END;
END
$$;

CREATE OR REPLACE FUNCTION drive_briefing.export_problems()
RETURNS TABLE (message text) LANGUAGE sql AS $$
  -- Late ones first, then the newest failures. After 30 days nobody can mend them.
  WITH found AS (
    SELECT concat_ws(' ', 'VAULT_RELAY', CASE WHEN r.export_state = 'failed' THEN r.run_key ELSE 'late' END,
                     COALESCE(r.last_error, 'waiting')) AS line,
           bool_or(r.export_state = 'failed') AS failed, max(r.round_date) AS day
      FROM drive_briefing.report r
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
