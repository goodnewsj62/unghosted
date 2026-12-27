# Greenhouse pay: fetch later, in small batches

*Status: agreed, not built. It needs filters and storage first.*

## Why

Greenhouse's job list has no pay. Pay is only on each job's own page of the API (`/v1/boards/{board}/jobs/{id}?pay_transparency=true`, under `pay_input_ranges`). One request per job is too many during discovery: one board alone has hundreds of jobs. Lever and Ashby return pay in the main fetch, so they do not need this.

## Decisions

1. **Only filtered jobs.** Discovery stores Greenhouse jobs with no pay. Only jobs that pass the cheap filters (title, location, engagement) get a pay fetch.
2. **In the background, as tasks.** A `fetch_pay` task in the `tasks` table, run by the one worker. Discovery and scoring never wait on it. Pay is a bonus signal for scoring, never a gate.
3. **Small concurrent batches.** One task takes 10 jobs and fetches them at the same time (`httpx.AsyncClient`, at most 10 in flight). This is the only async code in the project; the other fetchers stay sync.
4. **Every 3 to 5 minutes.** One batch per tick, with a random wait of 3 to 5 minutes before the next. A task ends when its batch is done and then schedules the next one, so no task runs for long.
5. **Short time limits.** About 30 seconds per request and 60 seconds per batch. A job that times out goes back to "not fetched" for a later batch.
6. **Safe to stop and repeat.** Each job stores its pay state: not fetched, fetched, or none listed. A batch picks only "not fetched" jobs, best matches first. A restart cannot repeat or lose work.
7. **Back off on trouble.** A 429 or 5xx response ends the batch early and lengthens the next wait. A job that fails 3 times is marked "none listed".
8. **Settings, not code.** Batch size, wait window, concurrency, timeouts and retry limit are settings.

## Open

- The exact filters that decide "worth a pay fetch" are defined with the filter step.
- Pay interval and currency are stored as the API gives them, as for Lever and Ashby.
