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


def ticket_pattern(projects: Sequence[str] = ()) -> re.Pattern[str]:
    """Return a pattern for tickets of the projects, or of any project if empty."""
    key = "|".join(map(re.escape, projects)) or "[A-Z][A-Z0-9]+"
    return re.compile(rf"(?<![A-Za-z0-9])(?:{key})-[0-9]+")


ANY_TICKET = ticket_pattern()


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


def prepend_ticket(
    message: str,
    ticket: str,
    pattern: re.Pattern[str] = ANY_TICKET,
    comment_prefix: str = DEFAULT_COMMENT_PREFIX,
) -> str:
    """Prepend the ticket to the subject line of a commit message.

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
    lines[subject_index] = f"{ticket}: {subject}"
    return "\n".join(lines)
