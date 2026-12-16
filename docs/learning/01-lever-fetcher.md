# 1. Write the Lever fetcher

You write `parse` and `fetch` in `backend/src/unghosted/modules/jobs/sources/lever.py`. Aim for about 40 lines. The Greenhouse and Ashby fetchers will follow the pattern you set.

**What it teaches:** turning messy outside data into one trusted format. Every later step, including the agents, depends on it.

Run every command below from the `backend/` folder.

## See the real data

Open <https://api.lever.co/v0/postings/superside?mode=json> in a browser. Lever describes each field in its [API documentation](https://github.com/lever/postings-api#get-a-list-of-job-postings).

## Step 1: `parse`

Takes a list of dictionaries and returns a list of `Job`. The `Job` format is in `core/shared/types.py`.

```sh
uv run pytest tests/jobs/test_lever.py -k "not fetch"
```

Things to work out:
- Lever's docs do not list `createdAt`, but the data has it. It is a large number. What unit is it in?
- Requirements are not in `descriptionPlain`. Where are they? `html_to_text` in `modules/jobs/text.py` will help.
- Some fields are optional. What does your code do when one is missing?

Read if stuck:
- [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/): creating a `Job` and reading its errors
- [`datetime.fromtimestamp`](https://docs.python.org/3/library/datetime.html#datetime.datetime.fromtimestamp): pass `tz`
- [`dict.get`](https://docs.python.org/3/library/stdtypes.html#dict.get): reading a key that may be missing

## Step 2: `fetch`

Downloads the postings with the `client` it is given, then calls `parse`. An error response must raise, not return an empty list. Otherwise a broken board looks like a company with no jobs.

```sh
uv run pytest tests/jobs/test_lever.py
```

Read if stuck:
- [HTTPX quickstart](https://www.python-httpx.org/quickstart/): query parameters, JSON and `raise_for_status`
- [HTTPX mock transports](https://www.python-httpx.org/advanced/transports/#mock-transports): how the tests avoid the real site

## Try it for real

```sh
uv run python -c "
import httpx
from unghosted.modules.jobs.sources import lever
with httpx.Client(timeout=30) as client:
    for job in lever.fetch(client, 'superside'):
        print(job.posted_at.date(), job.title, job.locations)
"
```

## Think about

Why are `parse` and `fetch` separate functions? What would be harder to test if they were one?
