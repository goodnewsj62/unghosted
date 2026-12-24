---
name: build-leaf
description: Build a leaf feature end to end. The leaf-builder writes it, the change-reviewer checks it, and the two repeat until the reviewer says go. Then commit and open a pull request. Use when the user asks to build or run a leaf feature, or gives a task brief for one small feature.
---

# Build a leaf feature

You run the whole loop. The user does not pass results between the agents. Never merge, and never push to `main`.

## 1. Check the brief

It needs three things: where in the code the feature belongs, what the feature takes in and gives out, and what "done" means. If one is missing, ask once. Do not start without them.

## 2. Build

Start `leaf-builder` with the brief. It works in its own worktree and leaves its work uncommitted. Keep from its reply:

- the worktree path and branch
- its summary

If it stops to ask something, put the question to the user, then continue it with the answer.

## 3. Review

Start `change-reviewer` in that worktree. Give it the path and the builder's summary as the description of the change.

- **Tests fail:** it stops. Send the failures to the builder as the problems to fix.
- **Verdict "go":** go to step 5.
- **Verdict "fix":** go to step 4.

## 4. Fix

Send the "must fix" items to the same builder, and nothing else. Do not add your own opinions. Then review again.

A round is one full pass: the builder works, then the reviewer reviews. The first build and its review are round 1. Each time you send fixes to the builder and the reviewer checks again, that is the next round.

If round 3 ends without a go, stop. Tell the user what is still open and what the two agents disagree on.

## 5. Commit and open the pull request

In the worktree, on the builder's branch:

1. Run `uv run pytest` in `backend/`. Everything must pass.
2. Make one commit with a short message.
3. Push the branch and open a pull request into `main`. Write the description yourself from the builder's last summary:
   - what the feature does, and the files changed
   - anything added to an existing interface or shared type
   - decisions made that were not specified
   - the test result and the number of review rounds
   - leave out the worktree path and any other local path, because the repository is public
   - end with the line `🤖 Generated with [Claude Code](https://claude.com/claude-code)`

## 6. Tell the user

Give the pull request link, the number of review rounds, the test result, and any "minor" items the reviewer left. Say that the merge is theirs.

## Keep it small

The feature may span several files or packages. What limits it is size: a pull request the user can review in a few minutes. If the change grows past about 300 lines, stop and suggest splitting the task.
