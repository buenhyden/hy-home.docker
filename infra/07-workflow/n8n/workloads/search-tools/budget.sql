-- Firecrawl cloud budget for the n8n search tools (D-N8N, SPEC-0276 TSK-0046;
-- search-provider-policy 1.1.0 ledger rules). One ledger in the n8n database,
-- applied after the n8n 3.4.4 upgrade (W3), like research-mail/ledger.sql.
-- n8n's share is its own allocation (150 credits), never the account cap or
-- the agent host leases. Several n8n workers may reserve at the same time: the
-- period row lock serializes them, so the last unit goes to one caller only.
-- Never stores the query, a URL or a secret: only the payload's SHA-256.

CREATE SCHEMA IF NOT EXISTS search_budget;

-- One row per provider billing period. The owner inserts it from the
-- provider's real billing cycle (never local midnight), with limit_units no
-- larger than the verified remaining free balance. No current row: NOT_READY.
CREATE TABLE IF NOT EXISTS search_budget.period (
  account text NOT NULL,
  period_start timestamptz NOT NULL,
  period_end timestamptz NOT NULL,
  unit text NOT NULL,
  policy_version text NOT NULL,
  limit_units integer NOT NULL CHECK (limit_units >= 0),
  exhausted boolean NOT NULL DEFAULT false,
  PRIMARY KEY (account, period_start),
  CHECK (period_end > period_start)
);

CREATE TABLE IF NOT EXISTS search_budget.reservation (
  request_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  account text NOT NULL,
  period_start timestamptz NOT NULL,
  consumer text NOT NULL,
  operation text NOT NULL CHECK (operation IN ('search', 'scrape', 'map')),
  operation_hash text NOT NULL CHECK (operation_hash ~ '^[0-9a-f]{64}$'),
  units integer NOT NULL CHECK (units > 0),
  state text NOT NULL DEFAULT 'RESERVED'
    CHECK (state IN ('RESERVED', 'CONFIRMED', 'UNKNOWN', 'RELEASED')),
  created_at timestamptz NOT NULL DEFAULT now(),
  settled_at timestamptz,
  FOREIGN KEY (account, period_start) REFERENCES search_budget.period
);

-- Reserve p_units of p_consumer's share before the call. Returns RESERVED with
-- a request_id, REFUSED (share, period limit or exhausted) or NOT_READY (no
-- current period). The share is the smaller of the caller's policy share and
-- the owner's period limit. RESERVED, CONFIRMED and UNKNOWN all count.
CREATE OR REPLACE FUNCTION search_budget.reserve(
  p_account text, p_consumer text, p_share integer,
  p_operation text, p_payload text, p_units integer
) RETURNS TABLE (state text, request_id uuid, units integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, search_budget AS $$
DECLARE
  p search_budget.period;
  used bigint;
BEGIN
  SELECT * INTO p FROM search_budget.period x
   WHERE x.account = p_account AND x.period_start <= now() AND now() < x.period_end
   FOR UPDATE;
  IF NOT FOUND THEN
    RETURN QUERY SELECT 'NOT_READY'::text, NULL::uuid, p_units; RETURN;
  END IF;
  -- Counted after the lock, in a new statement, so a competitor's committed
  -- reservation is seen.
  SELECT COALESCE(sum(r.units), 0) INTO used FROM search_budget.reservation r
   WHERE r.account = p_account AND r.period_start = p.period_start
     AND r.consumer = p_consumer AND r.state <> 'RELEASED';
  IF p.exhausted OR p_units IS NULL OR p_units < 1
     OR used + p_units > LEAST(p.limit_units, p_share) THEN
    RETURN QUERY SELECT 'REFUSED'::text, NULL::uuid, p_units; RETURN;
  END IF;
  RETURN QUERY
  INSERT INTO search_budget.reservation AS r
    (account, period_start, consumer, operation, operation_hash, units)
  VALUES (p_account, p.period_start, p_consumer, p_operation,
          encode(sha256(convert_to(p_payload, 'UTF8')), 'hex'), p_units)
  RETURNING r.state, r.request_id, r.units;
END
$$;

-- The provider answered and may have billed it. An UNKNOWN may be confirmed
-- by the owner's reconciliation; a RELEASED one stays released.
CREATE OR REPLACE FUNCTION search_budget.confirm(p_request uuid)
RETURNS text
LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog, search_budget AS $$
  UPDATE search_budget.reservation r SET state = 'CONFIRMED', settled_at = now()
   WHERE r.request_id = p_request AND r.state IN ('RESERVED', 'UNKNOWN');
  SELECT r.state FROM search_budget.reservation r WHERE r.request_id = p_request;
$$;

-- Refund a request that was provably not billed. Only RESERVED is released;
-- UNKNOWN and CONFIRMED stay spent. p_exhausted (a 402) stops the period.
CREATE OR REPLACE FUNCTION search_budget.release(p_request uuid, p_exhausted boolean)
RETURNS text
LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog, search_budget AS $$
  UPDATE search_budget.period x SET exhausted = true
    FROM search_budget.reservation r
   WHERE p_exhausted AND r.request_id = p_request
     AND x.account = r.account AND x.period_start = r.period_start;
  UPDATE search_budget.reservation r SET state = 'RELEASED', settled_at = now()
   WHERE r.request_id = p_request AND r.state = 'RESERVED';
  SELECT r.state FROM search_budget.reservation r WHERE r.request_id = p_request;
$$;

-- Sent or billed state unknown: keep it counted. Never released automatically.
CREATE OR REPLACE FUNCTION search_budget.mark_unknown(p_request uuid)
RETURNS text
LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog, search_budget AS $$
  UPDATE search_budget.reservation r SET state = 'UNKNOWN', settled_at = now()
   WHERE r.request_id = p_request AND r.state = 'RESERVED';
  SELECT r.state FROM search_budget.reservation r WHERE r.request_id = p_request;
$$;

-- Nobody uses the tables directly. At apply time the owner grants USAGE on the
-- schema and EXECUTE on these four functions to the role of the n8n Postgres
-- credential hyhome-n8n-search-budget only; period rows are written by the owner.
REVOKE ALL ON ALL TABLES IN SCHEMA search_budget FROM PUBLIC;
REVOKE ALL ON SCHEMA search_budget FROM PUBLIC;
REVOKE ALL ON FUNCTION search_budget.reserve(text, text, integer, text, text, integer),
  search_budget.confirm(uuid),
  search_budget.release(uuid, boolean),
  search_budget.mark_unknown(uuid) FROM PUBLIC;
