"""Tests for the controlling-cost chapter (8.4) companion code. Offline, stdlib only."""
from cost.budget import run_with_budget
from cost.cascade import cascade
from cost.prompt import build_prompt, prefix_hash

CTX = "Catalog: NV-ALDSWORTH-DM, denim jacket.\n"


def test_prefix_stable_when_only_dynamic_parts_change():
    a = build_prompt(CTX, "Listing A", "2026-11-28T10:00")
    b = build_prompt(CTX, "Listing B", "2026-11-28T10:05")
    assert a != b
    assert prefix_hash(a) == prefix_hash(b)


def test_timestamp_in_the_prefix_breaks_it():
    def bad(now: str) -> str:  # the mistake: dynamic content placed first
        return f"Time: {now}\n" + build_prompt(CTX, "L", "x")

    assert prefix_hash(bad("10:00")) != prefix_hash(bad("10:05"))


def test_cascade_keeps_cheap_answer_when_check_passes():
    r = cascade("t", lambda t: "good", lambda t: "strong", lambda a: a == "good")
    assert (r.model, r.escalated, r.cost) == ("cheap", False, 1)


def test_cascade_escalates_when_check_fails():
    calls = []

    def strong(t):
        calls.append(t)
        return "strong answer"

    r = cascade("t", lambda t: "bad", strong, lambda a: a == "good")
    assert (r.answer, r.escalated, r.cost) == ("strong answer", True, 6)
    assert len(calls) == 1


def test_budget_guard_stops_at_budget():
    allowances = []

    def step(i, allowance):
        allowances.append(allowance)
        return (f"draft {i}", 400, False)

    r = run_with_budget(step, max_tokens=1000, reserve=400)
    assert (r.status, r.steps, r.tokens_used, r.answer) == (
        "budget_exceeded", 2, 800, "draft 2"
    )
    # Step three is refused: 200 left is under the 400 reserve.
    assert allowances == [1000, 600]


def test_budget_guard_finishes_within_budget():
    r = run_with_budget(lambda i, allowance: ("ok", 100, i == 2), max_tokens=1000)
    assert (r.status, r.steps, r.answer) == ("done", 2, "ok")


def test_budget_guard_step_cap():
    r = run_with_budget(
        lambda i, allowance: (f"draft {i}", 1, False), max_tokens=10**6, max_steps=5
    )
    assert (r.status, r.steps, r.answer) == ("budget_exceeded", 5, "draft 5")


def test_budget_guard_never_done_over_limit():
    r = run_with_budget(lambda i, allowance: ("big", 1000, True), max_tokens=500)
    assert (r.status, r.steps, r.tokens_used, r.answer) == (
        "budget_exceeded", 1, 1000, ""
    )


def test_budget_guard_zero_budget_calls_nothing():
    calls = []
    r = run_with_budget(lambda i, allowance: calls.append(i) or ("x", 1, True), max_tokens=0)
    assert (r.status, r.steps, r.tokens_used, r.answer) == ("budget_exceeded", 0, 0, "")
    assert calls == []
