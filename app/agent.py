"""
Agentic AI core (Task 4).

The agent receives a natural-language instruction and executes it as a
*sequence of tool calls* (plan -> act -> observe -> repeat), then returns
a final answer.  Every step is recorded in PostgreSQL for the execution
history.

Two planning back-ends:
  1. LLM function calling   – when LLM_API_KEY is configured
  2. Offline rule planner   – deterministic fallback (works with no
                              internet / no API key, ideal for labs)
"""

from __future__ import annotations

import traceback
from typing import Any

from config import Config
from db import Database
from llm import LLMClient, LLMUnavailable
from tools import TOOL_SCHEMAS, make_note_tools, offline_plan


class Agent:
    def __init__(self, db: Database | None = None, llm: LLMClient | None = None) -> None:
        self.db = db
        self.llm = llm or LLMClient()
        self.tools: dict[str, Any] = {
            "calculate": None,          # placeholders, filled below
            "current_datetime": None,
            "text_statistics": None,
            "unit_convert": None,
        }
        self._bind_tools()

    # ------------------------------------------------------------------ #
    def _bind_tools(self) -> None:
        from tools import (  # imported here so tests can monkey-patch
            tool_calculate,
            tool_current_datetime,
            tool_text_statistics,
            tool_unit_convert,
        )

        self.tools["calculate"] = tool_calculate
        self.tools["current_datetime"] = tool_current_datetime
        self.tools["text_statistics"] = tool_text_statistics
        self.tools["unit_convert"] = tool_unit_convert

        if self.db is not None:
            self.tools.update(make_note_tools(self.db))

    # ------------------------------------------------------------------ #
    def _run_tool(self, name: str, args: dict[str, Any]) -> tuple[str, str]:
        """Execute one tool call.  Returns (result_text, status)."""
        fn = self.tools.get(name)
        if fn is None:
            return f"Unknown tool: {name}", "error"
        try:
            return str(fn(**args)), "ok"
        except TypeError as exc:
            return f"Invalid arguments for {name}: {exc}", "error"
        except Exception as exc:  # tool-level failure must not crash the agent
            return f"Tool error: {exc}", "error"

    # ------------------------------------------------------------------ #
    # Planning with LLM (function calling loop)
    # ------------------------------------------------------------------ #
    def _plan_llm(self, instruction: str, request_id: int | None) -> tuple[list[dict], bool]:
        """Multi-step tool selection via the LLM.  Returns (steps, used)."""
        messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": (
                    "You are an AI agent running on a Linux server. "
                    "Use the provided tools to fulfil the user's instruction. "
                    "Call tools step by step; when done, reply with a short final answer."
                ),
            },
            {"role": "user", "content": instruction},
        ]
        steps: list[dict] = []
        for _ in range(Config.AGENT_MAX_STEPS):
            try:
                msg = self.llm.chat(messages, tools=TOOL_SCHEMAS)
            except LLMUnavailable:
                break  # fall back to offline planner for remaining work

            tool_calls = msg.get("tool_calls") or []
            if not tool_calls:
                break

            messages.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": tool_calls})
            for tc in tool_calls:
                fn = tc.get("function", {})
                name = fn.get("name", "")
                try:
                    args = json_loads(fn.get("arguments", "{}"))
                except Exception:
                    args = {}
                result, status = self._run_tool(name, args)
                steps.append({"tool": name, "args": args, "result": result, "status": status})
                if request_id is not None and self.db is not None:
                    self.db.save_execution(request_id, len(steps), name, args, result, status)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.get("id", ""),
                    "name": name,
                    "content": result,
                })
        return steps, True

    # ------------------------------------------------------------------ #
    # Planning offline (rule-based)
    # ------------------------------------------------------------------ #
    def _plan_offline(self, instruction: str, request_id: int | None) -> list[dict]:
        steps: list[dict] = []
        for i, step in enumerate(offline_plan(instruction), start=1):
            result, status = self._run_tool(step["tool"], step["args"])
            steps.append({"tool": step["tool"], "args": step["args"], "result": result, "status": status})
            if request_id is not None and self.db is not None:
                self.db.save_execution(request_id, i, step["tool"], step["args"], result, status)
        return steps

    # ------------------------------------------------------------------ #
    def run(self, instruction: str, session_id: str = "anonymous") -> dict[str, Any]:
        """Execute an instruction end-to-end and persist the history."""
        request_id: int | None = None
        if self.db is not None:
            request_id = self.db.save_request(session_id, instruction, "running", "", self.llm.available)

        llm_used = False
        steps: list[dict] = []
        try:
            if self.llm.available:
                steps, llm_used = self._plan_llm(instruction, request_id)
                if not steps:  # LLM gave no tool calls -> offline planner
                    steps = self._plan_offline(instruction, request_id)
                    llm_used = False
            else:
                steps = self._plan_offline(instruction, request_id)

            final = self._final_answer(instruction, steps, llm_used)
            status = "completed" if steps else "completed_no_tools"
        except Exception:
            final = "Agent failed while executing the instruction."
            status = "error"
            if request_id is not None and self.db is not None:
                self.db.save_execution(request_id, 0, "__error__", {}, traceback.format_exc()[-1500:], "error")

        if request_id is not None and self.db is not None:
            self.db.update_request(request_id, status, final)
            for s in steps:
                if s["status"] == "ok":
                    self.db.save_task_result(request_id, s["tool"], s["result"])

        return {
            "instruction": instruction,
            "final_response": final,
            "status": status,
            "llm_used": llm_used,
            "steps": steps,
            "request_id": request_id,
        }

    # ------------------------------------------------------------------ #
    @staticmethod
    def _final_answer(instruction: str, steps: list[dict], llm_used: bool) -> str:
        if not steps:
            return (
                "I could not map this instruction to any available tool. "
                "Try examples such as: 'Calculate 15*37+4, then save the result as math_result'."
            )
        lines = [f"Executed {len(steps)} tool step(s):"]
        for i, s in enumerate(steps, 1):
            mark = "OK" if s["status"] == "ok" else "ERROR"
            lines.append(f"{i}. [{mark}] {s['tool']}({fmt_args(s['args'])}) -> {s['result']}")
        mode = "LLM function calling" if llm_used else "offline rule planner"
        lines.append(f"(planner: {mode})")
        return "\n".join(lines)


# --------------------------------------------------------------------------- #
def json_loads(s: str) -> Any:
    import json
    return json.loads(s)


def fmt_args(args: dict[str, Any]) -> str:
    return ", ".join(f"{k}={v!r}" for k, v in args.items())
