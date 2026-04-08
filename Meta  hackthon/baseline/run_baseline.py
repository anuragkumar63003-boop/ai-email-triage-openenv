"""
Baseline inference script for the Email Triage Environment.

Author: Anurag Kumar

Uses Hugging Face Inference API to simulate an AI agent
interacting with the email triage environment.

Usage:
    export HF_TOKEN=your_huggingface_token
    python baseline/run_baseline.py
"""

from __future__ import annotations

import json
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests

from env.email_env import EmailEnv
from env.schemas import AgentAction, ClassifyAction, ReplyAction, TaskDifficulty

# ── Configuration ────────────────────────────────────────────────────────

HF_TOKEN = os.environ.get("HF_TOKEN", "")
HF_API_URL = "https://api-inference.huggingface.co/models/HuggingFaceH4/zephyr-7b-beta"

TASKS = [
    TaskDifficulty.easy,
    TaskDifficulty.medium,
    TaskDifficulty.hard,
]


# ── HF Inference ─────────────────────────────────────────────────────────

def query_hf(prompt: str) -> str:
    """Send a prompt to the Hugging Face Inference API and return the response."""
    if not HF_TOKEN:
        # Fallback: rule-based for demo/testing without API key
        return ""

    headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    payload = {
        "inputs": prompt,
        "parameters": {
            "max_new_tokens": 150,
            "temperature": 0.3,
            "return_full_text": False,
        },
    }

    try:
        resp = requests.post(HF_API_URL, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        result = resp.json()
        if isinstance(result, list) and len(result) > 0:
            return result[0].get("generated_text", "").strip()
        return ""
    except Exception as e:
        print(f"  [HF API error: {e}]")
        return ""


# ── Rule-based fallback ──────────────────────────────────────────────────

SPAM_SIGNALS = [
    "won", "congratulations", "free", "click", "buy now",
    "limited time", "lottery", "claim", "selected", "bank details",
    "verify", "compromised", "survey", "shipping", "secret",
    "discount", "no prescription", "urgent", "account",
]


def rule_classify_spam(subject: str, body: str) -> str:
    text = (subject + " " + body).lower()
    spam_score = sum(1 for kw in SPAM_SIGNALS if kw in text)
    return "spam" if spam_score >= 2 else "not_spam"


def rule_classify_multi(subject: str, body: str, sender: str) -> str:
    text = (subject + " " + body).lower()
    spam_score = sum(1 for kw in SPAM_SIGNALS if kw in text)

    if spam_score >= 2:
        return "spam"

    important_signals = ["urgent", "action required", "deadline", "important",
                         "review", "meeting", "performance", "contract",
                         "alert", "scheduled", "sprint", "outage"]
    imp_score = sum(1 for kw in important_signals if kw in text)

    company_domains = ["mycompany.com", "bigcorp.com"]
    is_company = any(d in sender.lower() for d in company_domains)

    if imp_score >= 1 or is_company:
        return "important"

    return "normal"


def rule_generate_reply(subject: str, body: str) -> str:
    return (
        f"Thank you for your email regarding '{subject[:50]}'. "
        "I have reviewed the details and will follow up accordingly. "
        "Please let me know if you need anything else."
    )


# ── Agent Logic ──────────────────────────────────────────────────────────

def agent_easy(obs) -> AgentAction:
    """Binary spam classification agent."""
    if HF_TOKEN:
        prompt = (
            f"Classify this email as 'spam' or 'not_spam'. Reply with ONLY one word.\n"
            f"From: {obs.sender}\nSubject: {obs.subject}\nBody: {obs.body}\n\nLabel:"
        )
        response = query_hf(prompt)
        label = "spam" if "spam" in response.lower() else "not_spam"
    else:
        label = rule_classify_spam(obs.subject, obs.body)

    return AgentAction(classify=ClassifyAction(label=label))


def agent_medium(obs) -> AgentAction:
    """Multi-class email classification agent."""
    if HF_TOKEN:
        prompt = (
            f"Classify this email as exactly one of: 'spam', 'important', or 'normal'. "
            f"Reply with ONLY one word.\n"
            f"From: {obs.sender}\nSubject: {obs.subject}\nBody: {obs.body}\n\nLabel:"
        )
        response = query_hf(prompt)
        label = "normal"
        for cat in ["spam", "important", "normal"]:
            if cat in response.lower():
                label = cat
                break
    else:
        label = rule_classify_multi(obs.subject, obs.body, obs.sender)

    return AgentAction(classify=ClassifyAction(label=label))


def agent_hard(obs) -> AgentAction:
    """Reply generation agent."""
    if HF_TOKEN:
        prompt = (
            f"Write a short, professional reply to this email (2-3 sentences).\n"
            f"From: {obs.sender}\nSubject: {obs.subject}\nBody: {obs.body}\n\nReply:"
        )
        response = query_hf(prompt)
        reply = response if response else rule_generate_reply(obs.subject, obs.body)
    else:
        reply = rule_generate_reply(obs.subject, obs.body)

    return AgentAction(reply=ReplyAction(reply_text=reply))


AGENTS = {
    TaskDifficulty.easy: agent_easy,
    TaskDifficulty.medium: agent_medium,
    TaskDifficulty.hard: agent_hard,
}


# ── Main ─────────────────────────────────────────────────────────────────

def run_task(env: EmailEnv, task: TaskDifficulty) -> dict:
    """Run a single task and return results."""
    obs = env.reset(task)
    agent_fn = AGENTS[task]
    steps = 0
    done = False

    while not done:
        action = agent_fn(obs)
        obs, reward, done, info = env.step(action)
        steps += 1

    state = env.state()
    return {
        "task": state.task,
        "difficulty": task.value,
        "steps": steps,
        "total_reward": state.cumulative_reward,
        "total_emails": state.total_emails,
    }


def main():
    print("=" * 60)
    print("  Email Triage Environment – Baseline Inference")
    print("=" * 60)

    if HF_TOKEN:
        print(f"  Using HF API: {HF_API_URL}")
    else:
        print("  HF_TOKEN not set – using rule-based fallback")

    print()

    env = EmailEnv()
    results = []
    total_reward = 0.0

    for task in TASKS:
        print(f"▶ Running task: {task.value}...")
        result = run_task(env, task)
        results.append(result)
        total_reward += result["total_reward"]

        print(f"  ✓ Completed {result['steps']} steps | "
              f"Reward: {result['total_reward']:.2f} | "
              f"Emails: {result['total_emails']}")
        print()

    print("=" * 60)
    print("  RESULTS SUMMARY")
    print("=" * 60)
    print(f"{'Task':<35} {'Difficulty':<12} {'Reward':<10}")
    print("-" * 60)
    for r in results:
        print(f"{r['task']:<35} {r['difficulty']:<12} {r['total_reward']:<10.2f}")
    print("-" * 60)
    print(f"{'TOTAL':<47} {total_reward:<10.2f}")
    print()


if __name__ == "__main__":
    main()
