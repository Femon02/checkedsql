# CheckedSQL: the card

For a person deciding whether to trust a CheckedSQL result. The agent-facing version is [AGENTS.md](../AGENTS.md);
the two are updated in the same commit.

## Purpose

CheckedSQL scores how often Claude writes a correct SQLite query for a plain-English question about the Chinook
music-store database. It then asks whether that score can be believed: are the reference answers right, would a
wrong query actually be caught, and would a right query written differently be accepted?

## What it can verify

- Whether a model's query returns the same rows as a hand-checked gold query, ignoring row order. It checks this
  on the published database and on a variant copy (Quantity set to 1–3, invoice totals recomputed).
- Whether the model kept the output contract: one bare SELECT, or exactly `CANNOT_ANSWER`.
- That model-written SQL cannot change the data. The file is opened read-only, an authorizer refuses anything but
  reading, and queries stop after 5 s or 10,000 rows.
- That the gold queries run, have no tied "top one" answer, and still return what they returned when they were
  checked by hand on the pinned database file.
- How many of its 18 deliberately wrong answers it catches, and how many of its 11 correct alternatives it accepts.
- That no credential, email address or key-reading code is in the repository or its history, and that the
  headline numbers in the README still match what the code computes.

## What it cannot verify

- **Whether a gold answer is what the question means.** That was judged by a person, once, on 2026-10-21.
- **Mistakes nobody thought of.** A wrong query that agrees with the gold query on both databases is scored
  correct. Two such blind spots are known (questions 7 and 17); there may be others.
- **Requested sort order and column labels.** The comparison ignores both.
- **Anything beyond these 20 questions:** harder questions, ambiguous questions, other schemas, other databases.
- **How much a model's output varies between runs.** Each run is one pass.
- **Who wrote a replayed reply.** The harness judges the text in a replies file. It cannot prove which model
  wrote it, or that the writer did not see the gold answers.
- **What context `claude -p` adds.** The call turns off tools and MCP servers and runs from an empty folder. The
  CLI may still add its own instructions or the user's settings, so a live run is close to, not the same as, a
  bare API call.

## Dependencies

- Python 3.10 or later, and `pytest` for the tests. CheckedSQL itself has no runtime dependencies.
- For a live run only: Claude Code (`claude` on the PATH), signed in with your own Claude account (at
  Northeastern, the Claude Premium seat), on a network Anthropic allows. No API key: the code never reads one,
  and it removes `ANTHROPIC_API_KEY` from the CLI's environment so a key on your machine is not billed.
- Docker or Podman, only if you want to rerun the course's Frictional audit with `--run`.

## Commands, annotated

```bash
python -m pip install -r requirements.txt && python -m pip install .   # install (no network needed after this)
python -m pytest -q                       # offline tests: no login, no key, no network
python -m checkedsql doctor               # privacy + honesty gate; a live run refuses to start if this fails
python -m checkedsql check-gold           # are the reference answers sound, and the database the pinned one?
python -m checkedsql check-wrong          # does the checker catch wrong answers? exits 1: two known blind spots
python -m checkedsql check-right          # does it accept right answers written differently?
python -m checkedsql run --replies replays/claude-code-subagents.json   # rescore recorded replies, offline
python -m checkedsql run --limit 1        # live: one question through claude -p (needs login + allowed network)
python -m checkedsql run                  # live: all 20
python -m checkedsql labels output/runs/run_<time>.json   # template for a person to label each miss
python -m checkedsql report output/runs/run_<time>.json   # the Markdown report, with the labels
```

## What it produces

- `output/runs/run_<time>.json` and `.md`: one row per question (reply, extracted SQL, verdict, why), plus a
  summary saying where the answers came from (`replay` or `claude-cli`), which databases judged them, and whether
  the run stopped.
- `output/checks/<command>_<time>.json`: the full result of each check.
- `RUN_LOG.md`: one appended entry per run: command, commit, input file hashes, result, audit file.

## Failure modes

| # | Failure | What it looks like | What catches it |
|---|---|---|---|
| 1 | **Contract violation** | The model wraps its SQL in a code fence, adds prose, a comment or a second statement | Verdict CONTRACT_VIOLATION. The SQL inside still runs and its would-be verdict is recorded, but it never counts as a MATCH |
| 2 | **Drift** | The README's numbers stop matching the code. The database file is swapped or edited. A gold query is changed. The model or the CLI version changes between runs | `doctor` check H3 recomputes every headline number. `check-gold` compares the database hash and each gold result with `data/MANIFEST.json`. Each run records the CLI version and input hashes |
| 3 | **Accidental match (false positive)** | A wrong query returns the right rows because of how this data happens to look (every Quantity = 1) | The variant database. Known remaining cases: questions 7 and 17 (`check-wrong`) |
| 4 | **False alarm (false negative)** | A right answer is marked wrong: an extra column, or a variant that changed what the question means | `check-right` (11 alternatives). A person labels every miss, with `shape-only` for comparator false negatives |
| 5 | **Wrong or arbitrary gold answer** | The reference answer is a tie or simply wrong | `check-gold` finds errors and tied top-one answers; it cannot find a gold answer that is wrong but runs. Checker mistakes are labelled and counted apart from model errors |
| 6 | **A failed call scored as an answer** | A network block or login problem shows up as 20 wrong answers | Verdict MODEL_ERROR. The run stops after a failed first call and marks the rest NOT_RUN, never WRONG_RESULT |
| 7 | **Unknown provenance** | A replies file was written by someone who saw the gold answers | Not caught. Replies identical to the gold SQL are counted and shown, but a short correct query is often identical. The replay's prompts are committed (`replays/prompts/`) so the setup can be inspected |
| 8 | **Same-family checker** | The model under test and the model that wrote the checker are both Claude, so they may share blind spots | Not caught by code. Partly offset by gold answers written and checked by a person, not by Claude |
