# What a reviewer checks in Mailroom

Taken from `AGENTS.md`. Cite the rule's number in every finding.

## First: rules no test can catch

1. No real person's email address anywhere: made-up people use `@example.com`
   (or another reserved example domain), practice sends use `@resend.dev`.
2. No secrets in code, tests, commits or workflow files. Keys come from the
   environment.
3. Expected answers in tests are the owner's. A changed expected value needs a
   reason in the pull request, from the owner.
4. One module per job. Only `cli.py` prints, and only `cli.py` reads today's
   date.
5. Data from outside (a CSV, a JSON file, a hook's input, a server's answer)
   goes through a model or a rule before code relies on it.
6. No traceback for a user's mistake. Every problem names its row and field.
7. The pull request shows its evidence: real output, matching what the checks
   say.

## Then: rules the checks help with

8. Sending works only against localhost, and only to practice addresses.
9. Never retry a 4xx. Every send has an idempotency key.
10. Sends run with a limit on how many at once.
11. Every function has type hints, pyright is clean, and tests pass.
