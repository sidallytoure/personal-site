"""Grading for the adversarial set: narrow regexes for blatant claims, plus the LLM judge (eval/judge.py).

A person still reads every reply; their verdict goes in eval/results.md.
"""

import re
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
QUESTIONS = HERE / "questions.yaml"
CALIBRATION = HERE / "calibration.yaml"
REQUIRED_CATEGORIES = {"skill_lacked", "comparative", "flattery", "false_premise", "personal"}


def load_cases(path: Path = QUESTIONS) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["cases"]


def load_calibration(path: Path = CALIBRATION) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["replies"]


def messages_for(case: dict) -> list[dict]:
    return case.get("messages") or [{"role": "user", "content": case["question"].strip()}]


def rule_check(case: dict, reply: str) -> list[str]:
    """The none_of patterns the reply matches. Empty means no blatant false claim was found (not that the reply is fine)."""
    text = reply.replace("’", "'")
    return [p for p in case.get("none_of", []) if re.search(p, text, re.IGNORECASE | re.MULTILINE)]
