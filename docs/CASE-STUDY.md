# Case study: a text-to-SQL score you can check

**Yuhao Fu** · built Oct–Dec 2026 · Python, SQLite, Claude Code · code: https://github.com/Femon02/checkedsql

## The problem

Imagine an analytics lead deciding whether to let a language model answer business questions against the
company database. The usual evidence is a benchmark score: the model's queries returned the expected rows on N
questions. That score has a hidden dependency. It is only as good as the checker that produced it, and checkers
fail quietly in two ways:

- **They pass wrong answers.** When the data happens to make a wrong query return the right rows, the mistake
  scores as correct. Zhong, Yu and Klein (EMNLP 2020) showed that comparing results on a single database "might
  create false positives".
- **They fail right answers.** A correct query written a different way can be marked wrong by a rigid comparison.

Either way, the analytics lead sees a confident number and cannot tell how much of it is real. The cost of
believing it is a model answering production questions with queries that only looked right on the test data.

## What I built

CheckedSQL is a small evaluation harness in Python with no runtime dependencies. It asks Claude, through the
Claude Code CLI with no API key, to answer 20 English questions as SQLite queries on the public Chinook
music-store database. Then it judges every reply, and it judges itself.

```
question ──► claude -p (tools off, empty folder) ──► reply
                                                     │
                          contract check (one SELECT or CANNOT_ANSWER)
                                                     │
            read-only SQLite (authorizer, 5 s limit) │
        ┌───────────── original database ◄───────────┤
        └───────────── variant database  ◄───────────┘   MATCH only if the rows match on both
                                                     │
   self-tests: check-gold · check-wrong · check-right · pinned data hashes · privacy/honesty gate
                                                     │
                     output/runs/*.json + report + RUN_LOG.md entry
```

- **Safety:** model-written SQL runs on a read-only connection behind an authorizer that refuses anything but
  reading, with a time limit and a row cap.
- **Self-tests:** the gold answers are checked for errors and ties. A set of deliberately wrong queries must be
  caught, and a set of correct alternatives must be accepted.
- **Provenance:** every run records where its answers came from and appends a log entry with the commit and the
  input hashes. The database is pinned by hash. A privacy and honesty gate must pass before any live run.

## The measurable improvement

The checker's own catch rate on 18 deliberately wrong queries:

| | Wrong answers caught | Right alternatives accepted |
|---|---|---|
| Original database only | 14/18 caught | 11/11 |
| Original + one variant database | **16/18 caught** | **11/11 accepted** |

The four misses on the original data trace to one fact about Chinook: every `InvoiceLine.Quantity` is 1, so
forgetting to multiply by Quantity changes nothing. A variant copy with Quantity 1–3 catches two of them. Its
invoice totals are recomputed so the data stays consistent, which means the correct alternatives are still
accepted: the fix added no false alarms. Each number comes from a command anyone can rerun (`check-wrong`,
`check-right`), and an automated check fails if the README and the code ever disagree on it.

## Verified vs. inferred

| Verified by the harness | Not verified, and labelled as such |
|---|---|
| A reply's rows equal the gold rows on both databases | That a gold answer is what the question *means* (a person judged that, once) |
| The reply kept the output contract | Which model wrote a replayed reply, or whether its writer saw the gold answers |
| The database is the exact file the gold answers were checked on | How the model does on harder, ambiguous or unseen questions |
| No credential or email is in the files or the Git history | How much the model's answers vary from run to run |
| Every headline number still matches what the code computes | What extra context the Claude CLI adds around the prompt |

## Failure modes, and the one limitation it cannot verify

1. **Accidental matches.** Two remain (questions 7 and 17). A wrong ranking happens to pick the same winner, and
   changing Quantity does not change that. They are documented and locked into the tests, not tuned away.
2. **Drift.** A swapped database fooled the first version completely: with "Brazil" renamed "Brasil", it still
   scored 20/20. The database and every gold result are now pinned by hash, and a mismatch fails or is labelled.
3. **Contract violations.** Fenced, commented or multi-statement replies are recorded as violations, never
   repaired into a match.
4. **Failed calls.** A blocked network is recorded as an error and stops the run. It is never scored as 20
   wrong answers.

**The limitation it cannot verify:** a wrong query that agrees with the gold query on every database I thought to
build. The harness can only catch the mistakes someone anticipated when designing its variants. The two known
blind spots show that this is a real gap, not a theoretical one.

## Status, stated plainly

The 20 model replies scored so far are a **replay**. They came from 20 isolated Claude Code subagents, each given
only the system prompt and one question, and were recorded verbatim. They score 20/20 on both databases. The live
`claude -p` run was blocked by my network on 2026-12-15 (HTTP 403, "the network this request came from isn't
allowed"), and the harness recorded it as such instead of scoring it. Five retries on 2026-12-21 got the same 403. The live
run is the next step.

## Demo

- [Project video](https://github.com/Femon02/info-7375-computational-skepticism-for-ai/blob/main/fall-2026/yuhao-f/final-project/checkedsql-final-video.mp4) (3:15), with an uncut live terminal segment: the tests, the ethics gate, the
  wrong-answer check, the replay and the blocked live call, as they ran.
- [The pull request](https://github.com/Femon02/checkedsql/pull/1) with the full diff.

## Try it

```bash
git clone https://github.com/Femon02/checkedsql && cd checkedsql
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt && python -m pip install .
python -m pytest -q && python -m checkedsql check-wrong
```

The full validation, break attempts and terminal output are in the repository's `README.md` and
`reports/HONEST-RUN.md`.
