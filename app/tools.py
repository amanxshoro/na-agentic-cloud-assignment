"""
Tool registry for the Agentic AI system.

Each tool is a small, well-defined function the agent can call while
executing a user instruction.  Every tool exposes:
  * name / description  -> shown to the LLM for tool selection
  * parameters (JSON schema) -> used for OpenAI-style function calling
  * handler(**kwargs) -> executes the tool

The agent performs *at least two* tool calls per complex instruction,
demonstrating multi-step agentic behaviour.
"""

from __future__ import annotations

import ast
import operator as op
import re
from datetime import datetime, timezone
from typing import Any, Callable

# ---------------------------------------------------------------------------
# Safe calculator (no eval() on user input – restricted AST walker)
# ---------------------------------------------------------------------------
_SAFE_OPS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.FloorDiv: op.floordiv,
    ast.Mod: op.mod,
    ast.Pow: op.pow,
    ast.USub: op.neg,
    ast.UAdd: op.pos,
}


def _safe_eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_safe_eval(node.left), _safe_eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_safe_eval(node.operand))
    raise ValueError("Unsupported expression element")


def tool_calculate(expression: str) -> str:
    """Evaluate an arithmetic expression safely."""
    tree = ast.parse(expression, mode="eval")
    result = _safe_eval(tree.body)
    if isinstance(result, float) and result.is_integer():
        result = int(result)
    return str(result)


# ---------------------------------------------------------------------------
# Date / time
# ---------------------------------------------------------------------------
def tool_current_datetime(timezone_name: str = "UTC") -> str:
    """Return the current date and time (server time)."""
    now = datetime.now(timezone.utc)
    return now.strftime(f"%Y-%m-%d %H:%M:%S {timezone_name} (%A)")


# ---------------------------------------------------------------------------
# Text statistics
# ---------------------------------------------------------------------------
def tool_text_statistics(text: str) -> str:
    """Count characters, words, lines and unique words in the given text."""
    words = text.split()
    return (
        f"characters={len(text)}, words={len(words)}, "
        f"unique_words={len(set(w.lower() for w in words))}, "
        f"lines={text.count(chr(10)) + 1}"
    )


# ---------------------------------------------------------------------------
# Unit conversion (length)
# ---------------------------------------------------------------------------
_LENGTH_IN_METERS = {
    "mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0,
    "inch": 0.0254, "ft": 0.3048, "yard": 0.9144, "mile": 1609.344,
}


def _norm_unit(unit: str) -> str:
    """Normalise a unit name (accepts plurals: miles -> mile, feet -> ft? no)."""
    u = unit.lower().strip()
    if u in _LENGTH_IN_METERS:
        return u
    if u.endswith("s") and u[:-1] in _LENGTH_IN_METERS:
        return u[:-1]
    return u


def tool_unit_convert(value: float, unit_from: str, unit_to: str) -> str:
    """Convert a length between units (mm, cm, m, km, inch, ft, yard, mile)."""
    f = _norm_unit(unit_from)
    t = _norm_unit(unit_to)
    if f not in _LENGTH_IN_METERS or t not in _LENGTH_IN_METERS:
        raise ValueError(f"Unsupported unit. Choose from: {', '.join(_LENGTH_IN_METERS)}")
    meters = value * _LENGTH_IN_METERS[f]
    result = meters / _LENGTH_IN_METERS[t]
    return f"{value} {f} = {round(result, 6)} {t}"


# ---------------------------------------------------------------------------
# Database-backed tools (defined later – injected by the application)
# ---------------------------------------------------------------------------
def make_note_tools(db) -> dict[str, Callable[..., str]]:
    """Create save_note / read_note tools bound to the database layer."""

    def tool_save_note(note_key: str, content: str) -> str:
        """Persist a short note into PostgreSQL so it can be read later."""
        db.save_note(note_key, content)
        return f"Note '{note_key}' saved to database."

    def tool_read_note(note_key: str) -> str:
        """Read a previously saved note from PostgreSQL."""
        content = db.read_note(note_key)
        if content is None:
            return f"No note found with key '{note_key}'."
        return content

    return {"save_note": tool_save_note, "read_note": tool_read_note}


# ---------------------------------------------------------------------------
# Tool metadata sent to the LLM (function-calling schemas)
# ---------------------------------------------------------------------------
TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Evaluate an arithmetic expression such as '15*37+4'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "Arithmetic expression"}
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "current_datetime",
            "description": "Get the current date and time from the server.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "text_statistics",
            "description": "Count characters, words, lines and unique words of a text.",
            "parameters": {
                "type": "object",
                "properties": {"text": {"type": "string"}},
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "unit_convert",
            "description": "Convert a length value between units (mm, cm, m, km, inch, ft, yard, mile).",
            "parameters": {
                "type": "object",
                "properties": {
                    "value": {"type": "number"},
                    "unit_from": {"type": "string"},
                    "unit_to": {"type": "string"},
                },
                "required": ["value", "unit_from", "unit_to"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_note",
            "description": "Save a short note into the database under a key.",
            "parameters": {
                "type": "object",
                "properties": {
                    "note_key": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["note_key", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_note",
            "description": "Read a previously saved note from the database by key.",
            "parameters": {
                "type": "object",
                "properties": {"note_key": {"type": "string"}},
                "required": ["note_key"],
            },
        },
    },
]


# ---------------------------------------------------------------------------
# Offline (rule-based) planner – used when no LLM API key is configured
# so the system still demonstrates agentic behaviour in the lab.
# ---------------------------------------------------------------------------
_MATH_RE = re.compile(r"[\d)]\s*[-+*/%^]\s*\d|[\d)]\s*\*\s*\d|\d\s*\*\s*\d")


def offline_plan(instruction: str) -> list[dict[str, Any]]:
    """Produce a deterministic list of tool calls from a plain instruction.

    This keeps the agent functional without internet access or an API key.
    """
    text = instruction.strip()
    lower = text.lower()
    plan: list[dict[str, Any]] = []

    # 1) calculation
    if any(k in lower for k in ("calculate", "compute", "solve", "what is", "how much")) or _MATH_RE.search(text):
        m = re.search(r"([-+]?[\d.]+(?:\s*[-+*/]\s*[\d.]+)+)", text)
        if m:
            plan.append({"tool": "calculate", "args": {"expression": m.group(1).replace("^", "**")}})

    # 2) date / time
    if any(k in lower for k in ("time", "date", "today", "day is it")):
        plan.append({"tool": "current_datetime", "args": {}})

    # 3) unit conversion
    m = re.search(r"convert\s+([\d.]+)\s*([a-zA-Z]+)\s+(?:to|in|into)\s+([a-zA-Z]+)", lower)
    if m:
        plan.append({
            "tool": "unit_convert",
            "args": {"value": float(m.group(1)), "unit_from": m.group(2), "unit_to": m.group(3)},
        })

    # 4) text statistics
    if any(k in lower for k in ("count words", "word count", "statistics of", "stats of", "how many words")):
        m = re.search(r"(?:about|of|for|:)\s*[\"']?(.*?)[\"']?$", text, re.IGNORECASE)
        sample = m.group(1) if m and m.group(1) else text
        plan.append({"tool": "text_statistics", "args": {"text": sample}})

    # 5) remember / save  -> save_note   (supports "save X as <key>")
    m = re.search(r"(?:remember|save|store|note)\s+(?:that\s+|this\s+)?(.+)", lower)
    if m:
        content = m.group(1).strip()
        if " as " in content:
            content_part, _, key_part = content.rpartition(" as ")
            key = re.sub(r"[^a-z0-9]+", "_", key_part).strip("_")
            content = content_part.strip()
        else:
            key = re.sub(r"[^a-z0-9]+", "_", content)[:32].strip("_")
        if not key:
            key = "note"
        if not content:
            content = m.group(1).strip()
        plan.append({"tool": "save_note", "args": {"note_key": key, "content": content}})

    # 6) recall -> read_note
    m = re.search(r"(?:what did i|read|recall|get|show)\s+(?:the\s+)?(?:note\s+)?(?:about\s+|key\s+)?([a-z0-9_ -]+)", lower)
    if m and any(k in lower for k in ("note", "remember", "recall")):
        key = re.sub(r"[^a-z0-9_]+", "_", m.group(1).strip()).strip("_")
        plan.append({"tool": "read_note", "args": {"note_key": key}})

    # de-duplicate while keeping order
    seen: set[tuple] = set()
    unique = []
    for step in plan:
        sig = (step["tool"], tuple(sorted(step["args"].items())))
        if sig not in seen:
            seen.add(sig)
            unique.append(step)
    return unique
