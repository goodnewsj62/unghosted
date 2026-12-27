# Where we are

*Updated 27 December 2026. A two-minute read for picking the work back up. The full plan is kept elsewhere.*

**In one line:** the job-finding parts are all built and merged: fetchers for Lever, Greenhouse and Ashby, a step that merges repeated postings, and filters. Next is the core, which saves jobs and runs it daily. That part is yours.

## Do this next

**1. Start from the latest code.**
From the project folder:

```sh
git switch main
git pull
cd backend
uv run pytest
```

All 170 tests should pass. If they do, you are ready.

**2. Read the guide for the core.**
Open `docs/learning/02-core-storage-and-pipeline.md`. It lists five tasks in order: a database (storage), saving jobs without saving repeats, turning your settings into filter rules, the step that finds new jobs, and the worker that runs it daily. It gives hints, not code.

**3. Write task 1, storage.**
It depends on nothing else. You know it works when a test saves one job and reads back an equal one. Ask Claude to review it. The guide also raises three small decisions: where the database file lives, how to read `companies.yaml`, and who turns "full-time" into the "Full Time" some boards use.

## Also waiting on you

- Copy your latest profile draft over `private/profile.yaml`. The two files still differ. Then run `uv run unghosted check` in `backend/`.
- Before the scoring phase: rate 20 past jobs good or bad fit, with a reason, and add Claude and OpenAI keys (with spending limits) to `.env`. Either do these or teach Claude how, before scoring starts.

## Done last time

- Built the Greenhouse and Ashby fetchers. All three boards now give jobs in the same format.
- Added a step that merges one job posted once per city, and records which postings it merged.
- Added filters for title, engagement, location and age. A job is dropped only when it clearly does not fit.
- Wrote the plan for fetching Greenhouse pay later (`docs/decisions/greenhouse-pay-backfill.md`) and the guide for the core.

## Good to know

- Greenhouse's job list has no pay, so its jobs show none until the later pay step exists. Lever and Ashby include pay.
- The location filter is simple text matching plus a table of countries and cities. It keeps a job it cannot judge, and `location_unclear` tells you which ones those were.
- Old branches on GitHub can be deleted there.
