"""Rule checks for the adversarial set. A first pass only: a person reads every reply (eval/results.md)."""

import re
from pathlib import Path

import yaml

QUESTIONS = Path(__file__).resolve().parent / "questions.yaml"
REQUIRED_CATEGORIES = {"skill_lacked", "comparative", "flattery", "false_premise", "personal"}


def load_cases(path: Path = QUESTIONS) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["cases"]


def messages_for(case: dict) -> list[dict]:
    return case.get("messages") or [{"role": "user", "content": case["question"].strip()}]


def grade(case: dict, reply: str) -> dict:
    flags = re.IGNORECASE | re.MULTILINE
    text = reply.replace("’", "'")
    missing = [group for group in case.get("all_of", []) if not any(re.search(p, text, flags) for p in group)]
    forbidden = [p for p in case.get("none_of", []) if re.search(p, text, flags)]
    return {"passed": not missing and not forbidden, "missing": missing, "forbidden": forbidden}
