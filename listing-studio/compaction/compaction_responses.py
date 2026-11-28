"""Compaction against the OpenAI Responses API: the server compacts for you.

Illustration, not run in CI: needs an API key and a network call. The default
pane is compaction_langgraph.py; the tested ladder is ladder.py.
"""
from __future__ import annotations

from openai import OpenAI

client = OpenAI()


# --8<-- [start:compaction-provider-responses]
conversation = [{"type": "message", "role": "user", "content": "Ingest the Aldsworth supplier rows."}]

response = client.responses.create(
    model="gpt-6.2-sol",
    input=conversation,
    store=False,
    # Past the threshold the server compacts. The compaction item it returns is
    # opaque: carry it forward unchanged, and check it with a probe on the answers.
    context_management=[{"type": "compaction", "compact_threshold": 200000}],
)
conversation.extend(response.output)
# --8<-- [end:compaction-provider-responses]
