"""The same pause with the Anthropic Messages API as a plain loop: when the model
emits a set_price tool_use block and the gate says "ask", the loop does not run
the tool. It stops with the request saved; a later call resumes the same block ID.

Illustration, not run in CI: needs the anthropic package and an API key. It
reuses the tested ApprovalStore and price_step.
"""
from __future__ import annotations

import json

import anthropic

from .pause_resume import ApprovalStore, Effects, price_step

client = anthropic.Anthropic()
MODEL = "claude-sonnet-5-5"


# --8<-- [start:hitl-anthropic]
def tool_result(block_id: str, outcome) -> dict:
    return {"type": "tool_result", "tool_use_id": block_id,
            "content": json.dumps(outcome.as_tool_result()),
            "is_error": outcome.status != "applied"}  # a rejection reason reaches the model


def run_until_pause(store: ApprovalStore, tools: list, user_text: str, requester: str):
    messages = [{"role": "user", "content": user_text}]
    response = client.messages.create(model=MODEL, max_tokens=1024, tools=tools, messages=messages)
    for block in response.content:
        if block.type != "tool_use" or block.name != "set_price":
            continue  # first set_price call only; several gated calls need one request per id
        outcome = price_step(store, block.id, requester, block.input, Effects())
        messages.append({"role": "assistant", "content": response.content})
        if outcome.status == "paused":
            return {"paused": block.id, "messages": messages}  # return to the caller
        messages.append({"role": "user", "content": [tool_result(block.id, outcome)]})
        return client.messages.create(model=MODEL, max_tokens=1024, tools=tools, messages=messages)
    return response  # no set_price call: nothing to gate


def resume_after_decision(store, block_id, messages, args, requester, tools):
    # The caller kept messages and args from the paused call; the store holds the decision.
    outcome = price_step(store, block_id, requester, args, Effects())
    if outcome.status == "paused":
        return {"paused": block_id, "messages": messages}
    messages = messages + [{"role": "user", "content": [tool_result(block_id, outcome)]}]
    return client.messages.create(model=MODEL, max_tokens=1024, tools=tools, messages=messages)
# --8<-- [end:hitl-anthropic]
