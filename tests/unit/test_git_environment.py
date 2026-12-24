"""tests/conftest.py drops git's location variables, so a test repository is never the real one."""

from __future__ import annotations

import os
import runpy
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.stage_23

CONFTEST = Path(__file__).resolve().parents[1] / "conftest.py"


def test_a_hooks_git_dir_never_reaches_a_test_repository(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """As in a commit hook of a linked worktree: GIT_DIR and GIT_INDEX_FILE name the real repo."""
    real, throwaway = tmp_path / "real", tmp_path / "throwaway"
    for repo in (real, throwaway):
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
    monkeypatch.setenv("GIT_DIR", str(real / ".git"))
    monkeypatch.setenv("GIT_INDEX_FILE", str(real / ".git" / "index"))

    runpy.run_path(str(CONFTEST))

    assert not {"GIT_DIR", "GIT_INDEX_FILE"} & set(os.environ)
    found = subprocess.run(
        ["git", "rev-parse", "--absolute-git-dir"],
        cwd=throwaway,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    assert Path(found) == (throwaway / ".git").resolve()
