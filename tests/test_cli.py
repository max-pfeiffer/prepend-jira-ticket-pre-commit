import os
import runpy
from pathlib import Path

import pytest
from conftest import Git

from prepend_jira_ticket.cli import (
    get_branch_name,
    get_comment_prefix,
    main,
    update_commit_message_file,
)


@pytest.fixture
def message_file(tmp_path: Path) -> Path:
    path = tmp_path / "COMMIT_EDITMSG"
    path.write_bytes(b"subject\n")
    return path


@pytest.mark.usefixtures("repo")
def test_get_branch_name() -> None:
    assert get_branch_name() == "feature/ABC-123-login"


def test_get_branch_name_detached_head(
    git: Git, capsys: pytest.CaptureFixture[str]
) -> None:
    git("commit", "--allow-empty", "-m", "initial")
    git("checkout", "--detach")
    assert get_branch_name() is None
    assert capsys.readouterr().err == ""


def test_get_branch_name_outside_repo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "missing"))
    assert get_branch_name() is None
    assert "warning: git symbolic-ref failed: fatal:" in capsys.readouterr().err


def test_main_git_not_installed(
    message_file: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    assert main([str(message_file)]) == 0
    assert message_file.read_text() == "subject\n"
    assert "warning: could not run git" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("config", "expected"),
    [
        pytest.param([], "#", id="default"),
        pytest.param([("core.commentChar", ";")], ";", id="char"),
        pytest.param([("core.commentString", "//")], "//", id="string"),
        pytest.param(
            [("core.commentChar", ";"), ("core.commentString", "//")],
            "//",
            id="last-one-wins",
        ),
        pytest.param([("core.commentChar", "auto")], "#", id="auto"),
        pytest.param([("core.commentChar", "")], "#", id="empty"),
    ],
)
def test_get_comment_prefix(
    git: Git, config: list[tuple[str, str]], expected: str
) -> None:
    for name, value in config:
        git("config", name, value)
    assert get_comment_prefix() == expected


@pytest.mark.parametrize(
    ("before", "after"),
    [
        pytest.param(b"subject\n", b"ABC-1: subject\n", id="ascii"),
        pytest.param("Grüße 🎉\n".encode(), "ABC-1: Grüße 🎉\n".encode(), id="utf-8"),
        pytest.param(b"Gr\xfc\xdfe\n", b"ABC-1: Gr\xfc\xdfe\n", id="latin-1"),
        pytest.param(b"a\r\n\r\nb\r\n", b"ABC-1: a\r\n\r\nb\r\n", id="crlf"),
    ],
)
def test_update_commit_message_file(
    message_file: Path, before: bytes, after: bytes
) -> None:
    message_file.write_bytes(before)
    update_commit_message_file(message_file, "ABC-1")
    assert message_file.read_bytes() == after


def test_update_commit_message_file_does_not_write_unchanged_message(
    message_file: Path,
) -> None:
    message_file.write_bytes(b"XYZ-9: subject\n")
    os.utime(message_file, (0, 0))
    update_commit_message_file(message_file, "ABC-1")
    assert message_file.read_bytes() == b"XYZ-9: subject\n"
    assert message_file.stat().st_mtime == 0


@pytest.mark.usefixtures("repo")
def test_main_prepends_ticket(
    message_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([str(message_file)]) == 0
    assert message_file.read_text() == "ABC-123: subject\n"
    assert capsys.readouterr().err == ""


def test_main_with_projects(git: Git, message_file: Path) -> None:
    git("checkout", "-b", "UTF-8-fix-for-XYZ-9")
    message_file.write_text("Use UTF-8\n")
    assert main(["--project=ABC", "--project=XYZ", str(message_file)]) == 0
    assert message_file.read_text() == "XYZ-9: Use UTF-8\n"


@pytest.mark.usefixtures("repo")
def test_main_branch_of_other_project(message_file: Path) -> None:
    assert main(["--project=XYZ", str(message_file)]) == 0
    assert message_file.read_text() == "subject\n"


@pytest.mark.parametrize("key", ["abc", "ABC-1", "A", "ABC,XYZ", ""])
def test_main_rejects_invalid_project(
    key: str, message_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as error:
        main([f"--project={key}", str(message_file)])
    assert error.value.code == 2
    assert "is not a Jira project key" in capsys.readouterr().err


@pytest.mark.usefixtures("repo")
@pytest.mark.parametrize("subject", ["deps: x", "wip: x", "feat: x"])
def test_main_with_commit_types(message_file: Path, subject: str) -> None:
    message_file.write_text(f"{subject}\n")
    args = ["--commit-type=deps", "--commit-type=wip", str(message_file)]
    assert main(args) == 0
    assert message_file.read_text() == subject.replace(": ", ": [ABC-123] ") + "\n"


@pytest.mark.parametrize("value", ["deps:", "deps(npm)", "deps,wip", "2", ""])
def test_main_rejects_invalid_commit_type(
    value: str, message_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as error:
        main([f"--commit-type={value}", str(message_file)])
    assert error.value.code == 2
    assert "is not a commit type" in capsys.readouterr().err


def test_main_branch_without_ticket(git: Git, message_file: Path) -> None:
    git("checkout", "-b", "no-ticket")
    assert main([str(message_file)]) == 0
    assert message_file.read_text() == "subject\n"


def test_main_detached_head(git: Git, message_file: Path) -> None:
    git("commit", "--allow-empty", "-m", "initial")
    git("checkout", "--detach")
    assert main([str(message_file)]) == 0
    assert message_file.read_text() == "subject\n"


def test_main_requires_commit_message_file(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as error:
        main([])
    assert error.value.code == 2
    assert "commit_msg_file" in capsys.readouterr().err


@pytest.mark.usefixtures("repo")
def test_run_as_module(message_file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.argv", ["prepend-jira-ticket", str(message_file)])
    with pytest.raises(SystemExit) as error:
        runpy.run_module("prepend_jira_ticket", run_name="__main__")
    assert error.value.code == 0
    assert message_file.read_text() == "ABC-123: subject\n"
