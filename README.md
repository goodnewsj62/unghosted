# unghosted

Find contract roles, reach the right people and keep track of every application.

**Status: early.** Only the setup works today. Job discovery comes next.

## The idea

Applying for jobs takes hours and often ends in silence. unghosted aims to do the slow parts and leave the decisions to you:

1. **Discover** jobs from public company job boards.
2. **Score** them against your profile, with contract roles first.
3. **Research** the company and find someone worth contacting.
4. **Draft** messages and application answers using only facts you wrote.
5. **Show** you one short queue of things that need a decision.

**It never sends a message or submits an application. You do.**

## Set up

You need [uv](https://docs.astral.sh/uv/) and Git.

```sh
git clone <your fork>
cd unghosted/backend
uv run unghosted setup   # asks a few questions and creates your files
uv run unghosted check   # tells you what is missing
```

Setup can be run again safely. It never overwrites your files. To change an answer, edit the file in `private/`.

## Your data

Personal files live in `private/` and API keys in `.env`. Git ignores both, and setup turns on a check that blocks them from commits. See [`private/README.md`](private/README.md) for what each file does, and [`examples/`](examples) for made-up versions.

## How it is built

One repo with a Python backend and, later, a React frontend. See [docs/architecture.md](docs/architecture.md).

## Contributing

Current progress is in [STATUS.md](STATUS.md). See [CONTRIBUTING.md](CONTRIBUTING.md). Released under the [MIT licence](LICENSE).
