from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from labs import fairsplit, mixfinder
from web.app import app


def total(r):
    return sum(Decimal(s["amount"]) for s in r["shares"])


def test_three_way_split_of_ten_dollars_adds_up():
    r = fairsplit.split(["A", "B", "C"], [{"name": "x", "price": "10.00", "shared_by": ["A", "B", "C"]}])
    assert r["ok"] and total(r) == Decimal("10.00")
    assert [s["amount"] for s in r["shares"]] == ["3.34", "3.33", "3.33"]  # the leftover cent goes to A by name
    assert r["leftover_cents_to"] == ["A"]


def test_tax_and_tip_follow_what_each_person_ordered():
    r = fairsplit.split(["Ana", "Ben"], [{"name": "steak", "price": "30.00", "shared_by": ["Ana"]},
                                          {"name": "salad", "price": "10.00", "shared_by": ["Ben"]}], tax="4.00", tip_percent="20")
    assert r["tip"] == "8.00" and r["total"] == "52.00"
    assert {s["person"]: s["amount"] for s in r["shares"]} == {"Ana": "39.00", "Ben": "13.00"}


@pytest.mark.parametrize("n", range(1, 12))
def test_shares_always_sum_to_the_total(n):
    people = [f"P{i}" for i in range(n)]
    items = [{"name": f"i{j}", "price": f"{j * 7 + 0.01:.2f}", "shared_by": people[: (j % n) + 1]} for j in range(1, 6)]
    r = fairsplit.split(people, items, tax="3.07", tip_percent="17.5")
    assert r["ok"] and total(r) == Decimal(r["total"])


def test_the_same_bill_always_splits_the_same_way():
    args = (["Cy", "Ben", "Ana"], [{"name": "x", "price": "1.00", "shared_by": ["Cy", "Ben", "Ana"]}])
    assert fairsplit.split(*args) == fairsplit.split(*args)


@pytest.mark.parametrize("people, items, tax, error", [
    (["A"], [{"name": "x", "price": "-1", "shared_by": ["A"]}], "0", "zero or more"),
    (["A"], [{"name": "x", "price": "1.001", "shared_by": ["A"]}], "0", "two decimal"),
    (["A"], [{"name": "x", "price": "abc", "shared_by": ["A"]}], "0", "not a number"),
    (["A"], [{"name": "x", "price": "1", "shared_by": []}], "0", "isn't shared"),
    (["A"], [{"name": "x", "price": "1", "shared_by": ["Z"]}], "0", "not on the bill"),
    (["A", "A"], [{"name": "x", "price": "1", "shared_by": ["A"]}], "0", "same name"),
    ([], [{"name": "x", "price": "1", "shared_by": ["A"]}], "0", "at least one person"),
    (["A"], [{"name": "x", "price": "1", "shared_by": ["A"]}], "NaN", "not a number"),
])
def test_bad_bills_return_an_error_not_a_crash(people, items, tax, error):
    r = fairsplit.split(people, items, tax=tax)
    assert r["ok"] is False and error in r["error"]


@pytest.mark.parametrize("key, camelot", [("8A", "8A"), ("Am", "8A"), ("A minor", "8A"), ("C", "8B"), ("C major", "8B"),
                                          ("F# major", "2B"), ("Bbm", "3A"), ("Db", "3B"), ("12b", "12B"), ("G#m", "1A")])
def test_keys_convert_to_camelot(key, camelot):
    assert mixfinder.to_camelot(key) == camelot


def test_the_wheel_wraps_from_twelve_to_one():
    assert mixfinder.key_relation("12A", "1A") == "one step on the wheel"
    assert mixfinder.key_relation("1B", "12B") == "one step on the wheel"
    assert mixfinder.key_relation("8A", "10A") is None
    assert mixfinder.key_relation("8A", "8B") == "relative major/minor"
    assert mixfinder.key_relation("8A", "9B") is None


def test_tempo_allows_six_percent_and_half_or_double_time():
    assert mixfinder.tempo_relation(124, 130) == "tempo within 6%"
    assert mixfinder.tempo_relation(124, 132) is None
    assert mixfinder.tempo_relation(124, 62).startswith("half tempo")
    assert mixfinder.tempo_relation(62, 124).startswith("double tempo")


def test_matches_carry_reasons_and_bad_rows_are_reported():
    rows = [{"title": "A", "bpm": "124", "key": "8A"}, {"title": "B", "bpm": "126", "key": "9A"},
            {"title": "C", "bpm": "124", "key": "3A"}, {"title": "D", "bpm": "fast", "key": "8A"}, {"title": "E", "bpm": "124", "key": "H"}]
    r = mixfinder.run(rows, "A")
    assert [m["title"] for m in r["matches"]] == ["B"]
    assert r["matches"][0]["reasons"] == ["8A → 9A: one step on the wheel", "tempo within 6%"]
    assert len(r["problems"]) == 2


def test_the_set_never_repeats_a_track():
    rows = [{"title": t, "bpm": 124, "key": k} for t, k in [("A", "8A"), ("B", "9A"), ("C", "10A"), ("D", "9B"), ("E", "3A")]]
    s = mixfinder.run(rows, "A")["set"]
    titles = [t["title"] for t in s["order"]]
    assert titles[0] == "A" and len(titles) == len(set(titles))
    assert "E" in s["unplaced"]


def test_lab_endpoints_and_pages_work():
    c = TestClient(app)
    assert c.get("/lab/split").status_code == 200 and c.get("/lab/mix").status_code == 200
    assert c.post("/api/split", json={"people": ["A"], "items": [{"name": "x", "price": "2", "shared_by": ["A"]}]}).json()["total"] == "2.00"
    assert c.post("/api/mix", json={"tracks": "nope"}).json()["ok"] is False
    assert c.post("/api/split", content=b"not json").json()["ok"] is False


# Regression tests for the PR #2 review findings.
@pytest.mark.parametrize("people, items, tax, tip", [
    (["A"], [{"name": "x", "price": "1e30", "shared_by": ["A"]}], "0", "0"),
    (["A"], [{"name": "x", "price": 10**30, "shared_by": ["A"]}], "0", "0"),
    (["A"], [{"name": "x", "price": "9" * 26, "shared_by": ["A"]}], "0", "18"),
    (["A"], ["pizza"], "0", "0"),
    (["A"], {"a": 1}, "0", "0"),
    (5, [{"name": "x", "price": "1", "shared_by": ["A"]}], "0", "0"),
    ("Ana", [{"name": "x", "price": "1", "shared_by": ["A"]}], "0", "0"),
    (["A"], [{"name": "x", "price": "1", "shared_by": 3}], "0", "0"),
    (["A"], [{"name": "x", "price": "1", "shared_by": ["A"]}], "1e3", "0"),
    (["A"], [{"name": "x", "price": "1", "shared_by": ["A"]}], "0", "Infinity"),
    (["A"], [{"name": "x", "price": True, "shared_by": ["A"]}], "0", "0"),
])
def test_review_inputs_return_an_error_not_a_crash(people, items, tax, tip):
    r = fairsplit.split(people, items, tax=tax, tip_percent=tip)
    assert r["ok"] is False and r["error"]


def test_tax_is_echoed_to_the_cent():
    r = fairsplit.split(["A"], [{"name": "x", "price": "5", "shared_by": ["A"]}], tax="5")
    assert r["tax"] == "5.00" and r["total"] == "10.00"


@pytest.mark.parametrize("body", [{"items": ["pizza"], "people": ["A"]}, {"people": 5, "items": []}, {"people": ["A"], "items": {"a": 1}}])
def test_split_endpoint_never_500s(body):
    r = TestClient(app).post("/api/split", json=body)
    assert r.status_code == 200 and r.json()["ok"] is False


def test_exactly_six_percent_is_inside_for_any_bpm():
    assert mixfinder.tempo_relation(120, 127.2) == "tempo within 6%"
    assert mixfinder.tempo_relation(120, 127.3) is None
    assert mixfinder.tempo_relation(128, 120.32) == "tempo within 6%"


def test_one_letter_mode_is_case_sensitive():
    assert mixfinder.to_camelot("CM") == "8B" and mixfinder.to_camelot("Cm") == "5A" and mixfinder.to_camelot("C MINOR") == "5A"


def test_rows_that_are_not_objects_and_duplicate_titles_go_to_problems():
    rows = ["x", None, {"title": "A", "bpm": 120, "key": "8A"}, {"title": "B", "bpm": 121, "key": "8A"},
            {"title": "A", "bpm": 90, "key": "3B"}, {"title": "", "bpm": 120, "key": "9A"}, {"title": "track 6", "bpm": 120, "key": "9A"}]
    r = mixfinder.run(rows, "A")
    assert len(r["problems"]) == 4
    placed = [t["title"] for t in r["set"]["order"]] + r["set"]["unplaced"]
    assert sorted(placed) == ["A", "B", "track 6"]  # every readable track is either placed or listed as unplaced
    assert TestClient(app).post("/api/mix", json={"tracks": ["x", None], "current": "x"}).status_code == 200
