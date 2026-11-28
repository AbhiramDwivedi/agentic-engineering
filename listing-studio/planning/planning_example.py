"""The planner call against the Anthropic Messages API. Illustration, not
run in CI: needs an API key. Same planner_fn seam as planning_langgraph.py;
the validation and the replan cap live in plan.py and execute.py, unchanged.
"""
from __future__ import annotations

import anthropic

from .plan import Plan, planner_prompt

client = anthropic.Anthropic()


# --8<-- [start:plan-anthropic]
def planner_fn(goal: str, done: list[str], failure: str | None) -> Plan:
    reply = client.messages.parse(
        model="claude-sonnet-5-5",
        max_tokens=1024,
        messages=[{"role": "user", "content": planner_prompt(goal, done, failure)}],
        output_format=Plan,
    )
    return reply.parsed_output
# --8<-- [end:plan-anthropic]
