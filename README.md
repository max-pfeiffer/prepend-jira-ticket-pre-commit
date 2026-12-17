# prepend-jira-ticket-pre-commit

A [pre-commit](https://pre-commit.com/) hook that takes the Jira ticket from the current branch name and prepends it to the commit message.

On the branch `feature/ABC-123-login`, `git commit -m "Add login form"` creates the commit `ABC-123: Add login form`.

The commit message is left unchanged if

- the branch name contains no Jira ticket, or HEAD is detached
- the message already mentions a Jira ticket
- the message starts with `Merge commit '`
- the message is empty, so git still aborts the commit

A ticket is two or more uppercase letters, a hyphen and a number.

## Usage

The hook requires Python 3.13 or newer. Add it to your `.pre-commit-config.yaml`, with `rev` set to a released tag or a commit hash:

```yaml
repos:
  - repo: https://github.com/max-pfeiffer/prepend-jira-ticket-pre-commit
    rev: v0.1.0
    hooks:
      - id: prepend-jira-ticket
```

By default, pre-commit runs the hook with the Python version that pre-commit itself uses. If that is older than 3.13, select another installed version by adding `language_version: python3.13` (or newer) to the hook.

Then install it for the `commit-msg` stage:

```shell
pre-commit install --hook-type commit-msg
```

## Development

The project uses [uv](https://docs.astral.sh/uv/), [ty](https://docs.astral.sh/ty/) and [pytest](https://docs.pytest.org/).

```shell
uv sync          # create the virtual environment
uv run pytest    # run the tests, requires 100% coverage
uv run ty check  # check the types
```

Development uses Python 3.15. To test another supported version, run `uv run --isolated --python 3.13 pytest`.

## Credits

A modern rewrite of [falkben/pre-commit-prepend-jira-issue](https://github.com/falkben/pre-commit-prepend-jira-issue) by Ben Falk.

## License

[MIT](LICENSE)
