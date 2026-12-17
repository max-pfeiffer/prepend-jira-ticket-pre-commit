import pytest

from prepend_jira_ticket.message import (
    CUT_LINE,
    content_lines,
    extract_ticket,
    prepend_ticket,
    ticket_pattern,
)

SCISSORS_LINE = f"# {CUT_LINE}"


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
        ("feature/AB2-123-x", "AB2-123"),
        ("feature/X2AB-12", "X2AB-12"),
        ("feature_ABC-123_login", "ABC-123"),
        ("fixABC-123", None),
        ("2AB-12", None),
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


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("ABC-1", "ABC-1"),
        ("MY_PROJ-2", "MY_PROJ-2"),
        ("UTF-8 in ABC-1", "ABC-1"),
        ("UTF-8", None),
        ("XABC-1", None),
        ("ABCD-1", None),
    ],
)
def test_extract_ticket_of_projects(text: str, expected: str | None) -> None:
    assert extract_ticket(text, ticket_pattern(["ABC", "MY_PROJ"])) == expected


def test_content_lines_with_custom_comment_prefix() -> None:
    message = f"# subject\n// comment\n{SCISSORS_LINE}\n// {CUT_LINE}\ndiff --git"
    assert content_lines(message, "//") == [(0, "# subject"), (2, SCISSORS_LINE)]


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
        pytest.param("fixup! subject\n", id="fixup"),
        pytest.param("squash! subject\n", id="squash"),
        pytest.param("amend! subject\n", id="amend"),
    ],
)
def test_prepend_ticket_leaves_message_unchanged(message: str) -> None:
    assert prepend_ticket(message, "ABC-1") == message


def test_prepend_ticket_ignores_tickets_not_matching_the_pattern() -> None:
    message = prepend_ticket("Use UTF-8\n", "ABC-1", ticket_pattern(["ABC"]))
    assert message == "ABC-1: Use UTF-8\n"


def test_prepend_ticket_with_custom_comment_prefix() -> None:
    message = prepend_ticket(
        "#42 fix\n; On branch ABC-1\n", "ABC-1", comment_prefix=";"
    )
    assert message == "ABC-1: #42 fix\n; On branch ABC-1\n"
