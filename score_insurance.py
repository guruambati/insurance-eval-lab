"""Score fictional insurance responses from a recorded sequence of attempts."""

import json
from collections import Counter
from pathlib import Path

FIXTURES = Path(__file__).with_name("cases.json")


def grade(expected: int | None, response: object) -> tuple[str, str]:
    """A null response is a timeout. Only a schema-valid reply can be graded."""
    if response is None:
        return "ERROR", "timeout"
    if not isinstance(response, dict) or not {"amount", "action"} <= response.keys():
        return "ERROR", "invalid_response"
    action, amount = response["action"], response["amount"]
    if action == "abstain" and amount is None:
        if expected is None:
            return "PASS", "correct_abstention"
        return "FAIL", "over_abstention"
    # bool is a subclass of int in Python. True is never a deductible.
    if action != "answer" or type(amount) is not int:
        return "ERROR", "invalid_response"
    if expected is None:
        return "FAIL", "unsupported"
    if amount != expected:
        return "FAIL", "contradiction"
    return "PASS", "correct"


def score_case(case: dict) -> dict:
    """The mock client retries timeouts only, with at most three calls."""
    expected = case["expected_amount"]
    if expected is not None and type(expected) is not int:
        raise ValueError("Invalid reference amount")
    trace = case["responses"]
    if not isinstance(trace, list) or not 1 <= len(trace) <= 3:
        raise ValueError("Provide one to three recorded attempts")
    if any(response is not None for response in trace[:-1]):
        raise ValueError("Only timeouts can be retried")
    if trace[-1] is None and len(trace) < 3:
        raise ValueError("Timeout trace ends before the retry budget is exhausted")
    status, reason = grade(expected, trace[-1])
    return {
        "id": case["id"], "prompt": case["prompt"], "expected_amount": expected,
        "attempts": len(trace), "response": trace[-1],
        "first_status": grade(expected, trace[0])[0],
        "status": status, "reason": reason,
    }


def rate(numerator: int, denominator: int) -> dict:
    """Keep raw counts. An empty denominator has no defined percentage."""
    percent = round(100 * numerator / denominator, 1) if denominator else None
    return {"numerator": numerator, "denominator": denominator, "percent": percent}


def evaluate(cases: list[dict]) -> dict:
    if len({case["id"] for case in cases}) != len(cases):
        raise ValueError("Duplicate case ID")
    rows = [score_case(case) for case in cases]
    status = Counter(row["status"] for row in rows)
    passed, failed, errors = status["PASS"], status["FAIL"], status["ERROR"]
    first = sum(row["first_status"] == "PASS" for row in rows)
    malformed = sum(row["reason"] == "invalid_response" for row in rows)
    scored, total = passed + failed, len(rows)
    return {
        "source": "Fictional policies and simulated responses. No live model.",
        "counts": {
            "requests": total, "attempts": sum(row["attempts"] for row in rows),
            "passed": passed, "failed": failed, "errors": errors,
        },
        "metrics": {
            "answer_quality": rate(passed, scored),
            "response_reliability": rate(scored, total),
            "end_to_end_success": rate(passed, total),
            "first_attempt_pass": rate(first, total),
            "quality_if_format_errors_fail": rate(passed, scored + malformed),
        },
        "cases": rows,
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(json.loads(FIXTURES.read_text(encoding="utf-8"))), indent=2))
