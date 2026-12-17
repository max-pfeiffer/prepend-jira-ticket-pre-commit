"""Pure functions for finding tickets in and adding them to commit messages."""

import re

TICKET_PATTERN = re.compile(r"[A-Z]{2,}-[0-9]+")
COMMENT_PREFIX = "#"
# Git drops this line and everything below it, e.g. the diff of `git commit -v`.
SCISSORS_LINE = "# ------------------------ >8 ------------------------"


def extract_ticket(text: str) -> str | None:
    """Return the first Jira ticket in the text, or None if there is none."""
    match = TICKET_PATTERN.search(text)
    return match.group() if match else None


def content_lines(message: str) -> list[tuple[int, str]]:
    """Return the non-blank lines git will keep, with their line indexes."""
    lines: list[tuple[int, str]] = []
    for index, line in enumerate(message.split("\n")):
        if line.rstrip() == SCISSORS_LINE:
            break
        if line.strip() and not line.startswith(COMMENT_PREFIX):
            lines.append((index, line))
    return lines


def prepend_ticket(message: str, ticket: str) -> str:
    """Prepend the ticket to the subject line of a commit message.

    The message is returned unchanged if it is empty, is a "Merge commit"
    message or already mentions a ticket. Comments are always left in place,
    because git needs them to clean up the message after the hook has run.
    """
    content = content_lines(message)
    if not content:
        return message

    subject_index, subject = content[0]
    if subject.startswith("Merge commit '"):
        return message
    if any(extract_ticket(line) for _, line in content):
        return message

    lines = message.split("\n")
    lines[subject_index] = f"{ticket}: {subject}"
    return "\n".join(lines)
