# Mailroom

A small command-line tool for one newsletter, **Kettlebird Tea's Steep Club**.
It counts subscribers, checks an issue before it goes out, and sends it to a
practice mail server on this computer. No real email is ever sent.

Built step by step with Claude Code, following the Mailroom Lab in
Part III of *The AI Agent Factory*:
https://agentfactory.panaversity.org/building-ai-workers/programming-fundamentals/

## Setup

Needs [uv](https://docs.astral.sh/uv/). uv installs Python 3.14 for you.

```powershell
uv sync
```

```powershell
uv run mailroom --help
```

Sending needs the practice server, in a second terminal:

```powershell
npx emulate@0.12.3 start --service resend
```

## Commands

Put `uv run` in front of each one.

| Command | What it does |
| --- | --- |
| `mailroom subscribers` | Count subscribers by group (`--since-days 30`, `--strict`) |
| `mailroom import data/new-signups.csv` | Accept or reject each new sign-up, with the reason |
| `mailroom next-send` | The first Monday of next month |
| `mailroom check issues/issue-01.md` | Check an issue against `docs/email-rules.md` |
| `mailroom send issues/issue-01.md --dry-run` | Write `outbox/plan.json`, send nothing (`--from-plan` rechecks it) |
| `mailroom send issues/issue-01.md --at-once 5` | Send to everyone on the practice server (`--latency 0.3`) |
| `mailroom report` | What the last send did |
| `mailroom send-one issues/issue-01.md --to delivered@resend.dev` | Send one email |
| `mailroom get <id>` | Look up a sent email |
| `mailroom guard` | For a Claude Code hook: refuse a send to anyone but a practice address |

`--subscribers <file>` reads another subscriber file, and `--run-date` sets the date.
Exit codes: 0 fine, 1 problems found, 2 unusable input or refused.

## Checks

```powershell
uv run pytest
```

```powershell
uv run pyright
```

GitHub runs both, and `mailroom check` on every issue, on each pull request.

## Layout

| Path | What it is |
| --- | --- |
| `src/mailroom/` | One module per job. Only `cli.py` prints. |
| `tests/` | Every behavior, as a test. |
| `data/`, `issues/`, `docs/` | Made-up subscribers, an issue, its rules, SDK notes. |
| `AGENTS.md`, `REVIEW.md` | The project's rules, and what a reviewer checks. |
| `.github/` | Checks, pull request template, code owners. |
| `notes/predictions.md` | Predictions for Steps 0 to 6 (some labelled as drafted or written afterwards). |
| `lab/` | The lab text, upgraded prompts, and practice files. |
