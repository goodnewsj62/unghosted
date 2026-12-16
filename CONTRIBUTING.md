# Contributing

1. Fork and clone the repo.
2. Run `git config core.hooksPath .githooks` to turn on the check that blocks private files and keys. `unghosted setup` also does this.
3. Make your change with a test.
4. In `backend/`, run `uv run pytest`. Then open a pull request.

## Rules

- **Module boundaries** are described in [docs/architecture.md](docs/architecture.md) and checked by a test.
- **No real personal data** in code, tests, examples, issues or screenshots. Use made-up people and `example.com`.
- **Nothing user-specific in code.** If people would want different values, make it a setting.
- **No automatic sending or submitting.** Pull requests that add it will not be merged.
- **No live services in tests.**

Commits show your email address. If you would rather hide it, GitHub offers a no-reply address under Settings > Emails.
