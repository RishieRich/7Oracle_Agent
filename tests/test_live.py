"""Spec 006: the live site."""

import os
import shutil
import subprocess

import pytest
import yaml

from brief.config import ROOT

BRIEF = yaml.safe_load((ROOT / ".github/workflows/daily.yml").read_text(encoding="utf-8"))["jobs"]["brief"]
STEPS = BRIEF["steps"]


def upload_step() -> dict:
    return next(step for step in STEPS if "VERCEL_TOKEN" in step.get("env", {}))


@pytest.fixture
def upload(tmp_path):
    """Run the real upload script with a stand-in `npx` that records its arguments."""
    if not shutil.which("bash"):
        pytest.skip("needs bash")
    fake, calls = tmp_path / "npx", tmp_path / "calls"
    fake.write_text(f'#!/bin/sh\necho "$@" >> "{calls}"\n')
    fake.chmod(0o755)

    def go(**secrets):
        env = {"PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}", **secrets}
        done = subprocess.run(
            ["bash", "-e", "-c", upload_step()["run"]], env=env, capture_output=True, text=True
        )
        return done, calls.read_text().split() if calls.exists() else []

    return go


@pytest.mark.spec("L1")
def test_the_saved_edition_is_uploaded(upload):
    done, arguments = upload(VERCEL_TOKEN="t", VERCEL_ORG_ID="o", VERCEL_PROJECT_ID="p")
    assert done.returncode == 0
    assert arguments[-4:] == ["deploy", "docs", "--prod", "--yes"]
    saved = next(n for n, step in enumerate(STEPS) if "git push" in step.get("run", ""))
    assert saved < STEPS.index(upload_step())


@pytest.mark.spec("L2")
@pytest.mark.parametrize("secrets", [{}, {"VERCEL_TOKEN": "t"}])
def test_without_the_secrets_the_upload_is_skipped(upload, secrets):
    done, arguments = upload(**secrets)
    assert done.returncode == 0 and "::notice::" in done.stdout and arguments == []


@pytest.mark.spec("L3")
def test_each_step_gets_only_its_own_keys():
    workflows = "".join(p.read_text(encoding="utf-8") for p in (ROOT / ".github/workflows").glob("*.yml"))
    assert workflows.count("secrets.VERCEL_TOKEN") == 1
    assert "env" not in BRIEF  # keys set for the whole job would reach the upload too
    assert set(upload_step()["env"]) == {"VERCEL_TOKEN", "VERCEL_ORG_ID", "VERCEL_PROJECT_ID"}
    assert "--token" not in upload_step()["run"]  # arguments can show up in logs


@pytest.mark.spec("L4")
def test_a_page_has_a_link_preview_and_an_icon(offline):
    settings, run = offline
    run("one")
    page = (settings.docs_dir / "index.html").read_text(encoding="utf-8")
    for tag in ('property="og:title"', 'property="og:description"', 'rel="icon" href="data:'):
        assert tag in page


@pytest.mark.spec("L5")
def test_no_key_reaches_a_page(offline, monkeypatch):
    for key in ("GEMINI_API_KEY", "GROQ_API_KEY", "VERCEL_TOKEN"):
        monkeypatch.setenv(key, "planted-secret")
    settings, run = offline
    run("one")
    written = [*settings.docs_dir.iterdir(), *settings.data_dir.iterdir()]
    assert written and not any("planted-secret" in path.read_text(encoding="utf-8") for path in written)
