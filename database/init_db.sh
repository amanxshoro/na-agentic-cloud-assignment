#!/usr/bin/env bash
# ============================================================================
# database/init_db.sh  –  Task 5: Database and Storage Integration
#
# Creates:
#   * database  agentic_ai_db
#   * tables    agent_requests, agent_executions, task_results, notes
#   * role      agentic_app  (least-privilege application account)
#
# Run as the postgres OS user (or any superuser):
#   sudo -u postgres ./init_db.sh
# The application password is read from $PG_APP_PASSWORD so that no
# credential is ever stored in the source code.
# ============================================================================
set -euo pipefail

DB_NAME="${PG_DB:-agentic_ai_db}"
APP_USER="${PG_USER:-agentic_app}"
APP_PASSWORD="${PG_APP_PASSWORD:-}"

if [[ -z "$APP_PASSWORD" ]]; then
  echo "[init_db] ERROR: set PG_APP_PASSWORD first, e.g."
  echo "  export PG_APP_PASSWORD=\$(openssl rand -hex 16)"
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "[init_db] Creating database ${DB_NAME} (if missing)..."
psql -v ON_ERROR_STOP=1 -tc "SELECT 1 FROM pg_database WHERE datname='${DB_NAME}'" | grep -q 1 \
  || psql -v ON_ERROR_STOP=1 -c "CREATE DATABASE ${DB_NAME};"

echo "[init_db] Applying schema..."
psql -v ON_ERROR_STOP=1 -d "$DB_NAME" -f "${SCRIPT_DIR}/schema.sql"

echo "[init_db] Creating limited-privilege role ${APP_USER}..."
psql -v ON_ERROR_STOP=1 -v db="$DB_NAME" -v app_user="$APP_USER" -v app_pass="$APP_PASSWORD" <<'SQL'
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = :'app_user') THEN
    EXECUTE format('CREATE ROLE %I LOGIN PASSWORD %L', :'app_user', :'app_pass');
  END IF;
END
$$;

-- Least privilege: connect + DML on application tables only.
-- No CREATE, no DROP, no superuser, no replication.
GRANT CONNECT ON DATABASE :"db" TO :"app_user";
SQL

psql -v ON_ERROR_STOP=1 -d "$DB_NAME" -v app_user="$APP_USER" <<'SQL'
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO :"app_user";
GRANT SELECT, INSERT, UPDATE ON
    agent_requests, agent_executions, task_results, notes
    TO :"app_user";
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE ON TABLES TO :"app_user";
-- notes needs DELETE?  Not required by the assignment – intentionally omitted.
SQL

echo "[init_db] Done.  Application role: ${APP_USER} @ ${DB_NAME}"
echo "[init_db] Verify grants:"
psql -d "$DB_NAME" -c "\du ${APP_USER}"
