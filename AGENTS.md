# AGENTS.md: instructions for an AI agent running CheckedSQL

Read this file top to bottom before you run anything. Follow the steps in order. Where a step says STOP, stop and
report to the person; do not work around it. The human-facing version of this file is
[docs/checkedsql.card.md](docs/checkedsql.card.md). If you change one, change the other in the same commit.

## 1. Executive summary

CheckedSQL measures whether Claude turns 20 English questions into correct SQLite queries on the public Chinook
database. It also checks whether that measurement can be trusted. It judges every query on the original database
and on a variant copy (`data/variants.json`). It tests itself with deliberately wrong answers (should be caught) and
correct alternatives (should be accepted). It pins the exact database the gold answers were checked on
(`data/MANIFEST.json`). Your job is to run it, read what it prints, and report only what its output files say.
You never invent a number, and you never fix a model reply by hand.

## 2. Required reads (in this order)

1. This file.
2. `README.md`: what the project claims and how it was validated.
3. `docs/checkedsql.card.md`: what it can and cannot verify, and its failure modes.
4. `data/NOTICE.md`: the data's source and licence.
5. `docs/CLAIMS.json`: the headline numbers, each of which the ethics gate recomputes.
6. The most recent entries in `RUN_LOG.md` and `FRICTIONAL.md`.

## 3. Phase gates

Every gate has a pass condition and a failure path. Do not start a gate until the one before it has passed.

| Gate | Command | Passes when | Failure path |
|---|---|---|---|
| G0 install | `python -m pip install -r requirements.txt && python -m pip install .` | exit 0 | STOP. Report the error line. Do not install other packages or change versions. |
| G1 tests | `python -m pytest -q` | every test passes | STOP. Report the failing test names. Do not edit a test to make it pass. |
| G2 ethics gate | `python -m checkedsql doctor` | exit 0, every check PASS | STOP. Report each FAIL line. A privacy FAIL is never yours to fix by deleting history: report it to the person. |
| G3 gold soundness | `python -m checkedsql check-gold` | exit 0: 0 errors, 0 ties, pinned database yes, 0 gold results changed | STOP. A gold answer is wrong, tied or drifted. Only a person may change `data/questions.json` or `data/MANIFEST.json`. |
| G4 checker sensitivity | `python -m checkedsql check-wrong` then `python -m checkedsql check-right` | check-wrong lists exactly the known blind spots in `docs/CLAIMS.json` (`blind_spots`); check-right exits 0 | STOP if a new blind spot or a false alarm appears. Report it. Do not edit the wrong or right answers to hide it. |
| G5 smoke test | `python -m checkedsql run --limit 1` | exit 0, question 1 verdict is not MODEL_ERROR | Exit 2 means STOPPED: report the error text verbatim. A 403 "network isn't allowed" or a login error is the person's to fix. Do not retry in a loop, do not set an API key, do not use a VPN or proxy to get around a block. Exit 3 means REFUSED by G2 or by an unpinned database: go back to that gate. |
| G6 full run | `python -m checkedsql run` | exit 0 | As G5. A partial run (some MODEL_ERROR) is reported as partial, never as a score out of 20. |
| G7 labels | `python -m checkedsql labels output/runs/run_<time>.json` | the template is written | STOP after writing it. A person fills in the category for every miss. You may suggest a category in your report, marked as your suggestion. |
| G8 report | `python -m checkedsql report output/runs/run_<time>.json` then `python -m checkedsql doctor` | report written, doctor exit 0 | As G2. |

## 4. Primary stored tools

All tools are subcommands of `python -m checkedsql` (source in `src/checkedsql/`):

| Tool | What it does | Writes |
|---|---|---|
| `check-gold` | runs every gold query on every database; finds errors, tied "top one" answers, an unpinned database, drifted gold results | `output/checks/check-gold_<time>.json`, a RUN_LOG entry |
| `check-wrong` | judges `data/wrong_answers.json`; any wrong answer that still matches is a blind spot | `output/checks/check-wrong_<time>.json`, a RUN_LOG entry |
| `check-right` | judges `data/right_answers.json`; any right answer that fails is a false alarm | `output/checks/check-right_<time>.json`, a RUN_LOG entry |
| `doctor` | the privacy and honesty gate | `output/checks/doctor_<time>.json`, a RUN_LOG entry |
| `run` | asks Claude every question through `claude -p` (no API key), judges each reply | `output/runs/run_<time>.json` and `.md`, a RUN_LOG entry |
| `run --replies FILE` | judges replies recorded earlier, without calling a model | as `run` |
| `labels RUN`, `report RUN` | the hand-labelling template; the Markdown report | next to the run file |

No stored script exists for: assigning failure categories (a person does it), updating `data/MANIFEST.json` (a
person re-checks the gold answers by hand first), or writing a new variant database (a person writes it, with a
reason, and must re-run G3 and G4).

## 5. Workflow

1. Read the files in section 2.
2. Run G0 to G4 in order. Paste each command's last line into your notes.
3. Before G5, tell the person that a live run uses their Claude login and counts against their plan's usage limit.
   Run one question first (G5), read the result, and only then run all 20 (G6).
4. Run G7 and stop for the person's labels.
5. After the labels exist, run G8.
6. Write your report using the output contract below.

## 6. Output contract

Your report to the person has these parts, in this order:

- **What ran:** each command, its exit code, and the RUN_LOG timestamp of its entry.
- **Results:** every number copied from an output file, each followed by the file it came from.
- **Labels on each claim:** mark every statement as `record` (a committed file),
  `script-output` (printed by a command in this run), `model-inference` (your own reading of the output) or
  `your-input` (something the person told you). A statement with no label is not allowed.
- **What could not be checked:** the gates that stopped, and why.

Never report a score for a run that stopped. Never report a cost: none is measured. Never write a percentage
that is not in an output file.

## 7. Verification checks

Before you send the report, check each of these:

- Every number in your report appears in an `output/` file or in `RUN_LOG.md`, and you can name the file.
- `python -m checkedsql doctor` passes after your run (G8).
- The run file's `summary.source.kind` matches what you say (`claude-cli` or `replay`).
- `summary.stopped` is null. If not, the run is partial, and you say so in the first line.
- `summary.fallbacks` is 0. If not, say which model actually answered (`served_by` in each row).
- `summary.source.database_pinned` is true. If false, the run is unverified, and you say so in the first line.

## 8. Logging rules

- Do not edit `RUN_LOG.md` entries; the tools append them. If an entry needs explaining, add a line under it
  starting `Note (<date>, <who>):`.
- Do not delete or rewrite files in `output/`. A correction goes in the file's `summary.corrections` list with
  the date, the field, the old and new value, and why (see the 2026-11-06 run for an example).
- Add a dated entry to `FRICTIONAL.md` for anything that went wrong or surprised you, using this template:

```
## Dated entry

Date (mark retrospective entries): YYYY-MM-DD
What I tried and expected:
What happened / what I found difficult or checked:
What I did next:
What Claude or another person contributed:
What I understand now / still do not understand:
Evidence, commit, and next step:
```

## 9. Stop conditions

Stop and hand back to the person when any of these happens:

- Any gate in section 3 fails.
- A command asks for, or would need, an API key, a password, a VPN, or a change to the person's network or login.
- You would need to edit `data/questions.json`, `data/MANIFEST.json`, `data/wrong_answers.json`,
  `data/right_answers.json`, `data/variants.json` or a test to make something pass.
- The model's reply would need to be fixed by hand to count as correct.
- You are about to commit, push, or open a pull request. That is the person's decision.
