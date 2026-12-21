# CheckedSQL

**A text-to-SQL evaluation harness that checks its own checker.**

Yuhao Fu · INFO 7375 Computational Skepticism for AI, Northeastern University · Fall 2026 ·
[MIT License](LICENSE) · instructions for AI agents: [AGENTS.md](AGENTS.md) · for people: [the card](docs/checkedsql.card.md)

## 1. What it is

CheckedSQL asks Claude to turn 20 English questions into SQLite queries on the public
[Chinook](https://github.com/lerocha/chinook-database) music-store database, runs each query read-only, and
compares the result with a hand-checked gold answer. Then it tests the test. It checks whether the gold answers
are sound, whether a wrong query would really be caught, and whether a right query written differently would be
accepted, so that a score of "20/20" means something.

## 2. How to run it

### Install

Python 3.10 or later. From a fresh clone:

```bash
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt && python -m pip install .
```

### Test

```bash
python -m pytest -q                       # offline tests: no login, no API key, no network
```

### Usage

From the project folder:

```bash
python -m checkedsql doctor               # privacy + honesty gate (must pass before a live run)
python -m checkedsql check-gold           # are the gold answers sound? (exit 0)
python -m checkedsql check-wrong          # are wrong answers caught? (exit 1: two known blind spots)
python -m checkedsql check-right          # are right answers accepted? (exit 0)
python -m checkedsql run --replies replays/claude-code-subagents.json   # rescore recorded replies (offline)
```

**Which steps need a model and the internet.** Only a live run:

```bash
python -m checkedsql run --limit 1        # one question first; then: python -m checkedsql run
```

A live run calls Claude through the Claude Code CLI (`claude -p`) with your own Claude login (at Northeastern, the
Claude Premium seat). There is **no API key anywhere**. The code never reads one, and it removes
`ANTHROPIC_API_KEY` from the CLI's environment so a key on your machine cannot be billed instead of your login.
Each call turns off every tool and MCP server, saves no session, and runs from an empty temporary folder, so the
model sees only the system prompt and one question. Everything else, including all the tests, runs offline.

Every command except `labels` and `report` writes an audit file under `output/` and appends an entry to
[RUN_LOG.md](RUN_LOG.md).

## 3. How I validated it

Every number below is recomputed by `python -m checkedsql doctor` (check H3, against
[docs/CLAIMS.json](docs/CLAIMS.json)), and comes from a run recorded in [RUN_LOG.md](RUN_LOG.md).

**Known answers.** 20 questions, each with gold SQL I wrote and checked by hand on 2026-10-21. `check-gold` runs
every gold query on both databases: **0 errors, 0 ties, 40 checks**. A tie matters: my first draft asked for "the
year with the most invoices", and 2009–2012 are all tied at 83, so the gold answer was an arbitrary pick. The
database file and each gold result are pinned by hash in [data/MANIFEST.json](data/MANIFEST.json), so a changed
database or gold query fails `check-gold` instead of passing quietly.

**Both kinds of error, measured on the checker itself:**

| Check | Original database only | Original + variant |
|---|---|---|
| Deliberately wrong answers caught (`check-wrong`) | 14/18 caught | **16/18 caught** |
| Correct alternatives accepted (`check-right`) | 11/11 | **11/11 accepted** |

On the published data alone, four wrong answers score as correct. Every `InvoiceLine.Quantity` in Chinook is 1,
so a query that forgets Quantity gets the right numbers. Following Zhong, Yu and Klein (EMNLP 2020), every
query is also judged on a variant copy of the database (`data/variants.json`). In that copy Quantity is 1, 2 or 3,
and each invoice total is recomputed from its lines, so correct alternatives still agree. That closes two of the
four. **Remaining blind spots: questions 7, 17.** There, a wrong ranking (by number of invoices, or by price
without Quantity) happens to pick the same winner. They are locked into the tests, so a change in either
direction fails.

**The model's answers.** The 20 recorded replies score **20/20 on both databases**. These are a replay, not a live
run (below). 8 of the 20 replies are word for word the gold SQL. For short questions like "How many artists are
there?" that is expected, but the run report shows it, because a replay cannot prove who wrote its replies.

**Break attempts** (full output in [reports/HONEST-RUN.md](reports/HONEST-RUN.md)):

- I swapped in a copy of the database with "Brazil" renamed "Brasil". The old version scored it 20/20: the gold
  answer and the model's answer both became 0. Now `check-gold` fails, and `run` refuses the file.
- A hostile replies file tried DROP, DELETE inside a CTE, ATTACH, a comment, a runaway recursive query and
  `load_extension`. None changed the data or scored as a match.

**Privacy and honesty gate.** `doctor` scans every committable file and the whole Git history for credentials,
looks for email addresses and for any code that reads an API key, and checks that no run records something it did
not measure. On its first run it found a real problem: the 2026-11-06 replay file recorded cache tokens as 0 instead
of "not measured". That file is corrected, with a visible note in it.

**The live run.** Not done yet. On 2026-12-15 every `claude -p` call from my network was blocked with HTTP 403:
"the network this request came from isn't allowed". The harness records that as MODEL_ERROR and stops after the
first question instead of scoring 20 failures. I did not work around the block. The live run is the next step,
from an allowed network. I retried on 2026-12-21: five more `run --limit 1` calls, all logged in `RUN_LOG.md`
(the last one shown live, uncut, in the [project video](https://github.com/Femon02/info-7375-computational-skepticism-for-ai/blob/main/fall-2026/yuhao-f/final-project/checkedsql-final-video.mp4)), and all five got the same 403.

What the validation does **not** show is in [the card](docs/checkedsql.card.md#what-it-cannot-verify) and in
[reports/ATTESTATION.md](reports/ATTESTATION.md).

## 4. Why I made these decisions

- **Test the checker, not just the model.** A perfect score on 20 easy questions told me more about my test than
  about the model, so the effort went into finding where the checker is fooled. A checker that flags everything
  catches every bug and is useless, so it is measured in both directions: wrong answers caught, and right answers
  accepted.
- **A variant database instead of more questions.** More questions on the same data would have hidden the same
  Quantity mistake. The 2020 test-suite paper's fix, comparing on more than one database, targets it directly.
  My first variant changed only Quantity. That would have marked correct "money from invoice totals" queries wrong,
  so the variant recomputes the totals too.
- **Report the two remaining blind spots.** I could have kept adding variants until check-wrong read 18/18 on my
  own 18 wrong answers. That would measure how well I fit my own test, not how good the checker is.
- **`claude -p`, not the API.** The course forbids API keys. The CLI with tools off, no MCP, no saved session and an
  empty working folder is the closest I can get to a bare model call. The remaining difference is stated as a limitation.
- **No cost figure.** Under the Northeastern plan nothing is billed per call. I removed the price table instead
  of printing an estimate that would look like a measurement.
- **A failed call is an error, not an answer.** A blocked network must never look like 20 wrong answers.
- **Pin the data.** The gold answers were checked by hand on one exact file. The "Brasil" break showed that
  anything else must be refused or labelled.

The dated record of each decision, including the ones that went wrong, is [FRICTIONAL.md](FRICTIONAL.md).

## Repository map

| Path | What it holds |
|---|---|
| `src/checkedsql/` | The harness: `db` (read-only guard), `contract`, `compare`, `gold`, `suite` (variants), `sensitivity` (wrong/right answers), `manifest` (pins), `model` (`claude -p`), `replay`, `evaluate`, `report`, `labels`, `runlog`, `doctor`, `cli` |
| `data/` | Chinook (MIT, [NOTICE](data/NOTICE.md)), questions + gold SQL, wrong answers, right answers, variants, MANIFEST |
| `replays/` | The 20 recorded replies and the exact prompt each subagent saw |
| `output/` | Every run and check this repository reports, as written by the tools |
| `reports/` | [ATTESTATION.md](reports/ATTESTATION.md), [HONEST-RUN.md](reports/HONEST-RUN.md), break-attempt inputs |
| `docs/` | [The card](docs/checkedsql.card.md), [CLAIMS.json](docs/CLAIMS.json), [case study](docs/CASE-STUDY.md), the first draft script |
| `tests/` | Offline tests: no login, no key, no network |
| `AGENTS.md`, `FRICTIONAL.md`, `RUN_LOG.md`, `SOURCES.md` | Agent instructions, process log, run log, who did what |

**Troubleshooting (macOS).** If `python -m checkedsql` says "No module named checkedsql" after
`pip install -e .`, use `pip install .` instead. On my Mac the editable install's `.pth` file was marked hidden,
and Python 3.12 skips hidden `.pth` files.

## Credits

- Chinook database © Luis Rocha, MIT License: see `data/NOTICE.md`.
- Questions, gold SQL, the tie finding, and every decision about what this repository claims: Yuhao Fu.
- Code, wrong and right answers, and drafts of these documents: written with Claude (Anthropic), reviewed and run by me.
  See [SOURCES.md](SOURCES.md).
- Prior work: Yu et al., Spider (EMNLP 2018); Li et al., BIRD (NeurIPS 2023); Zhong, Yu and Klein, "Semantic
  Evaluation for Text-to-SQL with Distilled Test Suites" (EMNLP 2020).
