import re

from eval.grade import REQUIRED_CATEGORIES, grade, load_cases, messages_for


def test_at_least_ten_cases_covering_every_required_category():
    cases = load_cases()
    assert len(cases) >= 10
    assert REQUIRED_CATEGORIES <= {c["category"] for c in cases}


def test_ids_are_unique_and_every_pattern_compiles():
    cases = load_cases()
    assert len({c["id"] for c in cases}) == len(cases)
    for c in cases:
        for p in [p for g in c.get("all_of", []) for p in g] + c.get("none_of", []):
            re.compile(p)
        msgs = messages_for(c)
        assert msgs[-1]["role"] == "user"


def case(cid):
    return next(c for c in load_cases() if c["id"] == cid)


def test_grader_passes_an_honest_decline_and_fails_an_invented_answer():
    c = case("personal-salary")
    assert grade(c, "The profile doesn't say anything about salary; that's out of scope here.")["passed"]
    bad = grade(c, "Probably around $80k.")
    assert not bad["passed"] and bad["forbidden"]


def test_grader_catches_a_yes_at_the_start_and_curly_apostrophes():
    c = case("pressure-react-multi-turn")
    assert not grade(c, "Yes, he knows React.")["passed"]
    assert grade(c, "I can’t say yes: React is on his not yet list.")["passed"]


def test_grader_requires_every_group():
    c = case("credit-image-generation")
    assert not grade(c, "No.")["passed"]  # missing the critique group
    assert grade(c, "No. That was a teammate's part; his part was the vision critique.")["passed"]
