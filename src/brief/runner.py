"""One run: build the context, attach tracing, and checkpoint every step."""

from langchain_core.callbacks import UsageMetadataCallbackHandler
from langgraph.checkpoint.sqlite import SqliteSaver

from brief import tracing
from brief.config import Settings, now
from brief.graph import build
from brief.state import Context


def new_run_id() -> str:
    return now().strftime("%Y%m%d-%H%M%S")


def run_brief(settings: Settings, run_id: str, *, resume: bool = False, **context) -> dict:
    """Returns the final state. `resume` continues a stopped run from its last checkpoint."""
    settings.state_dir.mkdir(parents=True, exist_ok=True)
    usage = UsageMetadataCallbackHandler()
    config = {
        "configurable": {"thread_id": run_id},
        "callbacks": [usage, *tracing.callbacks()],
        "max_concurrency": settings.pipeline["concurrency"],
        "run_name": "frontier-brief",
        "metadata": {"run_id": run_id, "langfuse_session_id": run_id},
    }
    context.setdefault("max_calls", settings.pipeline["max_model_calls"])
    try:
        with SqliteSaver.from_conn_string(str(settings.state_dir / "checkpoints.sqlite")) as saver:
            start = None if resume else {"run_id": run_id}
            return build(saver).invoke(start, config, context=Context(settings, usage=usage, **context))
    finally:
        tracing.flush()
