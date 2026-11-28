"""Repeat trials, report a rate with an error bar, refuse to call noise a win."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

from .cases import EvalCase
from .graders import grade_attributes


# --8<-- [start:evals-harness]
@dataclass(frozen=True)
class Rate:
    mean: float
    low: float
    high: float
    scores: tuple[float, ...] = ()   # per-case pass fractions


# Student's t at 97.5% for df 1..30 (the stdlib has no quantile); 1.96 beyond.
T975 = (12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
        2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086,
        2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042)


def interval(xs: list[float], lo: float, hi: float) -> tuple[float, float, float]:
    """Mean and 95% interval from the standard error across the items."""
    n = len(xs)
    mean = sum(xs) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in xs) / (n - 1))
    half = (T975[n - 2] if n <= 31 else 1.96) * sd / math.sqrt(n)
    return mean, max(lo, mean - half), min(hi, mean + half)


def run_eval(system: Callable[[EvalCase], dict], cases: list[EvalCase],
             trials: int = 5) -> Rate:
    """Pass rate over cases; each case scores its pass fraction over `trials` runs."""
    scores = [
        sum(grade_attributes(c, system(c)).passed for _ in range(trials)) / trials
        for c in cases
    ]
    return Rate(*interval(scores, 0.0, 1.0), tuple(scores))


def paired_difference(a: Rate, b: Rate) -> Rate:
    """Per-case b - a with its interval: both versions ran the same cases."""
    if not a.scores or len(a.scores) != len(b.scores):
        raise ValueError("need the same non-empty cases scored for both versions")
    diffs = [y - x for x, y in zip(a.scores, b.scores)]
    return Rate(*interval(diffs, -1.0, 1.0), tuple(diffs))


def compare(a: Rate, b: Rate) -> str:
    """Call a winner only when the interval on the per-case difference excludes zero."""
    d = paired_difference(a, b)
    if d.low > 0:
        return "b is better"
    if d.high < 0:
        return "a is better"
    return "not distinguishable"
# --8<-- [end:evals-harness]
