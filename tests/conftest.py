import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

type Git = Callable[..., subprocess.CompletedProcess[str]]


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An empty git repo on branch feature/ABC-123-login, set as the cwd.

    It is isolated from the git config and environment of the developer.
    """
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "no-gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Test")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "test@example.com")

    path = tmp_path / "repo"
    subprocess.run(
        ["git", "init", "-q", "-b", "feature/ABC-123-login", str(path)], check=True
    )
    monkeypatch.chdir(path)
    return path


@pytest.fixture
def git(repo: Path) -> Git:
    """Run git in the test repo."""

    def run(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args], cwd=repo, check=check, capture_output=True, text=True
        )

    return run
