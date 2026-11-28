"""One campaign session of the Repricer, relaunched until the task list is done.

Offline and local: the agent is any callable, the state lives in one JSON file.
The agent never gets the file. It gets a detached copy of a task brief and returns a
candidate and the tokens it spent; only this module writes completion records, and only
after an acceptance check passes. The copy is not an execution boundary.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import Callable


def _replace(src: str, dst: str, tries: int = 5) -> None:
    """os.replace, retried briefly: on Windows a scanner can hold the fresh temp file."""
    for i in range(tries):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(0.05 * (i + 1))


# --8<-- [start:campaign-progress]
@dataclass
class Progress:
    """Everything a fresh session needs to know. The context window holds none of it."""
    tasks: list[str]                                          # SKUs the campaign must reprice
    done: dict[str, dict] = field(default_factory=dict)       # sku -> accepted candidate (code-written)
    attempts: dict[str, int] = field(default_factory=dict)    # sku -> failed attempts so far
    failures: dict[str, dict] = field(default_factory=dict)   # sku -> latest failure record
    spent: int = 0                                            # cumulative tokens across relaunches
    escalations: list[dict] = field(default_factory=list)     # items waiting for a human

    def pending(self) -> list[str]:
        stuck = {e["sku"] for e in self.escalations}
        return [t for t in self.tasks if t not in self.done and t not in stuck]


def load_progress(path: str, tasks: list[str]) -> Progress:
    """Read the progress file at startup; first launch seeds it from the task list."""
    if not os.path.exists(path):
        return Progress(tasks=list(tasks))
    with open(path, encoding="utf-8") as f:
        return Progress(**json.load(f))


def save_progress(path: str, p: Progress) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(p.__dict__, f, indent=2)
    _replace(tmp, path)  # a crash mid-write never leaves a half file
# --8<-- [end:campaign-progress]


# --8<-- [start:campaign-budget]
@dataclass
class Budget:
    """A cap on the whole campaign, not on one session. `spent` is restored from the file."""
    cap: int
    max_attempts: int = 3

    def left(self, p: Progress) -> int:
        return self.cap - p.spent
# --8<-- [end:campaign-budget]


# --8<-- [start:campaign-accept]
def accept_reprice(sku: str, candidate: dict, floor_cents: int, max_move: float,
                   current_cents: int) -> str | None:
    """The acceptance check: code decides whether a task is done, never the agent.
    Returns None on a pass, or the reason for the failure."""
    price = candidate.get("price_cents")
    if candidate.get("sku") != sku:
        return "wrong sku"
    if isinstance(price, bool) or not isinstance(price, int):
        return "price not integer cents"
    if price < floor_cents:
        return "below floor"
    if abs(price - current_cents) > current_cents * max_move:
        return "move exceeds max"
    return None
# --8<-- [end:campaign-accept]


@dataclass
class SessionResult:
    stopped: str  # "complete" | "budget" | "stuck" | "step_limit"
    steps: int = 0


# (sku, task brief) -> (candidate, tokens). The brief is a detached copy, not an execution
# boundary; the tokens come from the provider adapter's read of the API usage, never from the candidate.
Agent = Callable[[str, dict], tuple[dict, int]]
Check = Callable[[str, dict], str | None]  # None passes; a string is the failure reason


# --8<-- [start:campaign-session]
def run_session(path: str, tasks: list[str], agent: Agent, check: Check,
                budget: Budget, max_steps: int = 20) -> SessionResult:
    p = load_progress(path, tasks)                       # 1. resume from the file, not from memory
    for sku, cand in list(p.done.items()):               # 2. recheck accepted work against today's data
        reason = check(sku, cand)
        if reason is not None:
            del p.done[sku]
            p.failures[sku] = {"operation": "revalidate", "reason": reason, "candidate": cand,
                               "retryable": p.attempts.get(sku, 0) < budget.max_attempts,
                               "budget_left": budget.left(p)}
    save_progress(path, p)
    steps = 0
    while steps < max_steps:                             # 3. stop condition: steps
        todo = p.pending()
        if not todo:
            return SessionResult("complete" if not p.escalations else "stuck", steps)
        if budget.left(p) <= 0:                          # 4. stop condition: cumulative budget
            save_progress(path, p)
            return SessionResult("budget", steps)
        sku = todo[0]
        brief = json.loads(json.dumps({"sku": sku, "last_failure": p.failures.get(sku),
                                       "budget_left": budget.left(p)}))  # one task, a detached copy
        candidate, tokens = agent(sku, brief)
        steps += 1
        p.spent += max(0, int(tokens))                   # 5. spend is saved before the check can raise
        save_progress(path, p)
        reason = check(sku, candidate)
        if reason is None:                               # 6. only code writes completion
            p.done[sku] = candidate
            p.failures.pop(sku, None)
        else:
            p.attempts[sku] = p.attempts.get(sku, 0) + 1
            p.failures[sku] = {"operation": "reprice", "reason": reason, "candidate": candidate,
                               "retryable": p.attempts[sku] < budget.max_attempts,
                               "budget_left": budget.left(p)}
            if p.attempts[sku] >= budget.max_attempts:   # 7. give up loudly, hand to a human
                p.escalations.append({**p.failures[sku], "sku": sku, "attempts": p.attempts[sku]})
        save_progress(path, p)
    return SessionResult("step_limit", steps)
# --8<-- [end:campaign-session]
