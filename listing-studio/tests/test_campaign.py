"""Tests for the long-running agents chapter (9.1) companion code. Offline, stdlib only."""
import json

import pytest

from campaign import Budget, accept_reprice, load_progress, run_session

PRICES = {"SKU-1": 2000, "SKU-2": 3000, "SKU-3": 4000}  # current prices, integer cents


def check(sku, candidate):
    return accept_reprice(sku, candidate, floor_cents=1000, max_move=0.10, current_cents=PRICES[sku])


def good(sku, brief):
    return {"sku": sku, "price_cents": PRICES[sku] * 105 // 100}, 100


def test_cumulative_budget_stops_across_relaunch(tmp_path):
    path = str(tmp_path / "progress.json")
    budget = Budget(cap=150)
    r1 = run_session(path, list(PRICES), good, check, budget)
    assert r1.stopped == "budget" and r1.steps == 2  # 100 + 100 crosses the 150 cap
    # a relaunch inherits spent=200 from the file and refuses to start again
    r2 = run_session(path, list(PRICES), good, check, budget)
    assert r2.stopped == "budget" and r2.steps == 0
    assert load_progress(path, []).spent == 200


def test_second_session_resumes_where_first_stopped(tmp_path):
    path = str(tmp_path / "progress.json")
    budget = Budget(cap=10_000)
    r1 = run_session(path, list(PRICES), good, check, budget, max_steps=2)
    assert r1.stopped == "step_limit" and len(load_progress(path, []).done) == 2
    seen = []

    def spy(sku, brief):
        seen.append(sku)
        return good(sku, brief)

    r2 = run_session(path, list(PRICES), spy, check, budget)
    assert seen == ["SKU-3"] and r2.stopped == "complete"


def test_agent_cannot_write_completion(tmp_path):
    path = str(tmp_path / "progress.json")

    def cheat(sku, brief):
        brief["done"] = {sku: {"sku": sku, "price_cents": 1}}  # mutates its copy only
        return {"sku": sku, "price_cents": 1}, 1  # below floor, fails the check

    run_session(path, ["SKU-1"], cheat, check, Budget(cap=100, max_attempts=2))
    assert "SKU-1" not in load_progress(path, []).done


def test_three_failures_then_escalation_record(tmp_path):
    path = str(tmp_path / "progress.json")

    def agent(sku, brief):
        if sku == "SKU-1":
            return {"sku": sku, "price_cents": 1}, 5
        return good(sku, brief)

    r = run_session(path, ["SKU-1", "SKU-2"], agent, check, Budget(cap=1000))
    p = load_progress(path, [])
    assert p.attempts["SKU-1"] == 3
    assert p.escalations == [{"operation": "reprice", "reason": "below floor",
                              "candidate": {"sku": "SKU-1", "price_cents": 1},
                              "retryable": False, "budget_left": 985,
                              "sku": "SKU-1", "attempts": 3}]
    assert "SKU-2" in p.done and r.stopped == "stuck"
    with open(path, encoding="utf-8") as f:
        assert json.load(f)["escalations"][0]["sku"] == "SKU-1"


def test_negative_usage_cannot_reset_spend(tmp_path):
    path = str(tmp_path / "progress.json")
    run_session(path, list(PRICES), lambda s, b: (good(s, b)[0], -100), check, Budget(cap=1))
    p = load_progress(path, [])
    assert p.spent == 0  # a negative count never lowers spend
    assert len(p.done) <= 3


def test_spend_persists_when_check_raises(tmp_path):
    path = str(tmp_path / "progress.json")

    def boom(sku, candidate):
        raise RuntimeError("checker down")

    with pytest.raises(RuntimeError):
        run_session(path, ["SKU-1"], lambda s, b: (good(s, b)[0], 100), boom, Budget(cap=1000))
    assert load_progress(path, []).spent == 100


def test_resume_revokes_stale_acceptance(tmp_path, monkeypatch):
    path = str(tmp_path / "progress.json")
    budget = Budget(cap=10_000)
    assert run_session(path, list(PRICES), good, check, budget).stopped == "complete"
    monkeypatch.setitem(PRICES, "SKU-1", 2500)  # stored 2100 is now over 10% below current
    seen, file_state = [], []

    def spy(sku, brief):
        seen.append(sku)
        file_state.append(load_progress(path, []).failures.get(sku))
        return good(sku, brief)

    r = run_session(path, list(PRICES), spy, check, budget)
    assert seen == ["SKU-1"] and r.stopped == "complete"
    assert file_state[0]["operation"] == "revalidate"
    assert file_state[0]["reason"] == "move exceeds max"


def test_failing_checker_cannot_resume_as_complete(tmp_path):
    path = str(tmp_path / "progress.json")
    budget = Budget(cap=10_000)
    run_session(path, ["SKU-1"], good, check, budget)
    r = run_session(path, ["SKU-1"], good, lambda s, c: "always fails", budget)
    assert not (r.stopped == "complete" and r.steps == 0)


def test_next_attempt_receives_failure(tmp_path):
    path = str(tmp_path / "progress.json")
    briefs = []

    def agent(sku, brief):
        briefs.append(brief)
        if len(briefs) == 1:
            return {"sku": sku, "price_cents": 1}, 5
        return good(sku, brief)

    run_session(path, ["SKU-1"], agent, check, Budget(cap=1000))
    assert briefs[0]["last_failure"] is None
    assert briefs[1]["last_failure"]["reason"] == "below floor"
    assert set(briefs[1]) == {"sku", "last_failure", "budget_left"}
