"""Load and validate profile/profile.yaml, the only source the chatbot may use."""

from functools import lru_cache
from pathlib import Path

import yaml

PROFILE_PATH = Path(__file__).resolve().parent.parent / "profile" / "profile.yaml"
FOUR_QUESTIONS = ("what_is_this", "why_this_choice", "what_breaks", "what_i_learned")
SKILL_STATUSES = {"shipped", "learning"}
PROJECT_STATUSES = {"shipped", "in_progress"}


def problems(profile: dict) -> list[str]:
    """Every way the profile breaks intent 01. Empty list means valid."""
    found = []
    for key in ("person", "projects", "skills", "learning_goals", "not_yet", "working_together"):
        if not profile.get(key):
            found.append(f"missing section: {key}")
    project_ids = set()
    for project in profile.get("projects") or []:
        pid = project.get("id", "?")
        project_ids.add(pid)
        for q in FOUR_QUESTIONS:
            if not str(project.get(q) or "").strip():
                found.append(f"project {pid}: missing {q}")
        if project.get("status") not in PROJECT_STATUSES:
            found.append(f"project {pid}: status must be one of {sorted(PROJECT_STATUSES)}")
        if not str(project.get("my_part") or "").strip():
            found.append(f"project {pid}: missing my_part")
        if not isinstance(project.get("coding_agent"), bool) or not str(project.get("how_it_was_built") or "").strip():
            found.append(f"project {pid}: must say whether a coding agent was used (coding_agent, how_it_was_built)")
    for skill in profile.get("skills") or []:
        name = skill.get("name", "?")
        if skill.get("status") not in SKILL_STATUSES:
            found.append(f"skill {name}: status must be shipped or learning")
        if skill.get("status") == "shipped":
            evidence = skill.get("evidence") or []
            if not evidence:
                found.append(f"skill {name}: shipped but names no project")
            for pid in evidence:
                if pid not in project_ids:
                    found.append(f"skill {name}: evidence {pid} is not a project")
    for entry in profile.get("coursework") or []:
        if not isinstance(entry, dict):
            found.append("coursework entry must be a mapping")
            continue
        covered = entry.get("covered")
        if not str(entry.get("course") or "").strip() or not isinstance(covered, list) or not covered:
            found.append("coursework entry needs a course and what it covered")
        for pid in entry.get("projects_from_this_course") or []:
            if pid not in project_ids:
                found.append(f"coursework {entry.get('course', '?')}: {pid} is not a project")
    for item in profile.get("not_yet") or []:
        if not str(item.get("why") or "").strip():
            found.append(f"not_yet {item.get('skill', '?')}: missing why")
    return found


@lru_cache(maxsize=1)
def load(path: Path = PROFILE_PATH) -> dict:
    profile = yaml.safe_load(path.read_text(encoding="utf-8"))
    errors = problems(profile)
    if errors:
        raise ValueError("profile.yaml is invalid: " + "; ".join(errors))
    return profile


def as_text(profile: dict) -> str:
    """The profile exactly as the model sees it: YAML without the comments, keys in file order."""
    return yaml.safe_dump(profile, sort_keys=False, allow_unicode=True, width=1000)
