# Verified-data attestation

Prepared 2026-12-15 for CheckedSQL. Claude drafted this file from the repository's own output files. **It is not
valid until Yuhao Fu signs it below.** No script signs it, and a passing ethics gate does not sign it either.

Labels used: **record** (a committed input file) · **script-output** (computed by this repository's code) ·
**local-evidence** (observed on this machine, not by the harness) · **external-source** (reported by another
program or paper) · **model-inference** (written by a language model) · **your-input** (decided or written by
Yuhao Fu) · **missing** (not available, and never filled in).

## 1. The verified-vs-inferred boundary

Every field and number CheckedSQL emits:

| Field | Where it appears | Label | Comes from |
|---|---|---|---|
| question, tag, gold SQL | every run row | record | `data/questions.json`, written and hand-checked by Yuhao (your-input, 2026-10-21) |
| reply | every run row | model-inference | the model's text, verbatim (replay: `replays/claude-code-subagents.json`; live: `claude -p`) |
| model_sql, contract_problems | every run row | script-output | `contract.check()` on the reply |
| verdict, detail, would_be, pred_rows_sample | every run row | script-output | `suite.judge()`: the reply's rows vs the gold rows on each database |
| identical_to_gold | every run row, summary count | script-output | text comparison with the gold SQL (`evaluate._same_text`) |
| stop_reason, served_by, request_id, usage (tokens) | live run rows | external-source | the Claude Code CLI's JSON output; **missing** in a replay (stored as null, never 0) |
| fell_back / fallbacks | live run rows, summary | script-output | computed from the CLI's reported model names |
| run_at, stopped, verdict counts | run summary | script-output | `evaluate.run()` |
| source.kind, source.file, source.argv | run summary | script-output | the command that was run |
| source.how | replay summary | your-input | the `how` sentence in the replies file |
| source.cli_version | live run summary | external-source | `claude --version` |
| suite (databases and their sha256) | run summary | script-output | `suite.Suite`, built from `data/variants.json` (record) |
| database_pinned | run summary, check-gold | script-output | the file's sha256 compared with `data/MANIFEST.json` (record) |
| gold fingerprints, gold_checked_by, gold_checked_on | `data/MANIFEST.json` | record + your-input | fingerprints computed by script on 2026-12-15 from the unchanged file; who checked and when is Yuhao's statement |
| errors, ties, drift | check-gold | script-output | `gold.check_suite()`, `manifest.gold_drift()` |
| wrong answers caught, caught_by, blind spots | check-wrong | script-output | `sensitivity.check()` on `data/wrong_answers.json` (record, written by Claude: model-inference in origin, reviewed by Yuhao) |
| mistake descriptions | check-wrong | model-inference | Claude's one-line description of each wrong answer |
| right answers accepted, false alarms | check-right | script-output | `sensitivity.check_right()` on `data/right_answers.json` (record, written by Claude) |
| PASS/FAIL per check | doctor | script-output | `doctor.privacy()`, `doctor.honesty()` |
| failure category and note for each miss | `run_<time>.labels.json` | your-input | filled in by a person; the code never assigns one |
| commit, input sha256, Python version | RUN_LOG.md | script-output | `runlog.append()` |
| live-run score | nowhere | **missing** | the live call was blocked (HONEST-RUN §6); no number is printed for it |
| dollar cost | nowhere | **missing, on purpose** | nothing is billed per call under the Northeastern plan, and an estimate would look like a measurement |
| prose in README, card, case study, FRICTIONAL | documents | model-inference, reviewed as your-input | drafted by Claude from the output files; every number in them is traced below |

**Give to AI / keep for yourself.** The model writes the SQL. The scripts judge it. Three things stay with Yuhao:
- what each gold answer means;
- what category each miss falls into;
- whether a number may be published.

## 2. Every number traces

| Number (as stated in the README) | Script | Record it came from (RUN_LOG entry) |
|---|---|---|
| 0 errors, 0 ties, 40 checks | `check-gold` | `output/checks/check-gold_20261215-212353.json` (commit `50d79b1`) |
| 14/18 caught, original database only | `check-wrong --no-variants` | `output/checks/check-wrong_20261215-212524.json` (`d692d9a`) |
| 16/18 caught, with the variant | `check-wrong` | `output/checks/check-wrong_20261215-212524-2.json` (`d692d9a`) |
| blind spots: questions 7, 17 | `check-wrong` | same file, `missed_ids` |
| 11/11 accepted | `check-right` | `output/checks/check-right_20261215-212353.json` (`50d79b1`) |
| 20/20 on both databases (replay) | `run --replies` | `output/runs/run_20261215-212524.json` (`d692d9a`) |
| 8 of the 20 identical to the gold SQL | `run --replies` | same file, `summary.identical_to_gold` |
| 0/1 answered live (blocked) | `run --limit 1` | `output/runs/run_20261215-212430.json` (`50d79b1`) |
| 11/11 gate checks pass | `doctor` | `output/checks/doctor_20261215-212529.json` (`d692d9a`) |
| 2009–2012 tied at 83 invoices | by hand, 2026-10-21 | your-input; reproducible with `gold.tie_at_top` (test `test_tie_detector_finds_the_busiest_year_tie`) |
| BIRD: ChatGPT 40.08% (in the films, not this repo's output) | none | external-source: Li et al., NeurIPS 2023, abstract |

`python -m checkedsql doctor` recomputes the first seven rows on every run (check H3, `docs/CLAIMS.json`). If the
code, the data or the README changes so that one no longer holds, the gate fails.

## 3. The ethics gate

### (a) Privacy

The gate scans:
- every file Git would commit, and every line ever added in the Git history, for credential patterns;
- the tracked files for credential-type files and email addresses;
- `src/` for any code that reads an API key.

The repository holds no personal data. Chinook's customers are fictional sample data (`data/NOTICE.md`), and no
private file, transcript or credential is used.

### (b) Honesty

The gate checks that:
- every run says where its answers came from;
- no run records a measurement it did not make;
- every headline number recomputes and appears word for word where it is claimed;
- no placeholder text is left in the README, docs or reports;
- every run has a log entry.

### The gate passing

Commit `d692d9a`:

```
$ python -m checkedsql doctor
PASS  P1 no credential in files Git would commit  (77 text files scanned (72 tracked, 6 untracked))
PASS  P2 no credential in the Git history  (12 commits scanned (every line ever added))
PASS  P3 no credential-type file tracked  (72 tracked files)
PASS  P4 no email address in tracked text files  (personal data check; the .sqlite sample data is binary and fictional (data/NOTICE.md))
PASS  P5 no code reads an API key  (src/ scanned for SDK imports and environment reads)
PASS  P6 untracked files listed (not a failure)  (6 untracked, not ignored: output/checks/check-wrong_20261215-212524-2.json, output/checks/check-wrong_20261215-212524.json, output/runs/run_20261215-212524-2.json, output/runs/run_20261215-212524-2.md, output/runs/run_20261215-212524.json, output/runs/run_20261215-212524.md)
PASS  H1 every run says where its answers came from  (6 runs)
PASS  H2 no run records a measurement it did not make  (6 runs)
PASS  H3 every headline number recomputes and appears where claimed  (7 claims in docs/CLAIMS.json)
PASS  H4 no placeholder text in README, docs or reports  (README.md, AGENTS.md, docs/*.md, reports/*.md)
PASS  H5 every run since the log started has a RUN_LOG.md entry  (5 runs checked; 1 predate the log (run_20261106-170720.json))

Ethics gate: PASS · 11/11 checks pass
A PASS means these specific failures were not found; a person still signs reports/ATTESTATION.md.
[exit 0]
```

The six untracked files listed under P6 were the reruns from that same commit. They were committed right after.
`run` checks this gate before every live call and refuses with exit 3 if it fails (test
`test_run_is_refused_when_the_gate_fails`). The gate failed honestly once: on its first run it found the
2026-11-06 replay file recording 0 tokens it never measured (HONEST-RUN §5, break 4).

**What this gate cannot establish.** A secret in a format it has no pattern for, personal data that is not an
email address, or a sentence in a document that overstates what a number means. Those need a person to read the
repository, which is why the gate does not sign this attestation.

## 4. Signature

I have read this attestation, the README and `reports/HONEST-RUN.md`. To my knowledge every number they state
comes from the record named for it, and nothing in this repository is private.

Signed: ________Yuhao Fu____________   Date: ____2026-12-21________
