"""Command line entry point, called by pre-commit in the commit-msg stage."""

import argparse
import subprocess
from collections.abc import Sequence
from pathlib import Path

from prepend_jira_ticket.message import extract_ticket, prepend_ticket


def get_branch_name() -> str | None:
    """Return the current branch, or None if HEAD is detached or git fails."""
    try:
        result = subprocess.run(
            ["git", "symbolic-ref", "--short", "HEAD"],
            capture_output=True,
            check=True,
            encoding="utf-8",
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.strip()


def update_commit_message_file(path: Path, ticket: str) -> None:
    """Prepend the ticket to the commit message stored in the file."""
    # surrogateescape and newline="" preserve other encodings and line endings.
    message = path.read_text(encoding="utf-8", errors="surrogateescape", newline="")
    new_message = prepend_ticket(message, ticket)
    if new_message != message:
        path.write_text(
            new_message, encoding="utf-8", errors="surrogateescape", newline=""
        )


def main(argv: Sequence[str] | None = None) -> int:
    """Run the hook and return its exit code."""
    parser = argparse.ArgumentParser(
        prog="prepend-jira-ticket",
        description="Prepend the Jira ticket from the branch name to a commit message.",
    )
    parser.add_argument(
        "commit_msg_file", type=Path, help="file containing the commit message"
    )
    args = parser.parse_args(argv)

    branch = get_branch_name()
    ticket = extract_ticket(branch) if branch else None
    if ticket:
        update_commit_message_file(args.commit_msg_file, ticket)
    return 0
