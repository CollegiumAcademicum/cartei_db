-- Run via db-init.sh, not directly — needs AG_ABFRAGE_PASSWORD set in env.

DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'ag_abfrage_svc') THEN
        CREATE ROLE ag_abfrage_svc LOGIN;
    END IF;
END $$;

GRANT CONNECT ON DATABASE cartei TO ag_abfrage_svc;
GRANT USAGE ON SCHEMA public TO ag_abfrage_svc;
GRANT SELECT, INSERT, UPDATE ON ag_abfrage, ag_abfrage_result, ag_abfrage_health TO ag_abfrage_svc;
GRANT USAGE, SELECT ON SEQUENCE ag_abfrage_id_seq, ag_abfrage_result_id_seq, ag_abfrage_health_id_seq TO ag_abfrage_svc;

-- Never grant direct entity_history access: audit_history() is SECURITY DEFINER
-- and writes history on UPDATE/DELETE without giving this role read or forgery rights.
REVOKE ALL ON entity_history FROM ag_abfrage_svc;

-- Only expose the tenant FK target column; no financial/personal data
GRANT SELECT (id, intranet_username, intranet_uuid) ON tenant TO ag_abfrage_svc;
