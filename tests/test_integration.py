"""Run the installed console script as a commit-msg hook of a real git repo."""

import shlex
import sysconfig
from pathlib import Path

import pytest
from conftest import Git


@pytest.fixture(autouse=True)
def installed_hook(repo: Path) -> None:
    script = Path(sysconfig.get_path("scripts")) / "prepend-jira-ticket"
    hook = repo / ".git" / "hooks" / "commit-msg"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text(f'#!/bin/sh\nexec {shlex.quote(str(script))} "$1"\n')
    hook.chmod(0o755)


def set_editor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str) -> None:
    editor = tmp_path / "editor"
    editor.write_text(f"#!/bin/sh\n{command}\n")
    editor.chmod(0o755)
    monkeypatch.setenv("GIT_EDITOR", shlex.quote(str(editor)))


def last_message(git: Git) -> str:
    return git("log", "-1", "--format=%B").stdout.strip()


def test_commit(git: Git) -> None:
    git("commit", "--allow-empty", "-m", "subject", "-m", "body")
    assert last_message(git) == "ABC-123: subject\n\nbody"


def test_amend_does_not_prepend_twice(git: Git) -> None:
    git("commit", "--allow-empty", "-m", "subject")
    git("commit", "--allow-empty", "--amend", "--no-edit")
    assert last_message(git) == "ABC-123: subject"


def test_verbose_commit_does_not_leak_diff(
    repo: Path, git: Git, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_editor(
        tmp_path,
        monkeypatch,
        '{ echo subject; cat "$1"; } > "$1.new" && mv "$1.new" "$1"',
    )
    (repo / "file.txt").write_text("XYZ-9\n")
    git("add", "file.txt")
    git("commit", "--verbose")
    assert last_message(git) == "ABC-123: subject"


def test_empty_message_still_aborts_commit(
    git: Git, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_editor(tmp_path, monkeypatch, "exit 0")
    result = git("commit", "--allow-empty", check=False)
    assert result.returncode != 0
    assert "empty commit message" in result.stderr
