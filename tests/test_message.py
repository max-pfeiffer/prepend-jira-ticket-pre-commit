import pytest

from prepend_jira_ticket.message import (
    SCISSORS_LINE,
    content_lines,
    extract_ticket,
    prepend_ticket,
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("ABC-1111", "ABC-1111"),
        ("ABC-1", "ABC-1"),
        ("AB-1", "AB-1"),
        ("feature/ABC-123-login", "ABC-123"),
        ("a little old lady CDE-123", "CDE-123"),
        ("CDE-123: a little old lady", "CDE-123"),
        ("ABC-1 and DEF-2", "ABC-1"),
        ("ZYX-123-321-ABC", "ZYX-123"),
        ("ZYX-ABC-321-123", "ABC-321"),
        ("", None),
        ("main", None),
        ("A-1111", None),
        ("abc-1111", None),
        ("ABC 1111", None),
        ("ABC-", None),
        ("123-ABC", None),
    ],
)
def test_extract_ticket(text: str, expected: str | None) -> None:
    assert extract_ticket(text) == expected


def test_content_lines_skips_blank_lines_comments_and_scissors_section() -> None:
    message = f"\n# comment\nsubject\n\nbody # 1\n{SCISSORS_LINE}\ndiff --git"
    assert content_lines(message) == [(2, "subject"), (4, "body # 1")]


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        pytest.param("subject", "ABC-1: subject", id="no-newline"),
        pytest.param("subject\n", "ABC-1: subject\n", id="newline"),
        pytest.param("s\n\nbody\n", "ABC-1: s\n\nbody\n", id="body"),
        pytest.param("s\r\n\r\nbody\r\n", "ABC-1: s\r\n\r\nbody\r\n", id="crlf"),
        pytest.param("\n\nsubject\n", "\n\nABC-1: subject\n", id="leading-blanks"),
        pytest.param("# hi\nsubject\n", "# hi\nABC-1: subject\n", id="comment-first"),
        pytest.param(
            "subject\n# On branch XYZ-9\n",
            "ABC-1: subject\n# On branch XYZ-9\n",
            id="ticket-only-in-comment",
        ),
        pytest.param(
            f"subject\n{SCISSORS_LINE}\n+XYZ-9\n",
            f"ABC-1: subject\n{SCISSORS_LINE}\n+XYZ-9\n",
            id="ticket-only-in-diff",
        ),
        pytest.param(
            "Merge branch 'main'\n", "ABC-1: Merge branch 'main'\n", id="merge-branch"
        ),
    ],
)
def test_prepend_ticket(message: str, expected: str) -> None:
    assert prepend_ticket(message, "ABC-1") == expected


@pytest.mark.parametrize(
    "message",
    [
        pytest.param("", id="empty"),
        pytest.param("\n \n", id="blank"),
        pytest.param("# comment\n", id="only-comments"),
        pytest.param(f"{SCISSORS_LINE}\ndiff --git\n", id="only-diff"),
        pytest.param("ABC-1: subject\n", id="same-ticket"),
        pytest.param("XYZ-9 subject\n", id="other-ticket"),
        pytest.param("subject\n\nRefs XYZ-9\n", id="ticket-in-body"),
        pytest.param("Merge commit 'abc123'\n", id="merge-commit"),
    ],
)
def test_prepend_ticket_leaves_message_unchanged(message: str) -> None:
    assert prepend_ticket(message, "ABC-1") == message
