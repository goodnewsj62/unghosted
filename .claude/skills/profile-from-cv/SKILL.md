---
name: profile-from-cv
description: Turn one or more CVs into private/profile.yaml, the only source of claims for drafts. Use when the user supplies a CV or wants their profile updated.
---

# Profile from CV

Drafts may only claim what is in the profile, so a mistake here spreads to every message.

1. Read only the CV files that the user named.
2. Write the profile in the format of `examples/profile.yaml`. Keep the CV's facts and numbers exactly. Do not improve, round or combine them.
3. With several CVs, compare them role by role: titles, dates, technology and who did what.
4. Where they disagree, or something is unclear, leave the claim out and mark the place with a `# CHECK:` comment saying what to settle.
5. Ask the user all the open questions at once. Update the file and remove each `CHECK` as it is answered.
6. In `backend/`, run `uv run unghosted check`.

## Ask about

- Roles marked "Present": is that still true?
- Percentages: percent, or percentage points? Compared with what?
- Total years of experience: does it include internships or part-time work?
- "Led", "built" and "contributed to" for the same work in different CVs

## If a claim is not true

The user's CV is theirs to decide. The profile must still be accurate, because drafts are written from it. Record what is true, say plainly what will differ from the CV, and suggest an honest alternative.

## Never

- Invent or strengthen a claim
- Put profile details anywhere except `private/`
- Put them in a web request, or in a script that makes one
