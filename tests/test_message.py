import pytest

from prepend_jira_ticket.message import (
    CONVENTIONAL_COMMIT_TYPES,
    CUT_LINE,
    add_ticket_to_subject,
    content_lines,
    conventional_commit_pattern,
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
        pytest.param(
            "feat: s\n\nfix: body\n\nBREAKING CHANGE: x\n",
            "feat: [ABC-1] s\n\nfix: body\n\nBREAKING CHANGE: x\n",
            id="conventional",
        ),
        pytest.param("feat: s\r\n", "feat: [ABC-1] s\r\n", id="conventional-crlf"),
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
        pytest.param("feat: [ABC-1] subject\n", id="conventional-ticket"),
        pytest.param("feat(ABC-1): subject\n", id="ticket-in-scope"),
        pytest.param("subject\n\nRefs XYZ-9\n", id="ticket-in-body"),
        pytest.param("Merge commit 'abc123'\n", id="merge-commit"),
        pytest.param("fixup! subject\n", id="fixup"),
        pytest.param("squash! subject\n", id="squash"),
        pytest.param("amend! subject\n", id="amend"),
    ],
)
def test_prepend_ticket_leaves_message_unchanged(message: str) -> None:
    assert prepend_ticket(message, "ABC-1") == message


@pytest.mark.parametrize("commit_type", CONVENTIONAL_COMMIT_TYPES)
@pytest.mark.parametrize("suffix", ["", "!", "(api)", "(api)!"])
def test_add_ticket_to_conventional_subject(commit_type: str, suffix: str) -> None:
    prefix = f"{commit_type}{suffix}:"
    result = add_ticket_to_subject(f"{prefix} add login", "ABC-1")
    assert result == f"{prefix} [ABC-1] add login"


@pytest.mark.parametrize(
    ("subject", "expected"),
    [
        pytest.param("Feat: x", "Feat: [ABC-1] x", id="capitalized"),
        pytest.param("FIX(API)!: x", "FIX(API)!: [ABC-1] x", id="uppercase"),
        pytest.param("fix(my api/v2): x", "fix(my api/v2): [ABC-1] x", id="scope"),
        pytest.param("fix:x", "fix: [ABC-1] x", id="no-space"),
        pytest.param("fix:   x", "fix: [ABC-1] x", id="many-spaces"),
        pytest.param("wip(api): x", "wip(api): [ABC-1] x", id="other-type-scope"),
        pytest.param("wip!: x", "wip!: [ABC-1] x", id="other-type-breaking"),
        pytest.param("wip(a)!: x", "wip(a)!: [ABC-1] x", id="other-type-both"),
        pytest.param("my-type2!: x", "my-type2!: [ABC-1] x", id="other-type-chars"),
        pytest.param("revert: feat: x", "revert: [ABC-1] feat: x", id="revert"),
    ],
)
def test_add_ticket_to_unusual_conventional_subject(
    subject: str, expected: str
) -> None:
    assert add_ticket_to_subject(subject, "ABC-1") == expected


@pytest.mark.parametrize(
    "subject",
    [
        "add login",
        "fix the login: part 2",
        "feature: x",
        "prefix: x",
        "note: x",
        "deps: x",
        "call main(argv): x",
        "wip(): x",
        "feat : x",
        "feat(): x",
        "feat:",
        "feat: ",
        "[feat]: x",
    ],
)
def test_add_ticket_to_other_subject(subject: str) -> None:
    assert add_ticket_to_subject(subject, "ABC-1") == f"ABC-1: {subject}"


@pytest.mark.parametrize(
    ("subject", "expected"),
    [
        ("deps: x", "deps: [ABC-1] x"),
        ("Deps(npm)!: x", "Deps(npm)!: [ABC-1] x"),
        ("wip: x", "wip: [ABC-1] x"),
        ("feat: x", "feat: [ABC-1] x"),
        ("note: x", "ABC-1: note: x"),
        ("deps-dev: x", "ABC-1: deps-dev: x"),
    ],
)
def test_add_ticket_to_subject_with_extra_types(subject: str, expected: str) -> None:
    pattern = conventional_commit_pattern(["deps", "wip"])
    assert add_ticket_to_subject(subject, "ABC-1", pattern) == expected


def test_prepend_ticket_ignores_tickets_not_matching_the_pattern() -> None:
    message = prepend_ticket("Use UTF-8\n", "ABC-1", ticket_pattern(["ABC"]))
    assert message == "ABC-1: Use UTF-8\n"


def test_prepend_ticket_with_custom_comment_prefix() -> None:
    message = prepend_ticket(
        "#42 fix\n; On branch ABC-1\n", "ABC-1", comment_prefix=";"
    )
    assert message == "ABC-1: #42 fix\n; On branch ABC-1\n"
