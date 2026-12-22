#!/usr/bin/env bash
# ============================================================================
# deploy/backup/backup.sh  –  Task 6: backup & recovery procedures
#
# Backs up:
#   * PostgreSQL database  -> pg_dump custom format
#   * application directory -> tar.gz
# into /var/backups/agentic-ai/ with 7-day retention.
#
#   sudo ./backup.sh              # create backup
#   sudo ./restore.sh <dumpfile>  # recover (see restore.sh)
# ============================================================================
set -euo pipefail

BACKUP_DIR="/var/backups/agentic-ai"
RETENTION_DAYS="${RETENTION_DAYS:-7}"
DB_NAME="${PG_DB:-agentic_ai_db}"
STAMP="$(date +%Y%m%d_%H%M%S)"
APP_DIR="/opt/agentic-ai"

mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"

echo "[backup] Dumping database ${DB_NAME}..."
sudo -u postgres pg_dump -Fc "$DB_NAME" > "${BACKUP_DIR}/db_${STAMP}.dump"

echo "[backup] Archiving application directory..."
tar --exclude='venv' --exclude='__pycache__' --exclude='.env.bak' \
    -czf "${BACKUP_DIR}/app_${STAMP}.tar.gz" "$APP_DIR" 2>/dev/null || true

echo "[backup] Rotating backups older than ${RETENTION_DAYS} days..."
find "$BACKUP_DIR" -type f -mtime +"$RETENTION_DAYS" -delete

echo "[backup] Completed. Contents:"
ls -lh "$BACKUP_DIR" | tail -n +2

echo "[backup] Verify dump integrity:"
pg_restore --list "${BACKUP_DIR}/db_${STAMP}.dump" > /dev/null && echo "  dump OK"
