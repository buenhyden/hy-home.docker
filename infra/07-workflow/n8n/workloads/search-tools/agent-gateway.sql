-- Acceptance ledger for the agent -> n8n gateway (hyhAgentGateway1).
-- Owner-run in the n8n database on mng-pg as postgres, idempotent, after the n8n 3.4.4 upgrade.
-- The role's password is set separately by the owner (ALTER ROLE from a secret
-- file, never here). Never stores the query: only the request's SHA-256.
--
-- One row per (consumer, idempotency key). A request runs only when accept()
-- inserted its row; a re-request (lost response, slow worker, cancel, retry)
-- gets the recorded state and is never run again. The same key with another
-- request is a conflict. UNKNOWN is never overwritten by the gateway; only the
-- owner's reconcile() settles it. An ACCEPTED row the gateway never settled
-- (its 170 s wait ended before the child's 300 s) turns UNKNOWN after 15 minutes.
-- Retention: the owner prunes settled rows older than 7 days with
--   DELETE FROM agent_gateway.requests
--    WHERE state IN ('SUCCEEDED', 'FAILED') AND created_at < now() - interval '7 days';
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'n8n_agent_gateway') THEN
        CREATE ROLE n8n_agent_gateway LOGIN NOINHERIT CONNECTION LIMIT 5;
    END IF;
END
$$;
CREATE SCHEMA IF NOT EXISTS agent_gateway AUTHORIZATION postgres;
CREATE TABLE IF NOT EXISTS agent_gateway.requests (
    consumer       text        NOT NULL CHECK (consumer IN ('claude-a', 'claude-b', 'codex-a', 'codex-b')),
    idem_key       text        NOT NULL CHECK (idem_key ~ '^[A-Za-z0-9._:-]{8,128}$'),
    op             text        NOT NULL CHECK (op IN ('search', 'search_and_collect')),
    request_hash   text        NOT NULL CHECK (request_hash ~ '^[0-9a-f]{64}$'),
    state          text        NOT NULL DEFAULT 'ACCEPTED'
        CHECK (state IN ('ACCEPTED', 'SUCCEEDED', 'FAILED', 'UNKNOWN')),
    outcome        text,
    diagnostic_ids text[]      NOT NULL DEFAULT '{}',
    created_at     timestamptz NOT NULL DEFAULT now(),
    settled_at     timestamptz,
    PRIMARY KEY (consumer, idem_key)
);

-- Unsettled for longer than any gateway or child execution: outcome unknown.
CREATE OR REPLACE FUNCTION agent_gateway.expire(p_consumer text, p_key text)
RETURNS void
LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog, agent_gateway AS $$
  UPDATE agent_gateway.requests r SET state = 'UNKNOWN', outcome = 'EXPIRED', settled_at = now()
   WHERE r.consumer = p_consumer AND r.idem_key = p_key AND r.state = 'ACCEPTED'
     AND r.created_at < now() - interval '15 minutes';
$$;

-- Accept a request before anything runs. accepted is true only for the call
-- that inserted the row; same_request says whether the stored hash matches.
CREATE OR REPLACE FUNCTION agent_gateway.accept(
  p_consumer text, p_key text, p_op text, p_payload text
) RETURNS TABLE (accepted boolean, state text, same_request boolean, outcome text, diagnostic_ids text)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, agent_gateway AS $$
#variable_conflict use_column
DECLARE
  h text := encode(sha256(convert_to(p_payload, 'UTF8')), 'hex');
  r agent_gateway.requests;
BEGIN
  INSERT INTO agent_gateway.requests (consumer, idem_key, op, request_hash)
  VALUES (p_consumer, p_key, p_op, h)
  ON CONFLICT (consumer, idem_key) DO NOTHING
  RETURNING * INTO r;
  IF FOUND THEN
    RETURN QUERY SELECT true, r.state, true, r.outcome, ''::text;
    RETURN;
  END IF;
  PERFORM agent_gateway.expire(p_consumer, p_key);
  SELECT * INTO r FROM agent_gateway.requests x
   WHERE x.consumer = p_consumer AND x.idem_key = p_key;
  RETURN QUERY SELECT false, r.state, r.request_hash = h, r.outcome,
    array_to_string(r.diagnostic_ids, ',');
END
$$;

-- Record the result once. Only an ACCEPTED row moves; UNKNOWN stays UNKNOWN.
CREATE OR REPLACE FUNCTION agent_gateway.settle(
  p_consumer text, p_key text, p_state text, p_outcome text, p_diagnostic_ids text
) RETURNS text
LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog, agent_gateway AS $$
  UPDATE agent_gateway.requests r
     SET state = p_state, outcome = left(p_outcome, 64), settled_at = now(),
         diagnostic_ids = COALESCE(string_to_array(NULLIF(p_diagnostic_ids, ''), ','), '{}')
   WHERE r.consumer = p_consumer AND r.idem_key = p_key AND r.state = 'ACCEPTED'
     AND p_state IN ('SUCCEEDED', 'FAILED', 'UNKNOWN');
  SELECT r.state FROM agent_gateway.requests r
   WHERE r.consumer = p_consumer AND r.idem_key = p_key;
$$;

-- Status of the caller's own key; the gateway passes the consumer of the
-- webhook the caller authenticated to, so no other consumer's row is visible.
CREATE OR REPLACE FUNCTION agent_gateway.status(p_consumer text, p_key text)
RETURNS TABLE (state text, outcome text, diagnostic_ids text, op text,
               created_at timestamptz, settled_at timestamptz)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, agent_gateway AS $$
#variable_conflict use_column
BEGIN
  PERFORM agent_gateway.expire(p_consumer, p_key);
  RETURN QUERY SELECT r.state, r.outcome, array_to_string(r.diagnostic_ids, ','), r.op,
    r.created_at, r.settled_at
    FROM agent_gateway.requests r WHERE r.consumer = p_consumer AND r.idem_key = p_key;
END
$$;

-- Owner reconciliation from the child execution or gate logs; never granted.
CREATE OR REPLACE FUNCTION agent_gateway.reconcile(p_consumer text, p_key text, p_state text)
RETURNS text
LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog, agent_gateway AS $$
  UPDATE agent_gateway.requests r SET state = p_state, settled_at = now()
   WHERE r.consumer = p_consumer AND r.idem_key = p_key
     AND r.state IN ('ACCEPTED', 'UNKNOWN') AND p_state IN ('SUCCEEDED', 'FAILED');
  SELECT r.state FROM agent_gateway.requests r
   WHERE r.consumer = p_consumer AND r.idem_key = p_key;
$$;

-- Nobody uses the table directly. The gateway role gets the schema and the
-- three request functions only; reconcile() stays with the owner.
REVOKE ALL ON ALL TABLES IN SCHEMA agent_gateway FROM PUBLIC;
REVOKE ALL ON agent_gateway.requests FROM n8n_agent_gateway;
REVOKE ALL ON SCHEMA agent_gateway FROM PUBLIC;
REVOKE ALL ON FUNCTION agent_gateway.expire(text, text),
  agent_gateway.accept(text, text, text, text),
  agent_gateway.settle(text, text, text, text, text),
  agent_gateway.status(text, text),
  agent_gateway.reconcile(text, text, text) FROM PUBLIC;
GRANT USAGE ON SCHEMA agent_gateway TO n8n_agent_gateway;
GRANT EXECUTE ON FUNCTION agent_gateway.accept(text, text, text, text),
  agent_gateway.settle(text, text, text, text, text),
  agent_gateway.status(text, text) TO n8n_agent_gateway;
