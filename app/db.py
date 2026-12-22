"""
Database layer – PostgreSQL integration (Task 5).

Responsibilities:
  * Store every user request received by the agent          -> agent_requests
  * Store each tool execution step (agent execution history)-> agent_executions
  * Store final task results                                 -> task_results
  * Provide save_note / read_note tools                      -> notes

Connections use the limited-privilege role `agentic_app` created by
database/init_db.sh (no DDL rights – least privilege).
"""

from __future__ import annotations

import json
from typing import Any

import psycopg

from config import Config


class Database:
    def __init__(self) -> None:
        self._dsn = (
            f"host={Config.PG_HOST} port={Config.PG_PORT} dbname={Config.PG_DB} "
            f"user={Config.PG_USER} password={Config.PG_PASSWORD}"
        )

    def connect(self) -> psycopg.Connection:
        return psycopg.connect(self._dsn, connect_timeout=5)

    # ------------------------------------------------------------------ #
    # Requests
    # ------------------------------------------------------------------ #
    def save_request(self, session_id: str, instruction: str, status: str,
                     final_response: str, llm_used: bool) -> int:
        with self.connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO agent_requests (session_id, instruction, status, final_response, llm_used)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (session_id, instruction, status, final_response, llm_used),
            )
            row = cur.fetchone()
            conn.commit()
            return int(row[0])

    def update_request(self, request_id: int, status: str, final_response: str) -> None:
        with self.connect() as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE agent_requests SET status = %s, final_response = %s WHERE id = %s",
                (status, final_response, request_id),
            )
            conn.commit()

    # ------------------------------------------------------------------ #
    # Execution history (one row per tool call)
    # ------------------------------------------------------------------ #
    def save_execution(self, request_id: int, step_no: int, tool_name: str,
                       tool_args: dict[str, Any], tool_result: str, status: str) -> None:
        with self.connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO agent_executions (request_id, step_no, tool_name, tool_args, tool_result, status)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (request_id, step_no, tool_name, json.dumps(tool_args), tool_result, status),
            )
            conn.commit()

    # ------------------------------------------------------------------ #
    # Task results
    # ------------------------------------------------------------------ #
    def save_task_result(self, request_id: int, task_label: str, result: str) -> None:
        with self.connect() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO task_results (request_id, task_label, result) VALUES (%s, %s, %s)",
                (request_id, task_label, result),
            )
            conn.commit()

    # ------------------------------------------------------------------ #
    # Notes (used by save_note / read_note agent tools)
    # ------------------------------------------------------------------ #
    def save_note(self, key: str, content: str) -> None:
        with self.connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO notes (note_key, content) VALUES (%s, %s)
                ON CONFLICT (note_key) DO UPDATE SET content = EXCLUDED.content,
                                                     updated_at = now()
                """,
                (key, content),
            )
            conn.commit()

    def read_note(self, key: str) -> str | None:
        with self.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT content FROM notes WHERE note_key = %s", (key,))
            row = cur.fetchone()
            return row[0] if row else None

    # ------------------------------------------------------------------ #
    # History reads for the web interface
    # ------------------------------------------------------------------ #
    def get_history(self, limit: int = 25) -> list[dict[str, Any]]:
        with self.connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, session_id, instruction, status, final_response, llm_used, created_at
                FROM agent_requests ORDER BY id DESC LIMIT %s
                """,
                (limit,),
            )
            cols = [d.name for d in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
            for r in rows:
                r["created_at"] = r["created_at"].isoformat() if r["created_at"] else None
            return rows

    def get_executions(self, request_id: int) -> list[dict[str, Any]]:
        with self.connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT step_no, tool_name, tool_args, tool_result, status, created_at
                FROM agent_executions WHERE request_id = %s ORDER BY step_no
                """,
                (request_id,),
            )
            cols = [d.name for d in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
            for r in rows:
                r["created_at"] = r["created_at"].isoformat() if r["created_at"] else None
            return rows

    def get_notes(self, limit: int = 50) -> list[dict[str, Any]]:
        with self.connect() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT note_key, content, updated_at FROM notes ORDER BY updated_at DESC LIMIT %s",
                (limit,),
            )
            cols = [d.name for d in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
            for r in rows:
                r["updated_at"] = r["updated_at"].isoformat() if r["updated_at"] else None
            return rows

    def ping(self) -> bool:
        try:
            with self.connect() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1")
                    cur.fetchone()
            return True
        except Exception:
            return False
