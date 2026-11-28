"""On-demand compaction against the Anthropic Messages API (beta).

Illustration, not run in CI: needs an API key and a network call. The default
pane is compaction_langgraph.py; the tested ladder is ladder.py.
"""
from __future__ import annotations

import anthropic

client = anthropic.Anthropic()


# --8<-- [start:compaction-provider-anthropic]
messages = [
    {"role": "user", "content": "Read supplier row 11."},
    {"role": "assistant", "content": [
        {"type": "tool_use", "id": "toolu_11", "name": "read_row", "input": {"row": 11}}]},
    # Every tool_use needs its tool_result in the next user turn, or the API rejects the request.
    {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "toolu_11", "content": "row 11: field1=value11-1"}]},
]

response = client.beta.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=4096,
    betas=["compact-2026-09-04"],
    messages=messages,
    compaction={"type": "summarize"},
)
if response.stop_reason == "compaction":
    # Replay the block exactly as returned, signature included: an edited block is a 400.
    messages = [{"role": "assistant", "content": response.content}]
# --8<-- [end:compaction-provider-anthropic]
