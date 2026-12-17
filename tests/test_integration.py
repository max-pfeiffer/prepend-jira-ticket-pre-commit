"""Run the installed console script as a commit-msg hook of a real git repo."""

import shlex
import sysconfig
from pathlib import Path

import pytest
from conftest import Git


@pytest.fixture(autouse=True)
def installed_hook(repo: Path) -> None:
    install_hook(repo)


def install_hook(repo: Path, *args: str) -> None:
    script = Path(sysconfig.get_path("scripts")) / "prepend-jira-ticket"
    hook = repo / ".git" / "hooks" / "commit-msg"
    hook.parent.mkdir(exist_ok=True)
    command = shlex.join([str(script), *args])
    hook.write_text(f'#!/bin/sh\nexec {command} "$1"\n')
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


def test_conventional_commit(git: Git) -> None:
    git("commit", "--allow-empty", "-m", "feat(api)!: subject", "-m", "body")
    git("commit", "--allow-empty", "--amend", "--no-edit")
    assert last_message(git) == "feat(api)!: [ABC-123] subject\n\nbody"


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


@pytest.mark.parametrize("comment_char", ["#", ";", "auto"])
@pytest.mark.parametrize("options", [[], ["--verbose"]])
def test_editor_commit_with_comment_char(
    repo: Path,
    git: Git,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    comment_char: str,
    options: list[str],
) -> None:
    set_editor(
        tmp_path,
        monkeypatch,
        '{ echo subject; cat "$1"; } > "$1.new" && mv "$1.new" "$1"',
    )
    git("config", "core.commentChar", comment_char)
    (repo / "file.txt").write_text("XYZ-9\n")
    git("add", "file.txt")
    git("commit", *options)
    assert last_message(git) == "ABC-123: subject"


def test_fixup_commit_can_be_autosquashed(
    git: Git, monkeypatch: pytest.MonkeyPatch
) -> None:
    git("checkout", "-b", "main")
    git("commit", "--allow-empty", "-m", "root")
    git("commit", "--allow-empty", "-m", "subject")
    git("checkout", "-b", "ABC-123")
    git("commit", "--allow-empty", "--fixup", "HEAD")
    assert last_message(git) == "fixup! subject"

    monkeypatch.setenv("GIT_SEQUENCE_EDITOR", "true")
    git("rebase", "--interactive", "--autosquash", "--keep-empty", "HEAD~2")
    assert git("log", "--format=%s").stdout.split() == ["subject", "root"]


@pytest.mark.parametrize(
    ("branch", "expected"),
    [("feature/AB2-123-x", "AB2-123: subject"), ("X2AB-12", "X2AB-12: subject")],
)
def test_project_key_with_digits(git: Git, branch: str, expected: str) -> None:
    git("checkout", "-b", branch)
    git("commit", "--allow-empty", "-m", "subject")
    assert last_message(git) == expected


def test_project_option(repo: Path, git: Git) -> None:
    install_hook(repo, "--project=ABC")
    git("commit", "--allow-empty", "-m", "Use UTF-8 encoding")
    assert last_message(git) == "ABC-123: Use UTF-8 encoding"


def test_commit_type_option(repo: Path, git: Git) -> None:
    install_hook(repo, "--commit-type=deps")
    git("commit", "--allow-empty", "-m", "deps: bump x")
    assert last_message(git) == "deps: [ABC-123] bump x"
