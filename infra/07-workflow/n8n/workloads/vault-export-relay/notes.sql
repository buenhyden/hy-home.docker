-- Ledger of the notes that go straight from a tracker to the vault: the study notes and the
-- personal reports. Not applied by any automation: the owner runs it in the research_mail
-- database, as the role of the n8n Postgres credential. It depends on no other ledger.
-- The spreadsheet IDs are entered by the owner and never leave this database.

CREATE SCHEMA IF NOT EXISTS vault_note;

-- One tracker per job, and its switch. Without an enabled row nothing is read or due.
-- problem: why the last read of the tracker cannot be trusted, and since when.
CREATE TABLE IF NOT EXISTS vault_note.source (
    job_id text PRIMARY KEY CHECK (job_id IN (
        'civil', 'english', 'ai', 'cs', 'brief', 'daily-review', 'weekly-review')),
    document_id text NOT NULL CHECK (document_id ~ '^[A-Za-z0-9_-]{20,100}$'),
    enabled boolean NOT NULL DEFAULT false,
    problem text CHECK (problem ~ '^[a-z0-9_]{1,80}$'),
    problem_since timestamptz
);

-- One note on its way to the vault for each pair of round key and note key. A personal
-- report is the only document of its round, so its note key is just `report`. The states are
-- those of drive_briefing.report: `new` and `retry` wait, `done` has a final answer of the
-- Gateway, `failed` needs a person. `invalid` names what is wrong with the row of the list;
-- such a note is never sent.
CREATE TABLE IF NOT EXISTS vault_note.note (
    report_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id text NOT NULL REFERENCES vault_note.source,
    run_key text NOT NULL CHECK (run_key ~ '^[A-Za-z0-9-]{1,128}$'),
    note_key text NOT NULL CHECK (note_key ~ '^[A-Za-z0-9-]{1,128}$'),
    doc_id text CHECK (doc_id ~ '^[A-Za-z0-9_-]{20,128}$'),
    invalid text CHECK (invalid ~ '^[a-z0-9_]{1,80}$'),
    export_state text NOT NULL CHECK (export_state IN ('new', 'retry', 'done', 'failed')),
    export_sha256 text CHECK (export_sha256 ~ '^[0-9a-f]{64}$'),
    doc_modified text,
    attempts integer NOT NULL DEFAULT 0,
    last_error text CHECK (last_error ~ '^[a-z0-9_]{1,80}$'),
    answer text CHECK (answer IN ('accepted', 'duplicate', 'held')),
    answered_at timestamptz,
    export_since timestamptz NOT NULL DEFAULT now(),
    checked_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    -- Only for a delivered note: why its round contradicts the tracker now. Until that is
    -- mended no correction of it is sent, and then it is looked at once more, however old.
    paused text CHECK (paused ~ '^[a-z0-9_]{1,80}$'),
    recheck boolean NOT NULL DEFAULT false,
    UNIQUE (job_id, run_key, note_key),
    CHECK (doc_id IS NOT NULL OR invalid IS NOT NULL)
);

-- The last look that Google and the Gateway answered; before the first one it says nothing.
-- An outage does not count as a look, so
-- a delivered document whose days end meanwhile is looked at once more.
ALTER TABLE vault_note.note ADD COLUMN IF NOT EXISTS looked_at timestamptz;

-- What the last failed run has told, so that the same problem fails one run a day.
CREATE TABLE IF NOT EXISTS vault_note.told (
    kind text PRIMARY KEY CHECK (kind IN ('study', 'personal')),
    text text,
    at timestamptz
);
INSERT INTO vault_note.told (kind) VALUES ('study'), ('personal') ON CONFLICT DO NOTHING;

-- Each kind has a flow of its own, which sees nothing of the other.
CREATE OR REPLACE FUNCTION vault_note.kind_of(p_job text) RETURNS text LANGUAGE sql IMMUTABLE AS $$
  SELECT CASE WHEN p_job IN ('brief', 'daily-review', 'weekly-review') THEN 'personal' ELSE 'study' END
$$;

CREATE OR REPLACE FUNCTION vault_note.sources(p_kind text)
RETURNS TABLE (job_id text, document_id text) LANGUAGE sql STABLE AS $$
  SELECT s.job_id, s.document_id FROM vault_note.source s
   WHERE s.enabled AND vault_note.kind_of(s.job_id) = p_kind ORDER BY s.job_id
$$;

-- Store one read of a tracker. p_notes: [{run_key, note_key, doc_id, invalid}], every note
-- of the list whose round is in the round log, or NULL when the tracker could not be read.
-- An undelivered note whose row is gone or has other keys goes too. A delivered one stays.
CREATE OR REPLACE FUNCTION vault_note.register(p_job text, p_problem text, p_notes jsonb)
RETURNS TABLE (added integer) LANGUAGE sql AS $$
  WITH given AS (
    SELECT r->>'run_key' AS run_key, r->>'note_key' AS note_key, r->>'doc_id' AS doc_id, r->>'invalid' AS invalid
      FROM jsonb_array_elements(p_notes) r
     WHERE EXISTS (SELECT 1 FROM vault_note.source s WHERE s.job_id = p_job AND s.enabled)
  ), seen AS (
    UPDATE vault_note.source s
       SET problem = NULLIF(p_problem, ''),
           problem_since = CASE WHEN NULLIF(p_problem, '') IS NULL THEN NULL
                                WHEN s.problem = p_problem THEN s.problem_since ELSE now() END
     WHERE s.job_id = p_job AND s.enabled
  ), gone AS (
    DELETE FROM vault_note.note x
     WHERE p_notes IS NOT NULL AND x.job_id = p_job AND x.export_state <> 'done'
       AND NOT EXISTS (SELECT 1 FROM given g WHERE g.run_key = x.run_key AND g.note_key = x.note_key)
  ), kept AS (
    SELECT x.report_id, x.run_key, x.note_key, g.invalid FROM vault_note.note x JOIN given g USING (run_key, note_key)
     WHERE x.job_id = p_job AND x.export_state = 'done' AND x.doc_id IS NOT DISTINCT FROM g.doc_id
  ), paused AS (
    UPDATE vault_note.note x SET paused = k.invalid, recheck = k.invalid IS NULL
      FROM kept k WHERE x.report_id = k.report_id AND x.paused IS DISTINCT FROM k.invalid
  ), stored AS (
    INSERT INTO vault_note.note AS x (job_id, run_key, note_key, doc_id, invalid, export_state, last_error)
    SELECT p_job, g.run_key, g.note_key, g.doc_id, g.invalid,
           CASE WHEN g.invalid IS NULL THEN 'new' ELSE 'failed' END, g.invalid
      FROM given g WHERE NOT EXISTS (SELECT 1 FROM kept k WHERE k.run_key = g.run_key AND k.note_key = g.note_key)
    ON CONFLICT (job_id, run_key, note_key) DO UPDATE
      SET doc_id = EXCLUDED.doc_id, invalid = EXCLUDED.invalid, export_state = EXCLUDED.export_state,
          last_error = EXCLUDED.last_error, export_since = now(), attempts = 0, doc_modified = NULL, paused = NULL,
          export_sha256 = CASE WHEN x.doc_id = EXCLUDED.doc_id THEN x.export_sha256 END
      WHERE (x.doc_id, x.invalid) IS DISTINCT FROM (EXCLUDED.doc_id, EXCLUDED.invalid)
    RETURNING 1)
  SELECT count(*)::integer FROM stored
$$;

-- What the relay looks at: waiting notes first, then failed and held ones of the last 30
-- days and all of the last seven days. The days count from the day the note was first
-- seen, because the first run takes notes that are weeks old. A note leaves after an
-- answered look that came later than its seven days, or after 30 days.
CREATE OR REPLACE FUNCTION vault_note.due(p_kind text, p_limit integer)
RETURNS TABLE (report_id text, job_id text, run_key text, note_key text, doc_id text, export_state text,
  export_sha256 text, doc_modified text, answer text) LANGUAGE sql STABLE AS $$
  SELECT x.report_id::text, x.job_id, x.run_key, x.note_key, x.doc_id, x.export_state, x.export_sha256, x.doc_modified, x.answer
    FROM vault_note.note x JOIN vault_note.source s USING (job_id)
   WHERE s.enabled AND vault_note.kind_of(x.job_id) = p_kind AND x.invalid IS NULL AND x.paused IS NULL
     AND (x.export_state IN ('new', 'retry') OR x.recheck
          OR ((x.export_state = 'failed' OR x.answer = 'held') AND x.created_at > now() - interval '30 days')
          OR (COALESCE(x.looked_at, x.checked_at) < x.created_at + interval '7 days'
              AND x.created_at > now() - interval '30 days'))
   -- The first run of a round goes before its repeat, which adds to the same note.
   ORDER BY x.export_state NOT IN ('new', 'retry'), x.checked_at NULLS FIRST, x.export_since,
            length(x.run_key), x.run_key, x.note_key
   LIMIT p_limit
$$;

-- What one look at a note gave. p_result is that of drive_briefing.record_export, and also
-- wait: the title still says that the document is planned, which is no failure.
CREATE OR REPLACE FUNCTION vault_note.record(
  p_report uuid, p_run_key text, p_doc text, p_result text, p_sha text, p_modified text, p_error text, p_answer text)
RETURNS TABLE (state text) LANGUAGE sql AS $$
  WITH next AS (
    SELECT x.report_id AS id, CASE p_result
             WHEN 'final' THEN 'done' WHEN 'refused' THEN 'failed'
             WHEN 'wait' THEN CASE WHEN x.export_state = 'done' THEN 'done' ELSE 'new' END
             WHEN 'same' THEN CASE WHEN x.export_state = 'failed' THEN 'failed' ELSE 'done' END
             WHEN 'again' THEN CASE WHEN x.export_state = 'failed' OR x.attempts >= 6 THEN 'failed' ELSE 'retry' END
             ELSE CASE WHEN x.export_state = 'new' THEN 'retry' ELSE x.export_state END END AS state
      FROM vault_note.note x
     WHERE x.report_id = p_report AND x.run_key = p_run_key AND x.doc_id = p_doc AND x.invalid IS NULL FOR UPDATE
  ), done AS (
    UPDATE vault_note.note x
       SET checked_at = now(), looked_at = CASE WHEN p_result = 'down' THEN COALESCE(x.looked_at, x.checked_at) ELSE now() END,
           export_state = n.state, recheck = x.recheck AND p_result = 'down',
           export_since = CASE WHEN p_result = 'wait' OR (p_result = 'again' AND x.export_state = 'done') THEN now()
                               ELSE x.export_since END,
           attempts = CASE p_result WHEN 'again' THEN x.attempts + 1 WHEN 'down' THEN x.attempts ELSE 0 END,
           export_sha256 = CASE WHEN p_result = 'final' THEN p_sha ELSE x.export_sha256 END,
           -- A new title can release a held note, so its document is read in every run.
           doc_modified = CASE WHEN p_result IN ('again', 'wait') OR p_answer = 'held' THEN NULL
                               WHEN p_result = 'down' THEN x.doc_modified ELSE p_modified END,
           answer = CASE WHEN p_result = 'final' THEN COALESCE(NULLIF(p_answer, ''), x.answer) ELSE x.answer END,
           answered_at = CASE WHEN p_result = 'final' AND p_answer <> '' THEN now() ELSE x.answered_at END,
           last_error = CASE WHEN p_result IN ('again', 'refused', 'wait')
                                  OR (p_result = 'down' AND x.export_state <> 'failed') THEN p_error
                             WHEN p_result = 'final' OR (p_result = 'same' AND n.state = 'done') THEN NULL
                             ELSE x.last_error END
      FROM next n WHERE x.report_id = n.id
    RETURNING x.export_state)
  SELECT COALESCE((SELECT export_state FROM done), 'not_recorded')
$$;

-- The error of a run: trackers that cannot be read, notes that need a person, and that
-- some wait too long. The flow runs once an hour, so an outage is told after the second
-- run. A row that is wrong is told at once. The same text fails one run a day.
CREATE OR REPLACE FUNCTION vault_note.problems(p_kind text) RETURNS TABLE (message text) LANGUAGE sql AS $$
  WITH source AS (
    SELECT * FROM vault_note.source s WHERE s.enabled AND vault_note.kind_of(s.job_id) = p_kind
  ), line AS (
    SELECT 0 AS rank, concat_ws(' ', s.job_id, s.problem) AS text, s.problem_since AS at FROM source s
     WHERE (s.problem !~ '^read_' OR s.problem_since < now() - interval '50 minutes')
    UNION ALL
    SELECT DISTINCT 1, concat_ws(' ', 'late', COALESCE(x.last_error, 'waiting')), NULL::timestamptz
      FROM vault_note.note x JOIN source s USING (job_id)
     WHERE x.export_state IN ('new', 'retry') AND x.export_since < now() - interval '130 minutes'
       AND x.checked_at IS NOT NULL
    UNION ALL
    -- No alert of Prometheus knows a held note, so it is told here.
    SELECT 2, concat_ws(' ', x.run_key || CASE p_kind WHEN 'study' THEN '/' || x.note_key ELSE '' END, CASE WHEN x.export_state = 'failed' THEN x.last_error ELSE COALESCE(x.paused, 'held') END), x.created_at
      FROM vault_note.note x JOIN source s USING (job_id)
     WHERE (x.paused IS NOT NULL OR (x.created_at > now() - interval '30 days'
       AND (x.export_state = 'failed' OR (x.export_state = 'done' AND x.answer = 'held'))
       -- The round log is written last, so its row may only be a little late.
       AND (x.invalid IS DISTINCT FROM 'no_round' OR x.export_since < now() - interval '50 minutes')))
  ), first AS (
    SELECT * FROM line ORDER BY rank, at DESC NULLS LAST, text LIMIT 10
  ), problem AS (
    SELECT 'VAULT_RELAY ' || string_agg(f.text, ' / ' ORDER BY f.rank, f.at DESC NULLS LAST, f.text) AS text FROM first f
  ), told AS (
    -- No problem clears the memory, so the next one is told at once.
    UPDATE vault_note.told t SET text = p.text, at = now() FROM problem p
     WHERE t.kind = p_kind AND (t.text IS DISTINCT FROM p.text OR t.at < now() - interval '23 hours 55 minutes')
    RETURNING p.text)
  SELECT text FROM told WHERE text IS NOT NULL
$$;
