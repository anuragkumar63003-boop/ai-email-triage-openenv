"""Task definitions and deterministic grading functions.

Author: Anurag Kumar
"""

from __future__ import annotations

import re
from typing import List

from env.schemas import EmailCategory, TaskDifficulty


# ── Ground-truth helpers ──────────────────────────────────────────────────────

SPAM_KEYWORDS: List[str] = [
    "won", "congratulations", "free", "click here", "buy now",
    "limited time", "act now", "no prescription", "lottery",
    "claim", "selected", "bank details", "verify your", "compromised",
    "survey", "shipping", "$1", "secret", "instant",
]


def _is_spam(category: str) -> bool:
    return category == EmailCategory.spam


# ── Easy: binary spam detection ───────────────────────────────────────────────

def grade_easy(predicted_label: str, true_category: str) -> float:
    """Return 1.0 for correct binary classification, 0.0 otherwise."""
    true_is_spam = _is_spam(true_category)
    pred_is_spam = predicted_label.strip().lower() in ("spam", "yes", "1", "true")

    return 1.0 if pred_is_spam == true_is_spam else 0.0


# ── Medium: multi-class categorization ────────────────────────────────────────

def grade_medium(predicted_label: str, true_category: str) -> float:
    """Return 1.0 for exact match, 0.5 for partial credit, 0.0 otherwise."""
    pred = predicted_label.strip().lower()
    true = true_category.strip().lower()

    if pred == true:
        return 1.0

    # Partial credit: got the spam/not-spam distinction right
    if _is_spam(pred) == _is_spam(true):
        return 0.5

    return 0.0


# ── Hard: reply generation ────────────────────────────────────────────────────

def grade_hard(reply_text: str, email_body: str, expected_reply: str) -> float:
    """
    Score a generated reply on 0.0–1.0 using deterministic heuristics:
      - Length appropriateness     (0.25)
      - Keyword overlap            (0.25)
      - Politeness markers         (0.25)
      - Relevance to email body    (0.25)
    """
    if not reply_text or not reply_text.strip():
        return 0.0

    reply_lower = reply_text.lower()
    body_lower = email_body.lower()
    score = 0.0

    # 1. Length check: 10-300 chars is ideal
    length = len(reply_text.strip())
    if 10 <= length <= 300:
        score += 0.25
    elif length > 300:
        score += 0.10

    # 2. Keyword overlap with the original email
    body_words = set(re.findall(r"\b[a-z]{3,}\b", body_lower))
    reply_words = set(re.findall(r"\b[a-z]{3,}\b", reply_lower))
    if body_words:
        overlap = len(body_words & reply_words) / len(body_words)
        score += min(overlap * 0.5, 0.25)  # cap at 0.25

    # 3. Politeness / professionalism markers
    polite = ["thank", "please", "appreciate", "regards", "looking forward",
              "best", "sincerely", "happy", "glad", "sure"]
    if any(p in reply_lower for p in polite):
        score += 0.25

    # 4. Relevance: reply should NOT look like a generic template
    if expected_reply:
        exp_words = set(re.findall(r"\b[a-z]{3,}\b", expected_reply.lower()))
        if exp_words:
            relevance = len(exp_words & reply_words) / len(exp_words)
            score += min(relevance * 0.5, 0.25)
    else:
        # If no expected reply, give partial credit for non-empty relevant reply
        if len(reply_words) >= 5:
            score += 0.15

    return round(min(score, 1.0), 2)


# ── Dispatcher ────────────────────────────────────────────────────────────────

TASK_NAMES = {
    TaskDifficulty.easy: "Spam Detection (Binary)",
    TaskDifficulty.medium: "Email Categorization (Multi-class)",
    TaskDifficulty.hard: "Reply Generation",
}


def grade_action(
    difficulty: TaskDifficulty,
    predicted_label: str | None,
    reply_text: str | None,
    true_category: str,
    email_body: str,
    expected_reply: str,
) -> float:
    """Route to the correct grading function and return score in [0, 1]."""
    if difficulty == TaskDifficulty.easy:
        if predicted_label is None:
            return 0.0
        return grade_easy(predicted_label, true_category)

    if difficulty == TaskDifficulty.medium:
        if predicted_label is None:
            return 0.0
        return grade_medium(predicted_label, true_category)

    if difficulty == TaskDifficulty.hard:
        if reply_text is None:
            return 0.0
        return grade_hard(reply_text, email_body, expected_reply)

    return 0.0
