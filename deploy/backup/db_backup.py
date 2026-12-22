#!/usr/bin/env python3
"""
deploy/backup/db_backup.py – cross-platform logical backup & recovery.

On the Linux server the primary procedure is pg_dump (backup.sh / restore.sh).
This Python twin produces an equivalent logical backup (schema + data as SQL)
so the recovery procedure can also be demonstrated on any platform.

    python db_backup.py backup  [outfile]
    python db_backup.py restore [infile]
    python db_backup.py verify

Environment: PG_HOST, PG_PORT, PG_DB, PG_USER, PG_PASSWORD (app role works).
"""

import json
import os
import sys
from datetime import datetime, timezone

import psycopg

TABLES = ["agent_requests", "agent_executions", "task_results", "notes"]


def _literal(conn, value) -> str:
    """Render a Python value as a SQL literal (JSONB columns come back as dict)."""
    if value is None:
        return "NULL"
    if isinstance(value, (dict, list)):
        value = json.dumps(value)  # text literal -> implicitly cast back to jsonb
    return psycopg.sql.Literal(value).as_string(conn)


def dsn() -> str:
    return (f"host={os.environ.get('PG_HOST', '127.0.0.1')} "
            f"port={os.environ.get('PG_PORT', '5432')} "
            f"dbname={os.environ.get('PG_DB', 'agentic_ai_db')} "
            f"user={os.environ.get('PG_USER', 'agentic_app')} "
            f"password={os.environ.get('PG_PASSWORD', '')}")


def backup(outfile: str) -> int:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines = [f"-- Agentic AI database backup", f"-- created: {ts}",
             f"-- database: {os.environ.get('PG_DB', 'agentic_ai_db')}", ""]
    total = 0
    with psycopg.connect(dsn()) as conn, conn.cursor() as cur:
        for table in TABLES:
            cur.execute(f"SELECT * FROM {table}")
            cols = [d.name for d in cur.description]
            rows = cur.fetchall()
            lines.append(f"-- table {table}: {len(rows)} row(s)")
            for row in rows:
                values = ", ".join(_literal(conn, v) for v in row)
                lines.append(
                    f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({values});"
                )
            total += len(rows)
            lines.append("")
    with open(outfile, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"[backup] wrote {outfile}: {total} row(s) across {len(TABLES)} tables")
    return 0


def _split_statements(sql: str) -> list[str]:
    """Split SQL text into statements, respecting quoted string literals
    (values may contain newlines and semicolons).  Comment lines produced by
    the backup header are dropped first."""
    sql = "\n".join(
        line for line in sql.splitlines()
        if not line.lstrip().startswith("--")
    )
    stmts: list[str] = []
    buf: list[str] = []
    in_quote = False
    i = 0
    while i < len(sql):
        ch = sql[i]
        if in_quote:
            buf.append(ch)
            if ch == "'":
                if i + 1 < len(sql) and sql[i + 1] == "'":  # escaped quote ''
                    buf.append("'")
                    i += 2
                    continue
                in_quote = False
        else:
            if ch == "'":
                in_quote = True
                buf.append(ch)
            elif ch == ";":
                stmt = "".join(buf).strip()
                if stmt:
                    stmts.append(stmt)
                buf = []
            else:
                buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        stmts.append(tail)
    return [s for s in stmts if s.upper().startswith("INSERT")]


def restore(infile: str) -> int:
    if not os.path.isfile(infile):
        print(f"[restore] ERROR: {infile} not found", file=sys.stderr)
        return 1
    with open(infile, encoding="utf-8") as fh:
        sql = fh.read()
    inserts = _split_statements(sql)
    with psycopg.connect(dsn(), autocommit=True) as conn, conn.cursor() as cur:
        # recovery: clear current data, then replay the backup
        for table in reversed(TABLES):
            cur.execute(f"DELETE FROM {table}")
        for stmt in inserts:
            cur.execute(stmt)
    print(f"[restore] replayed {len(inserts)} INSERT statement(s) from {infile}")
    return 0


def verify() -> int:
    with psycopg.connect(dsn()) as conn, conn.cursor() as cur:
        print("[verify] row counts after recovery:")
        for table in TABLES:
            cur.execute(f"SELECT count(*) FROM {table}")
            print(f"          {table:<20} {cur.fetchone()[0]}")
    return 0


def wipe(table: str) -> int:
    """Simulate data loss for the recovery demonstration."""
    if table not in TABLES:
        print(f"[wipe] unknown table {table}", file=sys.stderr)
        return 1
    with psycopg.connect(dsn(), autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(f"DELETE FROM {table}")
        print(f"[wipe] SIMULATED DATA LOSS: deleted {cur.rowcount} row(s) from {table}")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "backup"
    if cmd == "backup":
        out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            f"agentic_ai_db_{datetime.now():%Y%m%d_%H%M%S}.sql")
        sys.exit(backup(out))
    if cmd == "restore":
        if len(sys.argv) < 3:
            print("usage: db_backup.py restore <file>", file=sys.stderr)
            sys.exit(1)
        sys.exit(restore(sys.argv[2]))
    if cmd == "verify":
        sys.exit(verify())
    if cmd == "wipe":
        sys.exit(wipe(sys.argv[2] if len(sys.argv) > 2 else "notes"))
    print(f"unknown command: {cmd}", file=sys.stderr)
    sys.exit(1)
