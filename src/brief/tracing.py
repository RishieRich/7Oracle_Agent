"""Observability. Langfuse switches on when its two keys are set. LangSmith needs no code at all:
set LANGSMITH_TRACING=true and LANGSMITH_API_KEY and LangChain reports by itself."""

import os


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
