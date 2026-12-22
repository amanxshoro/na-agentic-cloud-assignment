#!/usr/bin/env bash
# ============================================================================
# deploy/backup/restore.sh  –  Task 6: recovery procedure
#
#   sudo ./restore.sh /var/backups/agentic-ai/db_20261222_120000.dump [dbname]
# ============================================================================
set -euo pipefail

DUMP_FILE="${1:?Usage: restore.sh <dumpfile> [dbname]}"
DB_NAME="${2:-${PG_DB:-agentic_ai_db}}"

if [[ ! -f "$DUMP_FILE" ]]; then
  echo "[restore] ERROR: file not found: $DUMP_FILE"
  exit 1
fi

echo "[restore] Terminating connections to ${DB_NAME}..."
sudo -u postgres psql -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity
                          WHERE datname='${DB_NAME}' AND pid <> pg_backend_pid();" || true

echo "[restore] Dropping & recreating database ${DB_NAME}..."
sudo -u postgres psql -c "DROP DATABASE IF EXISTS ${DB_NAME};"
sudo -u postgres psql -c "CREATE DATABASE ${DB_NAME};"

echo "[restore] Restoring from ${DUMP_FILE}..."
sudo -u postgres pg_restore -d "$DB_NAME" "$DUMP_FILE"

echo "[restore] Re-granting privileges to application role..."
sudo -u postgres psql -d "$DB_NAME" -c \
  "GRANT SELECT, INSERT, UPDATE ON agent_requests, agent_executions, task_results, notes TO agentic_app;
   GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO agentic_app;"

echo "[restore] Row counts after recovery:"
sudo -u postgres psql -d "$DB_NAME" -c \
  "SELECT (SELECT count(*) FROM agent_requests) AS requests,
          (SELECT count(*) FROM agent_executions) AS executions,
          (SELECT count(*) FROM task_results) AS results,
          (SELECT count(*) FROM notes) AS notes;"

echo "[restore] Recovery complete."
