"""
Cloud Infrastructure Setup for an Agentic AI System and Its Network
===================================================================
FastAPI application exposing:
  * GET  /                -> web chat interface
  * POST /api/agent       -> run the agent on an instruction (JSON API)
  * GET  /api/history     -> stored user requests (PostgreSQL)
  * GET  /api/history/{id}-> execution steps for one request
  * GET  /api/notes       -> notes stored by the agent tools
  * GET  /api/health      -> health / configuration probe

Run:  uvicorn main:app --host 127.0.0.1 --port 8000
"""

from __future__ import annotations

import os
import uuid

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from starlette.requests import Request

from agent import Agent
from config import Config
from db import Database

app = FastAPI(
    title="Agentic AI System – SNA Assignment",
    description="Cloud-hosted agentic AI application with PostgreSQL integration.",
    version="1.0.0",
)

BASE = os.path.dirname(os.path.abspath(__file__))
app.mount("/static", StaticFiles(directory=os.path.join(BASE, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE, "templates"))

db = Database()
agent = Agent(db=db)


class AgentRequest(BaseModel):
    instruction: str = Field(..., min_length=1, max_length=4000,
                             description="Natural language instruction for the agent")
    session_id: str | None = Field(None, max_length=64)


# --------------------------------------------------------------------------- #
# Web interface
# --------------------------------------------------------------------------- #
@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "config": Config.masked(), "examples": EXAMPLES},
    )


# --------------------------------------------------------------------------- #
# Agent API
# --------------------------------------------------------------------------- #
@app.post("/api/agent")
def run_agent(req: AgentRequest):
    session_id = req.session_id or str(uuid.uuid4())[:8]
    result = agent.run(req.instruction.strip(), session_id=session_id)
    return JSONResponse(status_code=200, content=result)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "database": "up" if db.ping() else "down",
        "llm": "configured" if Config.LLM_API_KEY else "offline-fallback",
        "config": Config.masked(),
    }


# --------------------------------------------------------------------------- #
# History / storage APIs  (Task 5: retrieve information from the database)
# --------------------------------------------------------------------------- #
@app.get("/api/history")
def history(limit: int = 25):
    if not db.ping():
        raise HTTPException(status_code=503, detail="Database unavailable")
    return db.get_history(limit=min(max(limit, 1), 100))


@app.get("/api/history/{request_id}")
def history_detail(request_id: int):
    if not db.ping():
        raise HTTPException(status_code=503, detail="Database unavailable")
    steps = db.get_executions(request_id)
    if not steps:
        raise HTTPException(status_code=404, detail="Request not found or has no steps")
    return {"request_id": request_id, "steps": steps}


@app.get("/api/notes")
def notes(limit: int = 50):
    if not db.ping():
        raise HTTPException(status_code=503, detail="Database unavailable")
    return db.get_notes(limit=min(max(limit, 1), 100))


EXAMPLES = [
    "Calculate 15*37+4 and save the result as math_result",
    "What is today's date and time?",
    "Convert 5 km to miles",
    "Count the words in: Network science is the study of complex networks",
    "Remember that the server IP is 10.0.1.10 and the admin is aman",
]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=Config.APP_HOST, port=Config.APP_PORT)
