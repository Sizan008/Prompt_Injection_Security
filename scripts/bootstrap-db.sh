#!/bin/sh
set -eu
psql -X -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
BEGIN;
SELECT pg_advisory_xact_lock(7313001);
\getenv app_password APP_PASSWORD
SELECT 'CREATE ROLE research_app LOGIN'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'research_app')
\gexec
ALTER ROLE research_app PASSWORD :'app_password';
\i /project-sql/03_workspace.sql
\i /project-sql/05_policies.sql
\i /project-sql/06_trials.sql
\i /project-sql/07_analysis.sql
\i /project-sql/07_overhead.sql
COMMIT;
SQL
