-- D-AGENT T04: atomic idempotency claims for the agent -> n8n gateway (hyhAgentGateway1).
-- Owner-run in the n8n database on mng-pg, idempotent. The role's password is set
-- separately by the owner (ALTER ROLE ... PASSWORD from a secret file, never here).
-- Retention: claims older than 7 days carry no meaning (agents reuse a key only for a
-- retry within one request); the owner prunes them with
--   DELETE FROM agent_gateway.requests WHERE created_at < now() - interval '7 days';
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'n8n_agent_gateway') THEN
        CREATE ROLE n8n_agent_gateway LOGIN NOINHERIT CONNECTION LIMIT 5;
    END IF;
END
$$;
CREATE SCHEMA IF NOT EXISTS agent_gateway AUTHORIZATION postgres;
CREATE TABLE IF NOT EXISTS agent_gateway.requests (
    consumer   text        NOT NULL CHECK (consumer IN ('claude-a', 'claude-b', 'codex-a', 'codex-b')),
    idem_key   text        NOT NULL CHECK (length(idem_key) BETWEEN 8 AND 160),
    op         text        NOT NULL CHECK (op IN ('search', 'search_and_collect')),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (consumer, idem_key)
);
REVOKE ALL ON SCHEMA agent_gateway FROM PUBLIC;
REVOKE ALL ON agent_gateway.requests FROM PUBLIC;
GRANT USAGE ON SCHEMA agent_gateway TO n8n_agent_gateway;
GRANT SELECT, INSERT ON agent_gateway.requests TO n8n_agent_gateway;
