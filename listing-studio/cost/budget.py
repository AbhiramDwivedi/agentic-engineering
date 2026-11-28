"""Per-run budget guard: the loop stops when the run has spent its tokens."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass
class RunResult:
    status: str  # "done" or "budget_exceeded"
    steps: int
    tokens_used: int
    answer: str = ""


# --8<-- [start:cost-budget]
def run_with_budget(
    step: Callable[[int, int], tuple[str, int, bool]],
    max_tokens: int,
    max_steps: int = 20,
    reserve: int = 1,
) -> RunResult:
    """Call step(i, allowance) -> (output, tokens_spent, finished) inside what is left."""
    used, latest = 0, ""
    for i in range(1, max_steps + 1):
        allowance = max_tokens - used
        if allowance < reserve:  # too little left to start a step
            return RunResult("budget_exceeded", i - 1, used, latest)
        output, spent, finished = step(i, allowance)
        used += spent
        if spent > allowance:  # the step broke its allowance: discard its output
            return RunResult("budget_exceeded", i, used, latest)
        latest = output  # keep the work done so far
        if finished:
            return RunResult("done", i, used, output)
    return RunResult("budget_exceeded", max_steps, used, latest)
# --8<-- [end:cost-budget]
