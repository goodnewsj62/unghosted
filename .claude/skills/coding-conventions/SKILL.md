---
name: coding-conventions
description: How the user wants backend code written and discussed in unghosted, with the design decisions and Python pitfalls from the storage, job store, discovery and worker work. Use before writing or changing backend code, and when working on storage, the pipeline, settings or tests.
---

# Coding conventions

## Talking about design
- **Plan first when asked.** For a design question, say what you would do and why, then wait for a go-ahead before building.
- **Compare, then recommend.** Lay out the options with their costs, pick one, and say what the alternative would cost.
- **Answer the question asked.** A "why" question gets an honest explanation and the counter-argument, not a rewrite.
- **Ask only when blocked.** Otherwise use a sensible default and say which one. When the user asks for questions, ask exactly that many, each with a default.
- **Own mistakes plainly.** If an earlier claim was too strong, say so and fix it.

## Writing code
- **Simple and readable first.** Cut structures that are built once and thrown away. Prefer a flat loop and small named functions over nested comprehensions.
- **The database looks things up; Python decides.** One batched query, not one per item. Do not push complex rules into SQL.
- **One source of truth.** Keep the whole object as JSON. Add derived columns for what is searched, filled in one place (`JobRow.from_job`). A new filter means a new column derived again from the JSON.
- **Keep raw and normalized.** Store the original wording in the JSON and the normalized enum in a column. Unknown becomes NULL, never "other".
- **One definition per rule.** If a list such as `[job_id, *merged_ids]` is built in three places, make it a property (`Job.all_ids`).
- **Database backstops.** Unique constraints even when code checks first. Commit a batch once; on failure roll back and re-raise.
- **Pass in what changes.** Clock, paths, session and handlers are arguments, so tests use fakes with no files or waiting.
- **Catch narrowly.** Catch network and validation errors, not bare `Exception`, so a bug in our own code still crashes.

## Working process
- **No subagents on core code.** They are for leaf features only (`build-leaf`).
- **Check the hand-written parts.** `STATUS.md` and `learning-exercise` say which parts the user writes. If they explicitly ask you to write one, do it.
- **Verify with a real run, not only tests.** Use a scratch folder, never the user's `private/`. If a real run saves nothing, find out why before reporting.
- **Say what is not tested**, such as thin wrappers.
- **Update the docs you touched**, including guides and comments that name things you changed.
- **Git:** work on a branch, commit when asked, open a PR. Never merge or push to `main`.

## Decisions already made
- **Storage:** SQLite through SQLAlchemy. Tables: `jobs` (JSON `data` plus `title`, `engagement`, `posted_at`, `first_seen_at`), `job_ids` (every id a job has had, unique on source, board and id) and `tasks`. Times are UTC only and a naive datetime is refused. There are no migrations yet, so rebuild an old database file.
- **Seen rule:** a job is seen if any id in `Job.all_ids` is stored. Merge clashes inside the batch first (the first job wins and takes the other's ids). A stored job takes over ids it was missing and is otherwise never overwritten. Never delete a row because a posting vanished. Commit once.
- **Engagement:** one `Engagement` enum in `core/shared/types.py`, shared by settings, filters and the table. `Job.engagement_type` reads source spellings.
- **Settings:** `database_path` defaults to `private/data/unghosted.db`. `limits.http_timeout_seconds` is 30. `schedule.daily_at` is "HH:MM" in the user's time zone, and `schedule.poll_seconds` is 5.
- **Discovery:** fetch each board and catch `httpx.HTTPError` and `ValidationError` per company (log and count). Then dedupe, filter and save, in that order.
- **Worker:** one worker only, with no locks. Commit a task as `running` before running it. Save its result and the next run in one commit. A failed task still schedules the next run, and no second run is queued if one is waiting. On start, queue tasks left `running` again.
- **Architecture:** modules do not import each other. Import a module from its package, not from a file inside it, so export what the pipeline needs in `modules/<name>/__init__.py`. `core/shared` cannot import modules.

## Pitfalls
- **macOS `sed -i`** needs an empty suffix and fails otherwise. Use a small Python edit.
- **YAML:** `yaml.safe_dump` cannot write enum members. Dump with `model_dump(mode="json")`.
- **SQLAlchemy `Enum`:** it stores member names by default and accepts unknown strings. Set `values_callable` and `validate_strings=True`.
- **Annotations:** `"Strategy" | None` raises at import. Use a real type or `from __future__ import annotations`.
- **JSON columns:** assign a new dict to change one, or SQLAlchemy does not see the change.
- **Real-data checks:** the example settings reject every real job on title. Broaden the roles in a scratch copy to test storage.
