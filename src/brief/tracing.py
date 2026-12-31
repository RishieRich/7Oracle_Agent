"""Observability. Langfuse switches on when its two keys are set. LangSmith needs no code at all:
set LANGSMITH_TRACING=true and LANGSMITH_API_KEY and LangChain reports by itself."""

import os
from collections import defaultdict

from langchain_core.callbacks import UsageMetadataCallbackHandler


class Usage(UsageMetadataCallbackHandler):
    """Tokens per model, and which models answered in each step. A backup is named only if it did the work."""

    def __init__(self):
        super().__init__()
        self.steps, self.calls = defaultdict(UsageMetadataCallbackHandler), {}

    def on_chat_model_start(self, serialized, messages, *, run_id, metadata=None, **kwargs):
        self.calls[run_id] = (metadata or {}).get("langgraph_node")

    def on_llm_end(self, response, *, run_id, **kwargs):
        super().on_llm_end(response, **kwargs)
        if step := self.calls.pop(run_id, None):
            self.steps[step].on_llm_end(response)

    def models(self) -> dict[str, list[str]]:
        return {step: sorted(used.usage_metadata) for step, used in self.steps.items()}


def langfuse_on() -> bool:
    return bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))


def callbacks() -> list:
    if not langfuse_on():
        return []
    from langfuse.langchain import CallbackHandler

    return [CallbackHandler()]


def flush() -> None:
    if langfuse_on():
        from langfuse import get_client

        get_client().flush()
