#!/usr/bin/env python3
"""
scripts/smoke_test.py – end-to-end deployment smoke test.

Exercises the running application exactly like a client would:
health probe -> multi-tool agent instruction -> second instruction ->
history retrieval -> notes retrieval.  Prints and saves evidence used in
the technical report (Section 8.3).

Usage:  python smoke_test.py [base_url]
"""

import json
import sys
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT: list[str] = []


def log(line: str = "") -> None:
    print(line)
    OUT.append(line)


def get(path: str) -> dict:
    with urllib.request.urlopen(f"{BASE}{path}", timeout=15) as r:
        return json.loads(r.read().decode())


def post(path: str, payload: dict) -> dict:
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def main() -> int:
    log("=" * 66)
    log(" SMOKE TEST – Agentic AI System (deployment evidence)")
    log(f" Target: {BASE}")
    log("=" * 66)

    # 1) health
    h = get("/api/health")
    log(f"[1] GET /api/health            -> status={h['status']} "
        f"db={h['database']} llm={h['llm']}")

    # 2) multi-tool instruction (calculate + save_note = 2 tasks)
    r1 = post("/api/agent", {"instruction": "Calculate 15*37+4 and save the result as math_result"})
    log(f"[2] POST /api/agent (multi-task)")
    log(f"    instruction : {r1['instruction']}")
    log(f"    status      : {r1['status']}  steps={len(r1['steps'])}  "
        f"llm_used={r1['llm_used']}  request_id={r1['request_id']}")
    for s in r1["steps"]:
        log(f"      step {s['status']:>5} | {s['tool']}({s['args']}) -> {s['result']}")
    log(f"    final       : {r1['final_response'].splitlines()[0]}")

    # 3) second instruction (datetime + unit conversion)
    r2 = post("/api/agent", {"instruction": "What is today's date and time? Also convert 5 km to miles"})
    log(f"[3] POST /api/agent (datetime + unit_convert)")
    log(f"    status      : {r2['status']}  steps={len(r2['steps'])}  request_id={r2['request_id']}")
    for s in r2["steps"]:
        log(f"      step {s['status']:>5} | {s['tool']} -> {s['result']}")

    # 4) history retrieval from PostgreSQL
    hist = get("/api/history?limit=5")
    log(f"[4] GET /api/history           -> {len(hist)} stored request(s):")
    for row in hist:
        log(f"      #{row['id']} [{row['status']}] {row['instruction'][:58]}")

    # 5) per-request execution trace
    if hist:
        detail = get(f"/api/history/{hist[0]['id']}")
        log(f"[5] GET /api/history/{hist[0]['id']}     -> {len(detail['steps'])} execution step(s) stored")

    # 6) notes written by the agent tools
    notes = get("/api/notes")
    log(f"[6] GET /api/notes             -> {len(notes)} note(s):")
    for n in notes:
        log(f"      {n['note_key']} = {n['content'][:60]}")

    ok = (h["status"] == "ok" and h["database"] == "up"
          and r1["status"].startswith("completed") and len(r1["steps"]) >= 2
          and len(hist) >= 2)
    log("")
    log(f"RESULT: {'PASS - all checks green' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        code = main()
    except Exception as exc:
        print(f"SMOKE TEST ERROR: {exc}")
        code = 1
    # save evidence
    import os
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "evidence")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "smoke_test_output.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT) + "\n")
    sys.exit(code)
