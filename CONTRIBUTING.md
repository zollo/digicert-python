# Contributing

## Setup

```bash
uv sync          # creates .venv with dev dependencies
uv run pytest
```

## Checks (all run in CI)

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest --cov      # coverage must stay at or above 85%
```

## Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org/). The type decides the next
version:

| Commit | Release |
| --- | --- |
| `fix(certcentral): handle empty order list` | patch |
| `feat(tlm): add rules endpoints` | minor |
| `feat!: rename client classes` or a `BREAKING CHANGE:` footer | major (minor while on 0.x) |
| `docs:`, `test:`, `ci:`, `build:`, `chore:`, `refactor:` | no release |

Suggested scopes: `certcentral`, `private-ca`, `tlm`, `http`, `errors`.

PR titles are checked too, since squash merges use the title as the commit message.

## Adding an endpoint

1. Add a method to the right resource class in `src/digicert/<product>/resources.py`,
   using `seg()` for every path parameter.
2. Add a row to `tests/test_endpoints.py` pinning the HTTP method and path, plus a focused
   test if the method builds a request body.
