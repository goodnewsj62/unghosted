---
name: learning-exercise
description: Prepare a part of unghosted for the user to write by hand, with an interface, failing tests and a short guide. Use when work reaches a part the user has said they want to write, or when they ask for an exercise.
---

# Learning exercise

The user learns by writing the first version. Your job is to make the target clear without giving away the answer.

1. Name the part and say what it teaches.
2. Write the function signatures with short docstrings. Each body raises `NotImplementedError("Step N")`.
3. Write tests that fail now. Cover missing data and the mistake people are most likely to make. Use made-up data in the real format.
4. Write a temporary solution and confirm that every test passes. Then restore the unsolved file. Never commit or show the solution.
5. Write a guide in `docs/learning/`, numbered in order:
   - What it teaches and roughly how long the code is
   - Where to see real data or behaviour
   - Steps, each with the command that tests it
   - Hints written as questions
   - Two to four links, with official documentation first
   - One question to think about afterwards
6. Open every link to check it. If a site blocks checking, leave it out or say it is unchecked.
7. Commit to its own branch, because its tests fail on purpose.

## When the user has finished

1. Run the tests, then read the code.
2. Say what works. Then list problems, most important first, with the reason for each.
3. Let them fix it. Give a hint first, and the answer only if they ask.
4. Once it is right, use their pattern for the remaining similar parts.
