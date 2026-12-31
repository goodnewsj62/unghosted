# Where we are

*Updated 31 December 2026. A two-minute read for picking the work back up. The full plan is kept elsewhere.*

**In one line:** Phase 1 (finding jobs) is finished and merged. The app can fetch jobs from company boards, drop the ones you don't want, save the new ones to a database, and run all of that every day. It has not yet been run on your real company list. Next is that first real run, then scoring.

## Do this next

**1. Start from the latest code.**
From the project folder:

```sh
git switch main
git pull
cd backend
uv run pytest
```

All 231 tests should pass.

**2. Run discovery once on your real list.**
It fetches every company in `private/companies.yaml`, saves the new matching jobs, and creates the database at `private/data/unghosted.db`.

```sh
uv run unghosted discover
```

It prints how many new jobs were saved and how many boards failed. Run it a second time: it should save 0, because nothing is new. If it saves 0 the first time, your roles or regions in `private/settings.yaml` may be too narrow, so look there first.

**3. Try the daily worker.**
A worker is a program that stays running and does one job a day.

```sh
uv run unghosted worker
```

Stop it with Ctrl-C. Run only one at a time. It starts the first run at the time in `schedule.daily_at` in `private/settings.yaml`, in your own time zone. To see it work now, set that time a couple of minutes ahead.

**4. Prepare scoring (Phase 2).**
Scoring is the next part you write by hand. Ask Claude to set up the exercise before you start.

## Also waiting on you

- Check that `private/profile.yaml` has your latest details, then run `uv run unghosted check` in `backend/`.
- Rate 20 past jobs good or bad fit, with a reason, and add Claude and OpenAI keys (with spending limits) to `.env`. Do these, or ask Claude to teach you how, before scoring starts.

## Done last time

- Added the database: tables for jobs, every id a job has had, and tasks to run.
- Added saving that skips jobs already seen, even when a posting was merged into another earlier.
- Added the discovery step and the daily worker. A failing company board is logged and skipped.
- Added an engagement setting shared by settings, filters and the database ("Full Time" becomes `full-time`).
- Added a skill that records how the code should be written (`.claude/skills/coding-conventions`).

## Good to know

- There is no database upgrade tool yet. If a table changes, delete `private/data/unghosted.db` and run discovery again.
- Greenhouse jobs have no pay yet. The plan for adding it is in `docs/decisions/greenhouse-pay-backfill.md`, to start after discovery has run daily for a while.
