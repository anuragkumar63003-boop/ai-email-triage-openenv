"""Pydantic schemas for the Email Triage Environment (OpenEnv compliant).

Author: Anurag Kumar
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ── Enums ─────────────────────────────────────────────────────────────────────

class EmailCategory(str, Enum):
    spam = "spam"
    important = "important"
    normal = "normal"


class TaskDifficulty(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


# ── Observation ───────────────────────────────────────────────────────────────

class EmailObservation(BaseModel):
    """What the agent sees at each step."""
    id: str = Field(..., description="Unique email identifier")
    sender: str = Field(..., description="Sender email address")
    subject: str = Field(..., description="Email subject line")
    body: str = Field(..., description="Email body text")
    timestamp: str = Field(..., description="ISO-8601 timestamp")
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata (priority, etc.)",
    )


# ── Action ────────────────────────────────────────────────────────────────────

class ClassifyAction(BaseModel):
    """Action for Easy / Medium tasks – classify the email."""
    label: str = Field(
        ...,
        description="Classification label (Easy: 'spam'|'not_spam'; Medium: 'spam'|'important'|'normal')",
    )


class ReplyAction(BaseModel):
    """Action for Hard task – generate a reply to the email."""
    reply_text: str = Field(..., description="Generated reply text")


class AgentAction(BaseModel):
    """Wrapper that carries either a classification or a reply."""
    classify: Optional[ClassifyAction] = None
    reply: Optional[ReplyAction] = None


# ── Reward ────────────────────────────────────────────────────────────────────

class RewardResult(BaseModel):
    """Reward feedback returned after each step."""
    score: float = Field(..., ge=-1.0, le=1.0, description="Step reward")
    feedback: str = Field("", description="Human-readable feedback")


# ── Environment State ─────────────────────────────────────────────────────────

class EnvironmentState(BaseModel):
    """Full snapshot of the environment state (returned by state())."""
    task: str = Field(..., description="Current task name")
    difficulty: TaskDifficulty
    current_index: int = Field(..., description="Index of current email")
    total_emails: int = Field(..., description="Total emails in this session")
    cumulative_reward: float = Field(0.0, description="Running total reward")
    done: bool = Field(False, description="Whether the episode is finished")
    history: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of past (action, reward) pairs",
    )


# ── API request / response helpers ────────────────────────────────────────────

class ResetRequest(BaseModel):
    task: TaskDifficulty = Field(
        TaskDifficulty.easy,
        description="Which task to start",
    )


class StepRequest(BaseModel):
    action: AgentAction


class StepResponse(BaseModel):
    observation: Optional[EmailObservation] = None
    reward: RewardResult
    done: bool
    info: Dict[str, Any] = Field(default_factory=dict)
