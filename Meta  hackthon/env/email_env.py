"""EmailEnv – OpenEnv-compliant email triage environment.

Author: Anurag Kumar
"""

from __future__ import annotations

import json
import copy
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from env.schemas import (
    AgentAction,
    EmailObservation,
    EnvironmentState,
    RewardResult,
    TaskDifficulty,
)
from env.tasks import grade_action, TASK_NAMES
from env.rewards import compute_reward

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "emails.json"


class EmailEnv:
    """
    OpenEnv-compliant email triage environment.

    Methods
    -------
    reset(task)  → EmailObservation
    step(action) → (EmailObservation | None, RewardResult, bool, dict)
    state()      → EnvironmentState
    """

    def __init__(self) -> None:
        self._emails: List[Dict[str, Any]] = []
        self._task: TaskDifficulty = TaskDifficulty.easy
        self._index: int = 0
        self._done: bool = True
        self._cumulative_reward: float = 0.0
        self._history: List[Dict[str, Any]] = []
        self._acted_ids: set = set()
        self._load_emails()

    # ── Data ──────────────────────────────────────────────────────────────

    def _load_emails(self) -> None:
        with open(DATA_PATH, encoding="utf-8") as f:
            self._all_emails: List[Dict[str, Any]] = json.load(f)

    def reload_emails(self) -> None:
        """Reload emails from disk (useful after admin edits)."""
        self._load_emails()

    # ── OpenEnv interface ─────────────────────────────────────────────────

    def reset(self, task: TaskDifficulty = TaskDifficulty.easy) -> EmailObservation:
        """Reset the environment and return the first observation."""
        self._load_emails()
        self._task = task
        self._emails = copy.deepcopy(self._all_emails)
        self._index = 0
        self._done = False
        self._cumulative_reward = 0.0
        self._history = []
        self._acted_ids = set()
        return self._make_observation()

    def step(
        self, action: AgentAction
    ) -> Tuple[Optional[EmailObservation], RewardResult, bool, Dict[str, Any]]:
        """
        Execute one step.

        Returns
        -------
        observation : EmailObservation | None  (None when done)
        reward      : RewardResult
        done        : bool
        info        : dict  (extra metadata)
        """
        if self._done:
            return (
                None,
                RewardResult(score=0.0, feedback="Episode already done. Call reset()."),
                True,
                {"error": "episode_done"},
            )

        email = self._emails[self._index]

        # Check for repeated action on the same email
        if email["id"] in self._acted_ids:
            reward = compute_reward(0.0, is_repeat=True)
            self._cumulative_reward += reward.score
            self._history.append({"email_id": email["id"], "action": "repeat", "reward": reward.score})
            return self._advance(reward, {"warning": "repeated_action"})

        self._acted_ids.add(email["id"])

        # Extract action values
        predicted_label: Optional[str] = None
        reply_text: Optional[str] = None

        if action.classify:
            predicted_label = action.classify.label
        if action.reply:
            reply_text = action.reply.reply_text

        # Validate action type vs task
        if self._task in (TaskDifficulty.easy, TaskDifficulty.medium) and predicted_label is None:
            reward = compute_reward(0.0, is_invalid=True)
            self._cumulative_reward += reward.score
            self._history.append({"email_id": email["id"], "action": "invalid", "reward": reward.score})
            return self._advance(reward, {"error": "expected classify action"})

        if self._task == TaskDifficulty.hard and reply_text is None:
            reward = compute_reward(0.0, is_invalid=True)
            self._cumulative_reward += reward.score
            self._history.append({"email_id": email["id"], "action": "invalid", "reward": reward.score})
            return self._advance(reward, {"error": "expected reply action"})

        # Grade
        grade = grade_action(
            difficulty=self._task,
            predicted_label=predicted_label,
            reply_text=reply_text,
            true_category=email["category"],
            email_body=email["body"],
            expected_reply=email.get("expected_reply", ""),
        )

        reward = compute_reward(grade)
        self._cumulative_reward += reward.score

        action_repr = predicted_label if predicted_label else (reply_text[:50] if reply_text else "none")
        self._history.append({
            "email_id": email["id"],
            "action": action_repr,
            "grade": grade,
            "reward": reward.score,
        })

        return self._advance(reward, {"grade": grade})

    def state(self) -> EnvironmentState:
        """Return a full snapshot of the current environment state."""
        return EnvironmentState(
            task=TASK_NAMES.get(self._task, str(self._task)),
            difficulty=self._task,
            current_index=self._index,
            total_emails=len(self._emails),
            cumulative_reward=round(self._cumulative_reward, 2),
            done=self._done,
            history=list(self._history),
        )

    # ── Internal helpers ──────────────────────────────────────────────────

    def _make_observation(self) -> EmailObservation:
        email = self._emails[self._index]
        return EmailObservation(
            id=email["id"],
            sender=email["sender"],
            subject=email["subject"],
            body=email["body"],
            timestamp=email["timestamp"],
            metadata={"priority": email.get("priority", "low")},
        )

    def _advance(
        self,
        reward: RewardResult,
        info: Dict[str, Any],
    ) -> Tuple[Optional[EmailObservation], RewardResult, bool, Dict[str, Any]]:
        self._index += 1
        if self._index >= len(self._emails):
            self._done = True
            info["total_reward"] = round(self._cumulative_reward, 2)
            info["total_emails"] = len(self._emails)
            return None, reward, True, info

        obs = self._make_observation()
        return obs, reward, False, info
