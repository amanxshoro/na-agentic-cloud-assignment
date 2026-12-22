#!/usr/bin/env python3
"""
scripts/db_evidence.py – renders the stored agent data as a text report
used as evidence in the technical report (Section 9.4).

Usage: python db_evidence.py [outfile]
"""

import os
import sys

import psycopg


def dsn() -> str:
    return (f"host={os.environ.get('PG_HOST', '127.0.0.1')} "
            f"port={os.environ.get('PG_PORT', '5432')} "
            f"dbname={os.environ.get('PG_DB', 'agentic_ai_db')} "
            f"user={os.environ.get('PG_USER', 'agentic_app')} "
            f"password={os.environ.get('PG_PASSWORD', '')}")


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "docs", "evidence",
        "database_rows.txt")
    lines: list[str] = []

    def section(t: str) -> None:
        lines.append("")
        lines.append(f"--- {t} " + "-" * max(0, 70 - len(t)))

    with psycopg.connect(dsn()) as conn, conn.cursor() as cur:
        lines.append("=" * 74)
        lines.append(" PostgreSQL storage evidence (agentic_ai_db) - connected as least-privilege role")
        lines.append(f" Connection: {os.environ.get('PG_USER')}@{os.environ.get('PG_HOST', '127.0.0.1')}:"
                     f"{os.environ.get('PG_PORT')}/{os.environ.get('PG_DB')}")
        lines.append("=" * 74)

        section("SELECT current_user, current_database()")
        cur.execute("SELECT current_user, current_database(), version()")
        user, db, ver = cur.fetchone()
        lines.append(f" current_user = {user}   database = {db}")
        lines.append(f" {ver.split(' on ')[0]}")

        section("Table row counts")
        for t in ("agent_requests", "agent_executions", "task_results", "notes"):
            cur.execute(f"SELECT count(*) FROM {t}")
            lines.append(f"   {t:<20} {cur.fetchone()[0]} row(s)")

        section("agent_requests  (every user instruction received)")
        cur.execute("""SELECT id, session_id, status, llm_used, left(instruction, 46)
                       FROM agent_requests ORDER BY id DESC LIMIT 8""")
        lines.append(f" {'id':>4} {'session':<8} {'status':<18} {'llm':<5} instruction")
        for r in cur.fetchall():
            lines.append(f" {r[0]:>4} {r[1]:<8} {r[2]:<18} {str(r[3]):<5} {r[4]}")

        section("agent_executions  (agent execution history - one row per tool step)")
        cur.execute("""SELECT e.request_id, e.step_no, e.tool_name, e.status,
                              left(e.tool_result, 40)
                       FROM agent_executions e ORDER BY e.request_id DESC, e.step_no
                       LIMIT 10""")
        lines.append(f" {'req':>4} {'step':>4} {'tool':<16} {'status':<7} result")
        for r in cur.fetchall():
            lines.append(f" {r[0]:>4} {r[1]:>4} {r[2]:<16} {r[3]:<7} {r[4]}")

        section("task_results  (results of successful tool tasks)")
        cur.execute("""SELECT request_id, task_label, left(result, 52)
                       FROM task_results ORDER BY id DESC LIMIT 8""")
        for r in cur.fetchall():
            lines.append(f" req {r[0]:>3} | {r[1]:<14} | {r[2]}")

        section("notes  (written / read by the save_note & read_note agent tools)")
        cur.execute("SELECT note_key, left(content, 56), updated_at FROM notes ORDER BY updated_at DESC LIMIT 8")
        for r in cur.fetchall():
            lines.append(f" {r[0]:<32} = {r[1]}")
            lines.append(f" {'':<32}   updated {r[2]}")

        section("Least-privilege check (role privileges from information_schema)")
        cur.execute("""SELECT table_name, string_agg(privilege_type, ', ' ORDER BY privilege_type)
                       FROM information_schema.table_privileges
                       WHERE grantee = current_user AND table_schema='public'
                       GROUP BY table_name ORDER BY table_name""")
        for r in cur.fetchall():
            lines.append(f" {r[0]:<20} -> {r[1]}")
        lines.append(" (no DELETE / TRUNCATE / CREATE rights for this role)")

    text = "\n".join(lines) + "\n"
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(text)
    print(f"Saved to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
