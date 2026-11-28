"""The editing pass with LangGraph's model interface (the default pane).

Illustration, not run in CI: needs an API key and a network call. It plugs
into the tested polish_checked (polish.py); only the model call changes per
provider, not the fidelity diff.
"""
from __future__ import annotations

from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, SystemMessage

from .polish import polish_checked

llm = init_chat_model("openai:gpt-6.2-sol")

# --8<-- [start:assembly-langgraph]
EDIT_PROMPT = (
    "Edit for one consistent voice. Reword only. Do not add, remove or change "
    "any number, name or [src:...] marker. Return the full text."
)


def edit_fn(text: str) -> str:
    msg = llm.invoke([SystemMessage(EDIT_PROMPT), HumanMessage(text)])
    # Chat Completions reports "finish_reason" ("stop" when done); the
    # Responses API reports "status" ("completed"). Refuse anything else.
    meta = msg.response_metadata
    finish = meta.get("finish_reason") or meta.get("status")
    if finish not in ("stop", "completed"):
        raise RuntimeError(
            f"editing pass did not finish ({finish}); keep the unpolished text"
        )
    return msg.content


# polished, problems = polish_checked(edit_fn, assembled.text)
# --8<-- [end:assembly-langgraph]
