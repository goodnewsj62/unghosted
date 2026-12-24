# Where we are

*Updated 24 December 2026. A two-minute read for picking the work back up. The full plan is kept elsewhere.*

**In one line:** the Lever job fetcher is written and merged. Next is the same fetcher for Greenhouse and Ashby, the other two job services.

## Do this next

**1. Start from the latest code.**
From the project folder:

```sh
git switch main
git pull
cd backend
uv run pytest
```

All 32 tests should pass. If they do, you are ready.

**2. Build the Greenhouse fetcher with the new workflow.**
In Claude, run `/build-leaf` and describe the task: take a Greenhouse company board and return a list of jobs in the shared job format, following the pattern of `backend/src/unghosted/modules/jobs/sources/lever.py`. Claude's builder writes it, a second agent reviews it, and they repeat up to three times. Then a pull request is opened for you to review and merge.

**3. Do the same for Ashby.**
Same command, same pattern. Ashby is the third and last job service.

**4. Then remove duplicate jobs.**
Some job postings are repeated once per city with different ids. No duplicates showed up on the two Lever boards checked, so first check which service has them. Then write one shared step that merges jobs with the same company, title and description.

## Also waiting on you

- Copy your latest profile draft over `private/profile.yaml`. The two files currently differ. Then run `uv run unghosted check` in `backend/`.

## Done last time

- Wrote and merged the Lever fetcher (pull request 3).
- Added the `/build-leaf` workflow: one agent builds, another reviews, and a pull request opens when the reviewer approves (pull request 5).
- Tightened the builder and reviewer agents.
- Found why pushes were rejected: GitHub does not accept new commits on a branch that already exists. Push each piece of work as a new branch name, then open a pull request.

## Good to know

- Very few company job boards list contract roles: 5 out of about 890 matching jobs. Contacting companies directly will matter more than applying.
- How the code is organised: [docs/architecture.md](docs/architecture.md).
