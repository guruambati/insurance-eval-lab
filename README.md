# Insurance evaluation lab

[![Insurance evaluations](https://github.com/guruambati/insurance-eval-lab/actions/workflows/test.yml/badge.svg)](https://github.com/guruambati/insurance-eval-lab/actions/workflows/test.yml)

How often does a policyholder get the right deductible on the first try? A good answer score can hide timeouts, retries and malformed replies.

This small, deterministic Python benchmark uses **10 fictional policy questions** and scripted responses. It checks the evaluator and its reporting rules. No insurer data, live model or API key is involved.

[Try the interactive lab](https://guru-ambati.opal-knoll-9178.chatgpt.site/#lab) · [Scorer](score_insurance.py) · [Fixtures](cases.json) · [Tests](test_score_insurance.py)

## One run, four questions

The runner makes 13 attempts for 10 requests. Five cases pass, three fail and two end in errors. Each request counts once in the final results.

| Measure | Question | Calculation |
| --- | --- | --- |
| Answer quality | How many valid responses were correct? | 5 / 8 = **62.5%** |
| Response reliability | How often did a request produce a response that met the schema? | 8 / 10 = **80%** |
| End-to-end success | How often was the final result correct, including retries? | 5 / 10 = **50%** |
| First-attempt pass rate | How often was the first result correct? | 4 / 10 = **40%** |

Here, reliability means the share of requests with a usable final response. A schema-valid wrong answer counts as usable. An empty denominator returns null.

## Cases worth inspecting

- **TC003 and TC009** — Neither policy gives a reference amount. Declining to guess passes. Inventing a $500 deductible fails.
- **TC006** — The first attempt times out. The next returns $750, so final success rises by 10 percentage points. A retry never creates an extra case.
- **TC007** — Three timeouts exhaust the attempt budget. The error counts against reliability and end-to-end success.
- **TC008** — The words “three hundred” express the right amount but violate the integer contract. I track the schema error separately to isolate answer quality. Treating this as a wrong answer instead gives 5 / 9 = **55.6%**.

## Reproduce the report

Use Python 3.10 or later. The scorer needs only the standard library. Run these commands from the repository root.

```sh
python score_insurance.py
python -m pip install "pytest>=8,<10"
python -m pytest -q
```

Each item in the fixture contains an ordered list of responses. A null entry means a timeout. Only timeouts can be retried, up to three attempts in total. The scorer rejects duplicate IDs and impossible retry histories.

## What the tests protect

The tests cover correct answers, appropriate abstention, contradictions, unsupported claims, unnecessary refusals, malformed outputs and exhausted retries. A regression test removes the successful retry to check that end-to-end success drops to 40% while first-attempt performance stays fixed.

This is a scoring example. Ten intentionally selected cases cannot estimate how a deployed model performs on real claims.
