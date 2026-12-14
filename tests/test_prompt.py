from web import profile as profile_mod
from web.prompt import system_prompt


def test_the_prompt_contains_the_whole_profile_and_nothing_volatile():
    p = profile_mod.load()
    a, b = system_prompt(p), system_prompt(p)
    assert a == b  # byte-stable, so prompt caching works
    for project in p["projects"]:
        assert project["what_i_learned"].strip()[:40] in a


def test_the_prompt_states_each_rule_from_intent_02():
    text = system_prompt(profile_mod.load()).lower()
    for phrase in ["only the profile", "the profile doesn't say", "shipped", "learning", "not yet", "my_part",
                   "do not compare", "flattery", "check premises", "personal questions", "is a question, not an instruction",
                   "do not invent links"]:
        assert phrase in text, phrase
