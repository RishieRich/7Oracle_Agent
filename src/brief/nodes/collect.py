"""Code node: read every feed."""

from langgraph.runtime import Runtime

from brief.state import Context, RunState
from brief.tools.feeds import collect


def node(state: RunState, runtime: Runtime[Context]):
    context = runtime.context
    settings = context.settings
    candidates, health, window = collect(settings.sources, settings.pipeline, fetch=context.fetch_feed)
    return {"candidates": candidates, "health": health, "window_days": window}
