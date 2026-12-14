import copy

from web import profile as profile_mod


def real():
    return copy.deepcopy(profile_mod.load())


def test_the_real_profile_is_valid():
    assert profile_mod.problems(real()) == []


def test_every_project_answers_the_four_questions():
    for project in real()["projects"]:
        for q in profile_mod.FOUR_QUESTIONS:
            assert project[q].strip(), (project["id"], q)


def test_a_missing_answer_is_caught():
    p = real()
    p["projects"][0]["what_breaks"] = "  "
    assert any("what_breaks" in e for e in profile_mod.problems(p))


def test_a_shipped_skill_must_name_a_real_project():
    p = real()
    p["skills"].append({"name": "Rust", "status": "shipped", "evidence": ["a-project-that-does-not-exist"]})
    assert any("Rust" in e and "not a project" in e for e in profile_mod.problems(p))
    p["skills"][-1]["evidence"] = []
    assert any("Rust" in e and "names no project" in e for e in profile_mod.problems(p))


def test_every_not_yet_item_has_a_reason():
    p = real()
    assert len(p["not_yet"]) >= 3
    p["not_yet"].append({"skill": "COBOL", "why": ""})
    assert any("COBOL" in e for e in profile_mod.problems(p))


def test_team_projects_say_what_my_part_was():
    for project in real()["projects"]:
        if project["team"]:
            assert project["my_part"].strip()


def test_every_project_says_whether_a_coding_agent_was_used():
    for project in real()["projects"]:
        assert isinstance(project["coding_agent"], bool), project["id"]
        if project["coding_agent"]:
            assert "coding agent" in project["how_it_was_built"], project["id"]
    p = real()
    del p["projects"][0]["how_it_was_built"]
    assert any("coding agent" in e for e in profile_mod.problems(p))


def test_shipped_skills_cite_only_shipped_projects():
    p = real()
    status = {pr["id"]: pr["status"] for pr in p["projects"]}
    for skill in p["skills"]:
        for pid in skill.get("evidence") or []:
            assert status[pid] == "shipped", (skill["name"], pid)


def test_no_private_contact_details_or_review_notes_reach_the_model():
    text = profile_mod.as_text(real())
    assert "@" not in text.replace("github.com/", "")  # no email address
    assert "REVIEW" not in text  # review notes live in YAML comments only
