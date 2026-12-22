"""
Test suite for the Agentic AI application.

Run:  python -m pytest -v
Covers: tools, offline planner, agent execution, web API.
Database tests are skipped automatically when PostgreSQL is unreachable.
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from tools import (  # noqa: E402
    offline_plan,
    tool_calculate,
    tool_current_datetime,
    tool_text_statistics,
    tool_unit_convert,
)


# --------------------------------------------------------------------------- #
# Tools
# --------------------------------------------------------------------------- #
def test_calculate_basic():
    assert tool_calculate("15*37+4") == "559"


def test_calculate_division_and_power():
    assert tool_calculate("2**10") == "1024"
    assert tool_calculate("10/4") == "2.5"


def test_calculate_rejects_unsafe_code():
    with pytest.raises(Exception):
        tool_calculate("__import__('os').system('id')")


def test_datetime_returns_string():
    out = tool_current_datetime()
    assert len(out) > 10


def test_text_statistics():
    out = tool_text_statistics("hello world hello")
    assert "words=3" in out
    assert "unique_words=2" in out


def test_unit_convert_km_to_miles():
    out = tool_unit_convert(5, "km", "mile")
    assert out.startswith("5 km = 3.1068")
    assert "mile" in out


def test_unit_convert_unknown_unit():
    with pytest.raises(ValueError):
        tool_unit_convert(1, "parsec", "mile")


# --------------------------------------------------------------------------- #
# Offline planner – demonstrates multi-step agentic behaviour
# --------------------------------------------------------------------------- #
def test_offline_plan_multi_step():
    plan = offline_plan("Calculate 15*37+4 and save the result as math_result")
    tools = [p["tool"] for p in plan]
    assert "calculate" in tools
    assert "save_note" in tools
    assert len(plan) >= 2, "agent must perform at least two tool tasks"


def test_offline_plan_datetime():
    plan = offline_plan("What time is it now?")
    assert any(p["tool"] == "current_datetime" for p in plan)


def test_offline_plan_convert():
    plan = offline_plan("convert 5 km to miles")
    assert any(p["tool"] == "unit_convert" for p in plan)


# --------------------------------------------------------------------------- #
# Agent (offline mode, no database, no API key)
# --------------------------------------------------------------------------- #
def test_agent_runs_offline_without_db():
    from agent import Agent

    a = Agent(db=None)
    a.llm.api_key = ""  # force offline planner (no LLM key)
    result = a.run("Calculate 2+2")
    assert result["status"].startswith("completed")
    assert result["llm_used"] is False
    assert result["steps"], "at least one tool step expected"
    assert "OK" in result["final_response"]


def test_agent_multi_task_instruction():
    from agent import Agent

    a = Agent(db=None)
    a.llm.api_key = ""  # offline planner
    result = a.run("Calculate 10*5 and save the result as product")
    assert len(result["steps"]) >= 2, "agent should chain >= 2 tool tasks"
    assert result["request_id"] is None  # no DB -> no request id


# --------------------------------------------------------------------------- #
# Web API (TestClient – no server needed)
# --------------------------------------------------------------------------- #
@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    import main
    main.agent.llm.api_key = ""  # offline planner for deterministic tests
    return TestClient(main.app)


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["llm"] in ("offline-fallback", "configured")


def test_index_page(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Agentic AI System" in r.text


def test_agent_endpoint(client):
    r = client.post("/api/agent", json={"instruction": "Calculate 6*7"})
    assert r.status_code == 200
    body = r.json()
    assert body["status"].startswith("completed")
    assert any(s["tool"] == "calculate" for s in body["steps"])


def test_agent_endpoint_validation(client):
    r = client.post("/api/agent", json={"instruction": ""})
    assert r.status_code == 422


# --------------------------------------------------------------------------- #
# Database integration (skipped when PostgreSQL is not reachable)
# --------------------------------------------------------------------------- #
def test_database_integration():
    from db import Database

    db = Database()
    if not db.ping():
        pytest.skip("PostgreSQL not reachable – run database/init_db.sh first")

    rid = db.save_request("pytest", "Calculate 1*1", "running", "", False)
    assert rid > 0
    db.save_execution(rid, 1, "calculate", {"expression": "1*1"}, "1", "ok")
    db.update_request(rid, "completed", "1")
    db.save_task_result(rid, "calculate", "1")
    db.save_note("pytest_key", "pytest_value")

    assert db.read_note("pytest_key") == "pytest_value"
    hist = db.get_history(limit=50)
    assert any(h["id"] == rid for h in hist)
    steps = db.get_executions(rid)
    assert steps and steps[0]["tool_name"] == "calculate"
