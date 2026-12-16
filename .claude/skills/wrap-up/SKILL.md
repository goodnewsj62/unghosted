---
name: wrap-up
description: Save the current state in STATUS.md so work can be picked up later. Use when the user says they are done for now, taking a break, stopping or calling it a day, or asks to update the status file.
---

# Wrap up

`STATUS.md` helps the user restart after a break. It is not a history of the project.

1. Find out what is true now. Do not rely on memory:
   - `git status`, recent commits and the current branch
   - open pull requests and their checks: `gh pr list`, `gh pr checks`
   - test results, from `uv run pytest` in `backend/`
2. Commit finished work to its branch. If something is half done, say exactly where it stopped. Never push to `main`.
3. Rewrite `STATUS.md` using the structure below. Replace old content, do not add to it.
4. Commit and push it on the branch the user will continue from.
5. Reply with the one-line status, the first next step, and anything that is unsaved or failing.

## Structure

1. **Date and one line** on where things stand
2. **Do this next:** up to four numbered steps, the first one ready to start
3. **Also waiting on you:** decisions or files only the user can supply. Leave out if empty
4. **Done last time:** up to five points, from this session only
5. **Good to know:** up to three findings that affect the next steps

## Writing it

- Two minutes to read: 400 words at most, not counting commands.
- Write for someone who has forgotten the details. Say what a thing is before using its name. Explain terms such as "branch".
- Each step says what to do, where, the exact command, and how to tell it worked.
- If a step may already be done by the time it is read, say how to tell.
- The file is public. Leave out personal details, such as employers, rates, job applications and contacts. If the user needs a personal reminder, put it in the reply.
