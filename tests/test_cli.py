import runpy
from pathlib import Path

import pytest
from conftest import Git

from prepend_jira_ticket.cli import (
    get_branch_name,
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


def test_get_branch_name_detached_head(git: Git) -> None:
    git("commit", "--allow-empty", "-m", "initial")
    git("checkout", "--detach")
    assert get_branch_name() is None


def test_get_branch_name_outside_repo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "missing"))
    assert get_branch_name() is None


def test_get_branch_name_git_not_installed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    assert get_branch_name() is None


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
    message_file.chmod(0o444)
    update_commit_message_file(message_file, "ABC-1")
    assert message_file.read_bytes() == b"XYZ-9: subject\n"


@pytest.mark.usefixtures("repo")
def test_main_prepends_ticket(message_file: Path) -> None:
    assert main([str(message_file)]) == 0
    assert message_file.read_text() == "ABC-123: subject\n"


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
