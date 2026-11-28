"""Compaction with LangGraph (the default the chapter shows): LangChain's
SummarizationMiddleware is rung 3 of the ladder, run inside the agent loop.

Illustration, not run in CI: needs an API key and a network call. The raw-SDK
variants are compaction_responses.py (OpenAI Responses) and
compaction_anthropic.py (Anthropic Messages). The tested ladder is ladder.py.
"""
from __future__ import annotations

from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware


# --8<-- [start:compaction-provider-langgraph]
agent = create_agent(
    model="openai:gpt-6.2-sol",
    tools=[],  # the ingest tools go here
    middleware=[
        SummarizationMiddleware(
            model="openai:gpt-6.2-sol",  # the model that writes the summary
            trigger=("tokens", 4000),    # compact when the window passes this
            keep=("messages", 20),       # keep the most recent messages as they are
        ),
    ],
)
# --8<-- [end:compaction-provider-langgraph]
