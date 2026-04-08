"""Reward computation for the Email Triage Environment.

Author: Anurag Kumar
"""

from __future__ import annotations

from env.schemas import RewardResult


def compute_reward(grade_score: float, is_invalid: bool = False, is_repeat: bool = False) -> RewardResult:
    """
    Convert a grading score (0-1) into a step reward.

    Rules
    -----
    - Invalid action (wrong format / missing fields): -0.25, feedback explaining issue
    - Repeated action on the same email:              -0.25
    - Correct (grade == 1.0):                         +1.0
    - Partially correct (0 < grade < 1.0):            grade - 0.5  (range -0.5 to +0.5)
    - Incorrect (grade == 0.0):                       -0.5
    """
    if is_invalid:
        return RewardResult(score=-0.25, feedback="Invalid action format.")

    if is_repeat:
        return RewardResult(score=-0.25, feedback="Repeated action on the same email.")

    if grade_score >= 1.0:
        return RewardResult(score=1.0, feedback="Correct! Perfect score.")
    elif grade_score > 0.0:
        reward = round(grade_score - 0.5, 2)
        return RewardResult(
            score=reward,
            feedback=f"Partially correct (grade={grade_score:.2f}).",
        )
    else:
        return RewardResult(score=-0.5, feedback="Incorrect action.")
