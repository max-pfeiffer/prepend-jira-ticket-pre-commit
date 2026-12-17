"""Command line entry point, called by pre-commit in the commit-msg stage."""

import argparse
import re
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from prepend_jira_ticket.message import (
    ANY_TICKET,
    DEFAULT_COMMENT_PREFIX,
    DEFAULT_COMMIT_PATTERN,
    conventional_commit_pattern,
    extract_ticket,
    prepend_ticket,
    ticket_pattern,
)


def warn(message: str) -> None:
    """Print a warning to stderr."""
    print(f"prepend-jira-ticket: warning: {message}", file=sys.stderr)


def run_git(*args: str) -> str | None:
    """Return the output of a git command, or None if there is none.

    Unexpected failures print a warning, but never block the commit.
    """
    try:
        result = subprocess.run(
            ["git", *args],
            capture_output=True,
            check=False,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as error:
        warn(f"could not run git: {error}")
        return None
    # The git commands used here exit with 1 if the requested value is not set.
    if result.returncode not in (0, 1):
        warn(f"git {args[0]} failed: {result.stderr.strip()}")
    return result.stdout if result.returncode == 0 else None


def get_branch_name() -> str | None:
    """Return the current branch, or None if HEAD is detached or git fails."""
    branch = run_git("symbolic-ref", "--quiet", "--short", "HEAD")
    return branch.strip() if branch else None


def get_comment_prefix() -> str:
    """Return the prefix git uses for comment lines in commit messages."""
    # core.commentString is an alias of core.commentChar. The last one set wins.
    # With --null, entries look like "core.commentchar\n;\0".
    config = run_git(
        "config", "--null", "--get-regexp", r"^core\.comment(char|string)$"
    )
    if not config:
        return DEFAULT_COMMENT_PREFIX
    prefix = config.removesuffix("\0").split("\0")[-1].partition("\n")[2]
    # "auto" is deprecated. Git uses the default unless the message contains it.
    if prefix.lower() in ("", "auto"):
        return DEFAULT_COMMENT_PREFIX
    return prefix


def update_commit_message_file(
    path: Path,
    ticket: str,
    pattern: re.Pattern[str] = ANY_TICKET,
    commit_pattern: re.Pattern[str] = DEFAULT_COMMIT_PATTERN,
) -> None:
    """Prepend the ticket to the commit message stored in the file."""
    # surrogateescape and newline="" preserve other encodings and line endings.
    message = path.read_text(encoding="utf-8", errors="surrogateescape", newline="")
    new_message = prepend_ticket(
        message, ticket, pattern, get_comment_prefix(), commit_pattern
    )
    if new_message != message:
        path.write_text(
            new_message, encoding="utf-8", errors="surrogateescape", newline=""
        )


def project_key(value: str) -> str:
    """Validate a Jira project key given on the command line."""
    if not re.fullmatch(r"[A-Z][A-Z0-9_]+", value):
        raise argparse.ArgumentTypeError(
            f"{value!r} is not a Jira project key, expected something like ABC"
        )
    return value


def commit_type(value: str) -> str:
    """Validate a conventional commit type given on the command line."""
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", value):
        raise argparse.ArgumentTypeError(
            f"{value!r} is not a commit type, expected something like deps"
        )
    return value


def main(argv: Sequence[str] | None = None) -> int:
    """Run the hook and return its exit code."""
    parser = argparse.ArgumentParser(
        prog="prepend-jira-ticket",
        description="Prepend the Jira ticket from the branch name to a commit message.",
    )
    parser.add_argument(
        "--project",
        action="append",
        default=[],
        type=project_key,
        metavar="KEY",
        dest="projects",
        help="only recognise tickets of this Jira project, can be repeated",
    )
    parser.add_argument(
        "--commit-type",
        action="append",
        default=[],
        type=commit_type,
        metavar="TYPE",
        dest="commit_types",
        help="also recognise this conventional commit type, can be repeated",
    )
    parser.add_argument(
        "commit_msg_file", type=Path, help="file containing the commit message"
    )
    args = parser.parse_args(argv)

    pattern = ticket_pattern(args.projects)
    branch = get_branch_name()
    ticket = extract_ticket(branch, pattern) if branch else None
    if ticket:
        commit_pattern = conventional_commit_pattern(args.commit_types)
        update_commit_message_file(
            args.commit_msg_file, ticket, pattern, commit_pattern
        )
    return 0
