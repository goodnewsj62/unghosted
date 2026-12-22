# Architecture

unghosted is a **modular monolith**: one backend application, split into modules with strict boundaries. A central **pipeline** coordinates them.

## Layout

```
backend/src/unghosted/
  api/           web endpoints for the frontend
  core/
    pipeline/    decides what happens next
    shared/      shared types, database, LLM access and budget, task runner
  modules/
    settings/    preferences, facts, profile, first-run setup
    jobs/        sources, filters, duplicates
    matching/    fit score and tiers
    leads/       company research, contacts, email patterns
    writing/     drafts and reviewer
    applications/ answer bank and form filling
    tracking/    email labels and application status
    attention/   the queue of things that need a decision
  cli.py
frontend/        web interface, not started
docs/            this file, and learning guides
examples/        made-up data
private/         personal data, ignored by Git
```

A folder is added when its first code is. Only `modules/settings` exists so far.

## Rules

1. **Modules do not import each other.** The pipeline passes data between them.
2. **Import a module from its package**, not from a file inside it. What its `__init__.py` exports is its public interface.
3. **Only `core/shared` calls an LLM.** That is how the budget is enforced.
4. **Imports go one way:** `api` to `core/pipeline` to `modules` to `core/shared`. The API may also read from modules directly.
5. **Each database table has one owner.** Only that module writes to it.
6. **Nothing sends or submits.** The person using the app does.

`backend/tests/test_architecture.py` checks rules 1 to 4.

## API

`api/` has one router file for each frontend feature, such as `api/attention.py`. Endpoints stay thin: check the input, call one function, return the result.

- **Reading:** an endpoint may combine data from several modules, because one screen often needs that.
- **Changing a job's progress:** always through the pipeline, so there is one place that decides what happens next.

FastAPI describes the endpoints in an OpenAPI schema, and the frontend's types are generated from it.

## Pipeline

Ordinary code, not an LLM choosing the next step. Each job has a saved stage:

```
found > scored > researched > drafted > waiting for a decision > sent > outcome
```

Each step returns **done**, **needs attention** or **failed**. Only "needs attention" reaches the queue.

To keep it small, each step is its own file in `core/pipeline/steps/` and does three things: load the input, call one module, save the result. Logic belongs in modules. A step that grows past a screen of code is a sign that some of it should move.
