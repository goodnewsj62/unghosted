---
name: find-companies
description: Find companies to watch and confirm that their public job feeds work, then add them to private/companies.yaml. Use when the user wants more companies, or wants to check the ones they have.
---

# Find companies

1. Read `private/settings.yaml` for roles and target regions, and `private/companies.yaml` for companies already listed.
2. List candidate board names: companies the user names, then others known to hire remotely for those roles and regions. A board name is the last part of the address:
   - `job-boards.greenhouse.io/<board>`
   - `jobs.lever.co/<board>`
   - `jobs.ashbyhq.com/<board>`
3. Test them against all three feeds. Build `--title` from the user's roles:

   ```sh
   uv run .claude/skills/find-companies/check_boards.py --title 'full.?stack|backend|frontend' name1 name2
   ```

4. Choose companies with matching jobs in the target regions. Put any with contract roles first.
5. Show the user the list, grouped by region, with the reason for each. Add them after they agree. Keep every existing entry.
6. In `backend/`, run `uv run unghosted check`.

## Watch for

- **Every board failing** means a problem on our side, such as certificates or the network. It does not mean that no company is hiring. Read the error summary before believing a zero.
- **A name can belong to a different company.** Open one job link to confirm.
- **Old boards stay online.** If a company has two, use the one with recent jobs.
- **One job may be posted once per city.** A high count can be a single role.
- "Remote" often means remote within one country. Look at the locations.

## Never

- Put the user's name, email or other details in a request
- Add a company whose feed was not tested
