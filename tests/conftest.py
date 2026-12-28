"""Fixtures for tests that run the whole graph offline."""

from datetime import timedelta

import pytest

from brief.agents.rank import agent as rank
from brief.config import now
from brief.nodes import gate
from brief.offline import offline_setup
from brief.runner import run_brief


@pytest.fixture
def offline(tmp_path, monkeypatch):
    for key in ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGSMITH_TRACING", "GITHUB_REPOSITORY"):
        monkeypatch.delenv(key, raising=False)
    settings, context = offline_setup(tmp_path)

    def run(run_id, **options):
        return run_brief(settings, run_id, **options, **context)

    return settings, run


@pytest.fixture
def script(monkeypatch):
    """Replace an agent's model: `reply` gets the prompt and the usual offline answer."""

    def patch(agent, reply):
        def ask(context, role, schema, system, user, stub):
            return reply(user, stub())

        monkeypatch.setattr(agent, "ask", ask)

    return patch


@pytest.fixture
def run_on(offline, monkeypatch):
    """Run the brief as if some days ago. Returns its final state."""

    def go(days_ago, run_id=None):
        stamp = now() - timedelta(days=days_ago)
        for module in (rank, gate):
            monkeypatch.setattr(module, "now", lambda: stamp)
        return offline[1](run_id or f"{days_ago} days ago")

    return go
