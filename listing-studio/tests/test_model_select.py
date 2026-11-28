"""Tests for the which-model chapter (8.2) companion code. Offline, fakes only."""
import os
import py_compile

import pytest

from model_select.compare import choose, compare, score
from model_select.config import STEP_MODELS, model_for

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, "..", "model_select")

CASES = [("desk", "Office Desks"), ("bunk bed", "Kids Beds"), ("phone case", "Phone Cases")]
TRUTH = dict(CASES)


def fake(wrong: set[str]):
    return lambda p: "Misc" if p in wrong else TRUTH[p]


def test_model_for_each_step_and_unknown_fails_loudly():
    for step, model in STEP_MODELS.items():
        assert model_for(step) == model
    with pytest.raises(KeyError):
        model_for("not_a_step")


def test_score_is_share_correct():
    assert score(fake({"bunk bed"}), CASES) == pytest.approx(2 / 3)


def test_compare_scores_every_model():
    clients = {"a": fake(set()), "b": fake({"bunk bed", "phone case"})}
    assert compare(clients, CASES) == {"a": 1.0, "b": pytest.approx(1 / 3)}


def test_trace_failing_cheap_model_loses_to_current():
    assert choose({"A": 1.0, "B": 1 / 3}, {"A": 4, "B": 1}, "A", 1.0) == "A"


def test_cheaper_qualifier_wins():
    assert choose({"A": 1.0, "C": 1.0}, {"A": 4, "C": 2}, "A", 1.0) == "C"


def test_cost_tie_keeps_current():
    assert choose({"A": 1.0, "C": 1.0}, {"A": 4, "C": 4}, "A", 1.0) == "A"


def test_pricier_higher_scorer_loses_when_cheaper_clears():
    assert choose({"A": 0.9, "C": 1.0}, {"A": 1, "C": 3}, "A", 0.9) == "A"


def test_upgrade_by_raising_the_bar():
    assert choose({"A": 0.9, "C": 1.0}, {"A": 1, "C": 3}, "A", 1.0) == "C"


def test_nothing_qualifies_returns_none():
    assert choose({"A": 0.2, "C": 0.3}, {"A": 1, "C": 1}, "A", 0.9) is None


def test_retirement_drops_current_from_scores():
    assert choose({"C": 1.0, "D": 1.0}, {"C": 3, "D": 2}, "A", 1.0) == "D"


def test_first_pick_with_no_current():
    assert choose({"A": 1.0, "C": 1.0}, {"A": 4, "C": 2}, None, 1.0) == "C"


@pytest.mark.parametrize(
    "fname",
    ["model_select_langgraph.py", "model_select_responses.py", "model_select_example.py"],
)
def test_illustrations_compile(fname):
    py_compile.compile(os.path.join(PKG, fname), doraise=True)
