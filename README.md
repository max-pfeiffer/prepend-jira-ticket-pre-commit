[![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https://raw.githubusercontent.com/max-pfeiffer/prepend-jira-ticket-pre-commit/main/pyproject.toml&logo=python&logoColor=white)](https://www.python.org/)
[![pre-commit](https://img.shields.io/badge/pre--commit-hook-FAB040?logo=pre-commit&logoColor=white)](https://pre-commit.com/)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://docs.astral.sh/uv/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://docs.astral.sh/ruff/)
[![ty](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ty/main/assets/badge/v0.json)](https://docs.astral.sh/ty/)
[![pytest](https://img.shields.io/badge/pytest-0A9EDC?logo=pytest&logoColor=white)](https://docs.pytest.org/)

[![CI](https://github.com/max-pfeiffer/prepend-jira-ticket-pre-commit/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/max-pfeiffer/prepend-jira-ticket-pre-commit/actions/workflows/test.yml)
[![Release Please](https://github.com/max-pfeiffer/prepend-jira-ticket-pre-commit/actions/workflows/release-please.yml/badge.svg?branch=main)](https://github.com/max-pfeiffer/prepend-jira-ticket-pre-commit/actions/workflows/release-please.yml)

# prepend-jira-ticket-pre-commit


A [pre-commit](https://pre-commit.com/) hook that takes the Jira ticket from the current branch name and prepends it to the commit message.

On the branch `feature/ABC-123-login`, `git commit -m "Add login form"` creates the commit `ABC-123: Add login form`.

[Conventional Commits](https://www.conventionalcommits.org/) stay valid, because the ticket is added after the prefix:

| Commit message | Result |
| --- | --- |
| `Add login form` | `ABC-123: Add login form` |
| `feat: add login form` | `feat: [ABC-123] add login form` |
| `feat(api)!: add login form` | `feat(api)!: [ABC-123] add login form` |

The types `build`, `chore`, `ci`, `docs`, `feat`, `fix`, `perf`, `refactor`, `revert`, `style` and `test` are always recognised, in upper or lower case. Any other type is recognised if it has a scope or a `!`, like `wip(api): ...`. Without them, a message like `deps: ...` could be ordinary text and becomes `ABC-123: deps: ...`, unless you [add the type](#add-commit-types).

The commit message is left unchanged if

- the branch name contains no Jira ticket, or HEAD is detached
- the message already mentions a Jira ticket
- the message starts with `Merge commit '`
- the message starts with `fixup!`, `squash!` or `amend!`, so `git rebase --autosquash` keeps working
- the message is empty, so git still aborts the commit

Lines starting with git's comment character (`#` by default) are treated as comments, because the hook cannot tell them apart from the comments git adds. A message like `git commit -m "#42 fix crash"` therefore gets no prefix, and if it also has a body, the prefix ends up there. Start the subject with another character to avoid this.

A ticket is a project key, a hyphen and a number. A project key is an uppercase letter followed by one or more uppercase letters or digits.

## Usage

The hook requires Python 3.13 or newer. Add it to your `.pre-commit-config.yaml`, with `rev` set to a released tag or a commit hash:

<!-- x-release-please-start-version -->

```yaml
repos:
  - repo: https://github.com/max-pfeiffer/prepend-jira-ticket-pre-commit
    rev: v0.2.0
    hooks:
      - id: prepend-jira-ticket
```

<!-- x-release-please-end -->

By default, pre-commit runs the hook with the Python version that pre-commit itself uses. If that is older than 3.13, select another installed version by adding `language_version: python3.13` (or newer) to the hook.

### Limit the hook to your projects

Text like `UTF-8` or `SHA-256` looks exactly like a Jira ticket. List your project keys to avoid mix-ups (recommended):

```yaml
      - id: prepend-jira-ticket
        args: [--project=ABC, --project=XYZ]
```

Tickets of all other projects are then ignored, in the branch name and in the commit message. Project keys containing underscores are only recognised if you list them here.

### Add commit types

If you use other Conventional Commits types, list them:

```yaml
      - id: prepend-jira-ticket
        args: [--commit-type=deps, --commit-type=wip]
```

### Use it with commitlint

List the commitlint hook before this one, so that it checks the message you wrote. Otherwise the ticket can hide a wrongly capitalised description from commitlint. If commitlint also runs in CI, keep in mind that the ticket counts towards its header length limit.

### Install the hook

Install it for the `commit-msg` stage:

```shell
pre-commit install --hook-type commit-msg
```

### Troubleshooting

If git fails, the hook prints a warning and leaves the message unchanged, but never blocks the commit. pre-commit hides the output of successful hooks, so add `verbose: true` to the hook to see the warning.

## Development

The project uses [uv](https://docs.astral.sh/uv/), [ruff](https://docs.astral.sh/ruff/), [ty](https://docs.astral.sh/ty/) and [pytest](https://docs.pytest.org/).

```shell
uv sync             # create the virtual environment
uv run pytest       # run the tests, requires 100% coverage
uv run ty check     # check the types
uv run ruff check   # lint the code
uv run ruff format  # format the code
```

Development uses Python 3.15. To test another supported version, run `uv run --isolated --python 3.13 pytest`.

### Releases

[release-please](https://github.com/googleapis/release-please) creates the releases from the commits on `main`, which must follow [Conventional Commits](https://www.conventionalcommits.org/). It keeps a release pull request open that updates the version and the changelog. Merging it creates the git tag and the GitHub release.

| Commit | Version bump before 1.0.0 | Version bump from 1.0.0 |
| --- | --- | --- |
| `fix: ...` | patch | patch |
| `feat: ...` | minor | minor |
| `feat!: ...` or `BREAKING CHANGE:` footer | minor | major |

## Credits

A modern rewrite of [falkben/pre-commit-prepend-jira-issue](https://github.com/falkben/pre-commit-prepend-jira-issue) by Ben Falk.

## License

[MIT](LICENSE)
