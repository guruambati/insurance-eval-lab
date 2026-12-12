"""Regression tests for classifications, trace integrity and denominators."""

import json

import pytest

from score_insurance import FIXTURES, evaluate, grade, score_case


@pytest.fixture
def cases():
    return json.loads(FIXTURES.read_text(encoding="utf-8"))


@pytest.mark.parametrize("expected, response, outcome", [
    (500, {"action": "answer", "amount": 500}, ("PASS", "correct")),
    (0, {"action": "answer", "amount": 0}, ("PASS", "correct")),
    (None, {"action": "abstain", "amount": None}, ("PASS", "correct_abstention")),
    (200, {"action": "answer", "amount": 300}, ("FAIL", "contradiction")),
    (None, {"action": "answer", "amount": 500}, ("FAIL", "unsupported")),
    (1000, {"action": "abstain", "amount": None}, ("FAIL", "over_abstention")),
    (900, None, ("ERROR", "timeout")),
])
def test_grade(expected, response, outcome):
    assert grade(expected, response) == outcome


@pytest.mark.parametrize("bad", [
    True, {}, {"action": "answer"}, {"amount": 100},
    {"action": "answer", "amount": True},
    {"action": "answer", "amount": "three hundred"},
    {"action": "answer", "amount": 300.0},
    {"action": "abstain", "amount": 300},
    {"action": "other", "amount": None},
])
def test_contract_errors_are_separate(bad):
    assert grade(300, bad) == ("ERROR", "invalid_response")


def test_complete_run(cases):
    report = evaluate(cases)
    assert report["counts"] == {
        "requests": 10, "attempts": 13, "passed": 5, "failed": 3, "errors": 2,
    }
    assert {k: tuple(v.values()) for k, v in report["metrics"].items()} == {
        "answer_quality": (5, 8, 62.5),
        "response_reliability": (8, 10, 80.0),
        "end_to_end_success": (5, 10, 50.0),
        "first_attempt_pass": (4, 10, 40.0),
        "quality_if_format_errors_fail": (5, 9, 55.6),
    }


def test_recovery_counts_once(cases):
    rows = {row["id"]: row for row in evaluate(cases)["cases"]}
    recovered = rows["TC006"]
    assert recovered["first_status"] == "ERROR"
    assert recovered["status"] == "PASS"
    assert recovered["attempts"] == 2
    assert rows["TC007"]["reason"] == "timeout"
    assert rows["TC008"]["reason"] == "invalid_response"


def test_removing_retry_success_changes_end_to_end(cases):
    next(row for row in cases if row["id"] == "TC006")["responses"] = [None] * 3
    metrics = evaluate(cases)["metrics"]
    assert metrics["first_attempt_pass"]["percent"] == 40
    assert metrics["end_to_end_success"]["percent"] == 40
    assert metrics["response_reliability"]["percent"] == 70
    assert metrics["answer_quality"]["percent"] == 57.1


def test_no_usable_answers(cases):
    metrics = evaluate([c for c in cases if c["id"] in ("TC007", "TC008")])["metrics"]
    assert metrics["answer_quality"]["percent"] is None
    assert metrics["end_to_end_success"]["percent"] == 0
    assert metrics["quality_if_format_errors_fail"]["percent"] == 0


def test_empty_run():
    assert all(item["percent"] is None for item in evaluate([])["metrics"].values())


def test_no_duplicate_ids(cases):
    with pytest.raises(ValueError, match="Duplicate"):
        evaluate(cases + cases[:1])


@pytest.mark.parametrize("trace", [[], [None], [None] * 4, [{}, None], [
    {"action": "answer", "amount": 0}, {"action": "answer", "amount": 500},
]])
def test_reject_invalid_attempt_history(cases, trace):
    with pytest.raises(ValueError):
        score_case({**cases[0], "responses": trace})
