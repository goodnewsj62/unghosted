# Where we are

*Updated 23 December 2026. A two-minute read for picking the work back up. The full plan is kept elsewhere.*

**In one line:** the project is set up, and the next job is to write the code that downloads jobs from Lever.

## Do this next

**1. Open the branch with your coding task.**
A branch is a separate copy of the code to work on. Yours is called `phase-1-lever`. If you have already switched, run `git pull` instead to get this update. It has an unfinished file for you to complete and tests that tell you when it is right. From the project folder:

```sh
git fetch
git switch phase-1-lever
```

**2. Write the Lever fetcher.**
Lever is a service that companies use to post jobs. You write two small functions, about 40 lines in total:

- `parse` turns Lever's data into our own job format.
- `fetch` downloads the data, then calls `parse`.

Follow the guide in `docs/learning/01-lever-fetcher.md`. The file to edit is `backend/src/unghosted/modules/jobs/sources/lever.py`. To check your work:

```sh
cd backend
uv run pytest tests/jobs/test_lever.py
```

Ten tests fail at first. That is expected. You are finished when they all pass.

**3. Tell Claude "I finished the Lever fetcher".**
Claude reviews it, then builds the same thing for Greenhouse and Ashby.

## Also waiting on you

- Copy your latest profile draft to `private/profile.yaml`, then run `uv run unghosted check` in `backend/`.

## Done last time

- Merged the new folder layout (pull request 1).
- Split the code into `backend/` and `frontend/`, with the backend grouped by module.
- Chose 48 companies to watch and confirmed that their job feeds work.
- Added the first Claude skills and agents.

## Good to know

- Very few company job boards list contract roles: 5 out of about 890 matching jobs. Contacting companies directly will matter more than applying.
- How the code is organised: [docs/architecture.md](docs/architecture.md).
