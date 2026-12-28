# 2. Build the core: storage, the discovery step and the worker

You write the core that turns the finished parts (fetchers, dedupe, filters) into a daily run. The `core/` folder only has `shared/` so far. Five tasks, in order, then one for later. Aim for small files: each task is about 30 to 80 lines.

**What it teaches:** keeping state in a database, and wiring modules together without letting them know each other. Every later step (scoring, research, drafts) is built on the same two things: a table of facts and a worker that runs tasks.

Run every command below from the `backend/` folder.

## Before you start

- **Pull the filters.** `modules/jobs/filters.py` is being built in a separate pull request. Task 3 needs it. Tasks 1 and 2 do not, so start there.
- **Add SQLAlchemy.** Run `uv add sqlalchemy`. SQLite itself comes with Python.
- **Read the rules** in [docs/architecture.md](../architecture.md), mainly: modules do not import each other, each table has one owner, and a pipeline step does three things only (load, call one module, save). `tests/test_architecture.py` fails if you break the import rules.
- **Know the data.** `Job` is in `core/shared/types.py`. Note `merged_ids`: when `dedupe` merges several postings into one, the kept job lists the ids of the others there.
- **Terms used below.** A *table* is a sheet of rows in the database. A *session* is one conversation with the database: you change things, then *commit* to make them permanent. A *unique constraint* is a rule the database enforces itself, such as "no two rows may have the same values in these columns".

## Order and what blocks what

```
1 storage ──> 2 saving jobs ──┐
                              ├──> 4 discovery step ──> 5 worker and daily run ──> 6 pay backfill (later)
filters PR ──> 3 mapping ─────┘
```

- Task 3 is blocked only by the filters pull request. Tasks 1 and 2 are blocked by nothing.
- Task 4 needs 2 and 3.
- Task 5 needs 1 for the tasks table and 4 for something to run. You can write the worker earlier with a fake task, and that is a good way to test it.
- Task 6 needs 5 and the filters. Do not start it now.

---

## Task 1: Storage

**What it does:** gives the project one place to keep data between runs: a SQLite file, opened through SQLAlchemy 2.0, with two tables. SQLAlchemy is a library that lets you describe tables as Python classes and talk to the database with Python instead of raw SQL.

**In and out:** in, a database file path. Out, an *engine* (the connection to the file) and a way to open a session. Tables:
- `jobs`: one row per stored job.
- `tasks`: one row per piece of work for the worker (task 5).

**Where it goes:** `core/shared/` holds the database, per the architecture. Suggested: `core/shared/db.py` (engine, session, table creation) and the table classes next to it, or in `core/shared/tables.py`. The `jobs` table is owned by the `jobs` module in spirit (rule 5), but modules may not import each other and the pipeline needs to write it, so keep the class in `core/shared` and let only the pipeline step from task 4 write to it. Write that choice down in a one-line comment.

**Where the file path comes from:** settings, not code. `Settings` in `modules/settings/config.py` has no database path yet, so adding one is part of this task. Put a field with a sensible default (for example a file inside `private/`, which Git ignores). `core/shared` cannot import `modules/settings`, so `db.py` takes the path as an argument, and the pipeline passes it in.

**Hints:**
- Declare tables with `DeclarativeBase`, `Mapped` and `mapped_column`. The quickstart shows exactly this style.
- Store `merged_ids` and `locations` as JSON columns. A `Job` converts to and from a dictionary with `model_dump(mode="json")` and `model_validate`, so you can keep the whole job as one JSON column plus a few real columns you will search by (`source`, `board`, `job_id`, `first_seen_at`).
- Store datetimes in UTC. SQLite has no real datetime type, so check that a time comes back as the same time with a timezone.
- Tests must not touch your real file: give the function an in-memory path (`sqlite://`) or pytest's `tmp_path`.

**Docs:**
- [SQLAlchemy 2.0 ORM quickstart](https://docs.sqlalchemy.org/en/20/orm/quickstart.html)
- [Engines and connections](https://docs.sqlalchemy.org/en/20/tutorial/engine.html)
- [Session basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)
- [SQLite dialect notes](https://docs.sqlalchemy.org/en/20/dialects/sqlite.html)

**How to tell it worked:** a test in `tests/core/test_db.py` that creates the tables in a temporary file, saves one `Job`, reopens the database and reads back an equal `Job`. Run `uv run pytest tests/core`. Then `uv run pytest` as a whole, to confirm the architecture test still passes.

---

## Task 2: Saving jobs and the seen-ids rule

**What it does:** stores jobs and answers one question: "is this job new?" Discovery runs every day and the same postings come back every day, so only new ones should be saved and reported.

**The rule:** a job counts as already seen if **any** id in `[job_id, *merged_ids]`, with the same `source` and `board`, is already stored. Why: yesterday `dedupe` merged posting 2 into posting 1, and you stored job 1 with `merged_ids=["2"]`. Today the board returns posting 2 on its own first (the order can change). Looking at its own id alone would make it look new, and you would store the same role twice.

So you must also be able to look up a stored job by the ids it absorbed. That means every id a job ever had needs to be findable, not just `job_id`.

**In and out:** in, a list of `Job` (already deduped). Out, the list of jobs that were new and are now saved. Everything else is skipped silently.

**What to save:** the full job (all fields, including `merged_ids`), plus when you first saw it. Do not overwrite a stored job when it comes back. Updating a changed description is a later decision.

**What the database must not do:** store two rows for the same `(source, board, job_id)`; and be the only guard. Enforce the first with a unique constraint, so a bug or a second worker cannot break it. Do the any-id check in your code, because a constraint cannot express "any of these ids". Also: never delete a row because a job vanished from the board. A job that disappears and returns would look new.

**Where it goes:** `core/shared/` next to the tables (for example `core/shared/jobs_store.py`), taking a session as an argument.

**Hints:**
- A simple, clear approach: one extra table `job_ids(source, board, seen_id)` with a unique constraint, holding `job_id` and every merged id of each stored job. Then "seen" is one query: any row matching the source, board and one of your ids.
- Save a job and its `job_ids` rows in the same transaction (one `commit`), so you never have one without the other.
- Within a single batch, two jobs may share an id after merging. Decide what happens and test it.
- Your own `merged_ids` can grow later (a stored job absorbs more ids on another day). Decide whether to add them. A test will tell you if you forgot.

**Docs:**
- [Unique constraints](https://docs.sqlalchemy.org/en/20/core/constraints.html)
- [Selecting rows](https://docs.sqlalchemy.org/en/20/orm/queryguide/select.html)
- [SQLite transactions](https://sqlite.org/lang_transaction.html)
- [SQLite upsert](https://sqlite.org/lang_upsert.html): optional, one way to skip a row that exists

**How to tell it worked:** tests in `tests/core/test_jobs_store.py`:
1. Save a job, save it again: second call returns nothing new.
2. Save job 1 with `merged_ids=["2"]`. Then offer job 2 alone: not new.
3. Same ids on a different `board`: new.
4. Inserting a duplicate `(source, board, job_id)` directly raises an error from the database.

---

## Task 3: From settings to filter criteria

**What it does:** the user's preferences live in `modules/settings`. The filters live in `modules/jobs/filters.py` and take their own small object, `Criteria`. Modules may not import each other, so something outside both must translate. That something is a pipeline step (the architecture rule: the pipeline passes data between modules).

**The filters API** (merged; import it from `unghosted.modules.jobs`):
- `Criteria` with fields `roles`, `engagement`, `regions` and `max_age_days`.
- `reject_reason(job, criteria, now)` returns why one job is rejected, or nothing if it passes.
- `filter_jobs(jobs, criteria, now)` returns the jobs that pass. `now` must have a timezone.
- `location_unclear(job, criteria)` is a soft flag for jobs whose location could not be judged.

**In and out:** in, a `Settings` object. Out, a `Criteria`.

| Settings field | Criteria field | Notes |
|---|---|---|
| `roles` | `roles` | as is |
| `engagement` | `engagement` | both use the `Engagement` enum from `core/shared/types.py` (`contract`, `full-time`, `part-time`). Sources spell it differently (`Full Time`); `Job.engagement_type` turns the listed text into the enum, so nobody else matches spellings. Nothing to translate here |
| `target_regions` | `regions` | rename only |
| `limits.max_posting_age_days` | `max_age_days` | rename only |

**Where it goes:** `core/pipeline/steps/`, for example `criteria.py`, one small function `criteria_from_settings(settings) -> Criteria`. This is the one place that imports both `unghosted.modules.settings` and `unghosted.modules.jobs`. Import each from its package, not from a file inside (rule 2).

**Hints:**
- Keep it a plain function with no file reading. The caller loads the settings, so the test needs no files.
- Do not copy lists by reference if `Criteria` is mutable. Make copies.
- If a `Settings` field has no home in `Criteria` (`skills`, `seniority`, `budget`), leave it out on purpose. Scoring will use skills later, not the filters.
- If `Criteria` needs a value that settings do not have, add it to settings rather than hard-coding it. Nothing user-specific in code.

**Docs:**
- [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/)
- [docs/architecture.md](../architecture.md), the Rules section

**How to tell it worked:** a test in `tests/core/test_criteria.py` that builds a `Settings` from the values in `examples/settings.yaml` in the project root (made-up data, so safe) and checks each `Criteria` field. Then run `uv run pytest tests/test_architecture.py`, which fails if you imported a module from another module.

---

## Task 4: The discovery step

**What it does:** the first pipeline step, and the one that makes the project useful. It finds new jobs and stores them. Follow the architecture: load the input, call the modules, save the result.

**In and out:** in, the user's companies list and settings. Out, the number of new jobs stored (and a count of boards that failed). It returns **done** if it ran, even with failures it logged, and **failed** only if it could not run at all (for example the companies file is missing).

**Where it goes:** one small file, `core/pipeline/steps/discover.py`.

**The flow:**
1. Load the companies list. The setup copies `examples/companies.yaml` to `private/companies.yaml`: each entry has `name`, `source` (greenhouse, lever or ashby) and `board`. `modules/settings` has no loader for it yet; for now read it with `yaml.safe_load` in the step or add a small model. Keep it dumb.
2. For each company, call the matching fetcher: `fetch(client, board)` from `lever`, `greenhouse` or `ashby`, with one shared `httpx.Client`. Pick the fetcher with a small dictionary from source name to function, not an if-chain.
3. Collect all jobs, then `dedupe` once over the whole list. Dedupe groups by source and board already.
4. Build `Criteria` (task 3) and call `filter_jobs`.
5. Save with the task 2 function, which returns only new jobs.

**One board fails:** a fetcher raises on an error response (that is on purpose, so a broken board does not look like an empty one). Catch it **around each company**, log which board and why with `logging` (the fetchers already use `log = logging.getLogger(__name__)`), and carry on with the others. Do not catch everything silently, and do not stop the run. Count the failures so the caller can see them.

**Hints:**
- Catch `httpx.HTTPError` and pydantic's `ValidationError` for the fetch, not bare `Exception`. A bug in your own code should still crash loudly.
- Set a timeout on the client (the Lever guide uses 30 seconds), and put the value in settings if you want it adjustable.
- Order matters: dedupe before the seen check, so merged ids are in place; filter before saving, so you do not store jobs you will reject. If you ever want to store rejected jobs to avoid refetching, that is a decision for later.
- Keep the step under one screen. If the filter-or-save logic grows, it belongs in the module.

**Docs:**
- [HTTPX clients](https://www.python-httpx.org/advanced/clients/) and [exceptions](https://www.python-httpx.org/exceptions/)
- [Python logging](https://docs.python.org/3/library/logging.html)
- [HTTPX mock transports](https://www.python-httpx.org/advanced/transports/#mock-transports), as in the Lever guide

**How to tell it worked:** a test in `tests/core/test_discover.py` with no live services (a project rule). Patch the three fetchers (monkeypatch the dictionary) to return made-up `Job`s, with one of them raising `httpx.ConnectError`. Check that: the other boards' jobs are saved, the failure is logged (pytest's `caplog`), a second run stores nothing new, and a job merged away yesterday does not return. Then try it for real, small: a `companies.yaml` with one real board and a temporary database file, and print the count.

---

## Task 5: The worker and the daily run

**What it does:** one worker takes tasks from the `tasks` table and runs them one at a time. A task is a row: what to run, with what input, when to run it, and its state. Discovery becomes the first kind of task. A daily run is simply a task that, when it ends, schedules itself for tomorrow.

**In and out:** in, the tasks table. Out, rows whose state changes and, when they finish, a new row for the next run.

**Suggested columns:** `id`, `kind` (such as `discover`), `payload` (JSON), `run_at`, `state` (`queued`, `running`, `done`, `failed`), `attempts`, `error`, `created_at`.

**How a task ends:**
- **Done:** mark it `done`, then insert the next task of the same kind with `run_at` set to the next daily time. Do both in one transaction, so a crash cannot leave a finished task with no successor.
- **Failed:** mark it `failed`, store the error text, and still schedule the next run. One bad day should not stop all later days. Count attempts if you want a retry limit.
- **Crash while running:** a row left at `running` after a restart must be handled. The simplest rule: on startup, put old `running` rows back to `queued`. This only works because tasks are safe to repeat, and task 2 makes discovery safe to repeat.

**Where it goes:** the `tasks` table in `core/shared/` (task 1). The worker loop is `core/pipeline/worker.py`, with a dictionary from `kind` to step function. The step itself stays in `steps/`.

**Hints:**
- One worker only, so you do not need locks. Say so in a comment, so nobody starts two.
- Loop: pick the oldest `queued` task with `run_at` in the past, run it, repeat. If none, sleep a few seconds (`time.sleep`) and look again. Make the sleep a parameter so tests do not wait.
- Write the loop as a function that does one tick (`run_one(session) -> bool`), plus a thin loop around it. You test the tick, not the loop.
- Take the clock as a parameter (`now`) rather than calling `datetime.now` inside, so tests can move time forward.
- The schedule (daily time, retry wait) is a setting. The user's own timezone is in `Facts`.
- Add a command to `cli.py` such as `unghosted worker` to start it.

**Docs:**
- [Session basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html), for commit and rollback
- [datetime](https://docs.python.org/3/library/datetime.html) and [zoneinfo](https://docs.python.org/3/library/zoneinfo.html)
- [Python logging](https://docs.python.org/3/library/logging.html)

**How to tell it worked:** tests in `tests/core/test_worker.py` using a fake task kind that you register in the test:
1. A queued task whose `run_at` has passed runs once and becomes `done`.
2. A task in the future does not run.
3. After it finishes, exactly one new `queued` row exists for tomorrow.
4. A task that raises becomes `failed`, stores the error, and still schedules the next one.
5. A row left `running` is queued again on startup.

Then run it for real: queue one `discover` task by hand and start the worker.

---

## Task 6: Later, not now: the Greenhouse pay backfill

Greenhouse's job list has no pay, so a later task fetches it for a few jobs at a time. It reuses the worker (a `fetch_pay` task kind that schedules the next batch when it ends) and the filters (only jobs that pass are worth a fetch). It also needs a pay state on each stored job, so keep the `jobs` table open to a new column.

Do not start it until tasks 1 to 5 run daily and you have looked at real results. The decisions are agreed and written in [docs/decisions/greenhouse-pay-backfill.md](../decisions/greenhouse-pay-backfill.md).

---

## Think about

1. Why does the any-id rule need the merged ids stored where you can search them, not only inside a JSON blob?
2. The worker is the only thing that runs tasks. What would break if the discovery step also started its own timer?
3. Which of these tasks would be hardest to test if the step opened the database and read the settings file itself, rather than receiving them?
