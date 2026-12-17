"""Pure functions for finding tickets in and adding them to commit messages."""

import re
from collections.abc import Sequence

DEFAULT_COMMENT_PREFIX = "#"
# Git drops this line and everything below it, e.g. the diff of `git commit -v`.
# In a commit message the line starts with the comment prefix and a space.
CUT_LINE = "------------------------ >8 ------------------------"
# `git rebase --autosquash` needs these at the start of the subject.
AUTOSQUASH_PREFIXES = ("fixup! ", "squash! ", "amend! ")
MERGE_COMMIT_PREFIX = "Merge commit '"
# The types of @commitlint/config-conventional.
CONVENTIONAL_COMMIT_TYPES = (
    "build",
    "chore",
    "ci",
    "docs",
    "feat",
    "fix",
    "perf",
    "refactor",
    "revert",
    "style",
    "test",
)


def ticket_pattern(projects: Sequence[str] = ()) -> re.Pattern[str]:
    """Return a pattern for tickets of the projects, or of any project if empty."""
    key = "|".join(map(re.escape, projects)) or "[A-Z][A-Z0-9]+"
    return re.compile(rf"(?<![A-Za-z0-9])(?:{key})-[0-9]+")


def conventional_commit_pattern(extra_types: Sequence[str] = ()) -> re.Pattern[str]:
    """Return a pattern for conventional commit prefixes followed by a description.

    The specification allows any type. But without a scope or breaking change
    marker, only known types match, because "note: ..." may be ordinary text.
    """
    known_types = "|".join(map(re.escape, (*CONVENTIONAL_COMMIT_TYPES, *extra_types)))
    any_type = r"[a-z][a-z0-9_-]*(?=[(!])"
    return re.compile(
        rf"((?:{known_types}|{any_type})(?:\([^()]+\))?!?:)\s*(?=\S)",
        re.IGNORECASE,  # required by the specification
    )


ANY_TICKET = ticket_pattern()
DEFAULT_COMMIT_PATTERN = conventional_commit_pattern()


def extract_ticket(text: str, pattern: re.Pattern[str] = ANY_TICKET) -> str | None:
    """Return the first Jira ticket in the text, or None if there is none."""
    match = pattern.search(text)
    return match.group() if match else None


def content_lines(
    message: str, comment_prefix: str = DEFAULT_COMMENT_PREFIX
) -> list[tuple[int, str]]:
    """Return the non-blank lines git will keep, with their line indexes."""
    lines: list[tuple[int, str]] = []
    for index, line in enumerate(message.split("\n")):
        if line.rstrip() == f"{comment_prefix} {CUT_LINE}":
            break
        if line.strip() and not line.startswith(comment_prefix):
            lines.append((index, line))
    return lines


def add_ticket_to_subject(
    subject: str, ticket: str, commit_pattern: re.Pattern[str] = DEFAULT_COMMIT_PATTERN
) -> str:
    """Add the ticket to a subject line, after its conventional commit prefix."""
    match = commit_pattern.match(subject)
    if match:
        return f"{match.group(1)} [{ticket}] {subject[match.end() :]}"
    return f"{ticket}: {subject}"


def prepend_ticket(
    message: str,
    ticket: str,
    pattern: re.Pattern[str] = ANY_TICKET,
    comment_prefix: str = DEFAULT_COMMENT_PREFIX,
    commit_pattern: re.Pattern[str] = DEFAULT_COMMIT_PATTERN,
) -> str:
    """Add the ticket to the subject line of a commit message.

    The message is returned unchanged if it is empty, is a "Merge commit" or
    autosquash message or already mentions a ticket. Comments are always left in
    place, because git needs them to clean up the message after the hook has run.
    """
    content = content_lines(message, comment_prefix)
    if not content:
        return message

    subject_index, subject = content[0]
    if subject.startswith((MERGE_COMMIT_PREFIX, *AUTOSQUASH_PREFIXES)):
        return message
    if any(extract_ticket(line, pattern) for _, line in content):
        return message

    lines = message.split("\n")
    lines[subject_index] = add_ticket_to_subject(subject, ticket, commit_pattern)
    return "\n".join(lines)
