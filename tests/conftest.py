"""Fixtures for tests that run the whole graph offline."""

import pytest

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
