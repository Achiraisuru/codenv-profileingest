# Contributing

Bug reports, suggestions and pull requests are welcome.

## Issues

Search the [existing issues](https://github.com/Achiraisuru/codenv-profileingest/issues)
before opening a new one.

- **Bugs:** include the steps to reproduce, the expected and actual results, and
  any relevant logs. Remove API keys, connection strings and personal data first.
- **Features:** describe the problem you want to solve. For large changes, open an
  issue before writing code.

Do not report security vulnerabilities in an issue. Follow the
[security policy](SECURITY.md) instead.

## Development setup

Fork and clone the repository, then install the dependencies with
[uv](https://docs.astral.sh/uv/getting-started/installation/):

```bash
uv sync
```

The tests need no credentials. To run the API itself, follow the
[quick start](README.md#quick-start).

## Checks

CI runs these checks on every pull request. Run them locally first:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest --cov=src --cov-report=term-missing --cov-fail-under=80
```

## Pull requests

- Create a branch from `main`, and keep each pull request to one change.
- Add or update tests for changes in behaviour.
- Use fakes for Gemini and the database in tests.
- Include an Alembic migration when the database models change.
- Update the README when setup, configuration or the API changes.
- Explain what changed and why in the description.

## License

By contributing, you agree that your contributions are licensed under the
[MIT License](LICENSE).
