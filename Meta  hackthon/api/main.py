"""FastAPI application – REST API for the Email Triage Environment.

Author: Anurag Kumar
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from env.email_env import EmailEnv
from env.schemas import (
    AgentAction,
    ClassifyAction,
    EmailObservation,
    EnvironmentState,
    ReplyAction,
    ResetRequest,
    RewardResult,
    StepRequest,
    StepResponse,
    TaskDifficulty,
)

# ── Paths ─────────────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "emails.json"
FRONTEND_DIR = BASE_DIR / "frontend"

# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Email Triage Environment",
    description="OpenEnv-compliant AI email triage environment",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Global state ──────────────────────────────────────────────────────────────

env = EmailEnv()
performance_logs: List[Dict[str, Any]] = []

# ── Environment endpoints ─────────────────────────────────────────────────────


@app.post("/env/reset", response_model=EmailObservation)
def env_reset(req: ResetRequest):
    """Reset the environment for a given task difficulty."""
    obs = env.reset(req.task)
    return obs


@app.post("/env/step", response_model=StepResponse)
def env_step(req: StepRequest):
    """Submit an action and receive the next observation + reward."""
    obs, reward, done, info = env.step(req.action)

    # Log completed episodes
    if done:
        state = env.state()
        performance_logs.append({
            "task": state.task,
            "difficulty": state.difficulty.value,
            "total_reward": state.cumulative_reward,
            "total_emails": state.total_emails,
            "history": state.history,
        })

    return StepResponse(observation=obs, reward=reward, done=done, info=info)


@app.get("/env/state", response_model=EnvironmentState)
def env_state():
    """Return the current environment state."""
    return env.state()


# ── Admin endpoints ───────────────────────────────────────────────────────────


def _read_emails() -> List[Dict[str, Any]]:
    with open(DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


def _write_emails(emails: List[Dict[str, Any]]) -> None:
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(emails, f, indent=2, ensure_ascii=False)


@app.get("/admin/emails")
def admin_list_emails():
    return _read_emails()


@app.post("/admin/emails")
def admin_add_email(email: Dict[str, Any]):
    emails = _read_emails()
    if "id" not in email or not email["id"]:
        email["id"] = f"email_{uuid.uuid4().hex[:8]}"
    emails.append(email)
    _write_emails(emails)
    env.reload_emails()
    return {"status": "added", "email": email}


@app.put("/admin/emails/{email_id}")
def admin_update_email(email_id: str, updates: Dict[str, Any]):
    emails = _read_emails()
    for i, e in enumerate(emails):
        if e["id"] == email_id:
            emails[i].update(updates)
            emails[i]["id"] = email_id  # preserve id
            _write_emails(emails)
            env.reload_emails()
            return {"status": "updated", "email": emails[i]}
    raise HTTPException(status_code=404, detail="Email not found")


@app.delete("/admin/emails/{email_id}")
def admin_delete_email(email_id: str):
    emails = _read_emails()
    filtered = [e for e in emails if e["id"] != email_id]
    if len(filtered) == len(emails):
        raise HTTPException(status_code=404, detail="Email not found")
    _write_emails(filtered)
    env.reload_emails()
    return {"status": "deleted", "email_id": email_id}


@app.get("/admin/logs")
def admin_logs():
    return performance_logs


@app.get("/admin/tasks")
def admin_tasks():
    return [
        {
            "difficulty": "easy",
            "name": "Spam Detection (Binary)",
            "description": "Classify emails as spam or not_spam",
            "action_type": "classify",
            "labels": ["spam", "not_spam"],
        },
        {
            "difficulty": "medium",
            "name": "Email Categorization (Multi-class)",
            "description": "Classify emails as spam, important, or normal",
            "action_type": "classify",
            "labels": ["spam", "important", "normal"],
        },
        {
            "difficulty": "hard",
            "name": "Reply Generation",
            "description": "Generate context-aware replies to emails",
            "action_type": "reply",
            "labels": [],
        },
    ]


# ── Serve frontend ───────────────────────────────────────────────────────────


@app.get("/")
def serve_index():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/admin")
def serve_admin():
    return FileResponse(FRONTEND_DIR / "admin.html")


# Mount static after explicit routes so they don't shadow them
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
