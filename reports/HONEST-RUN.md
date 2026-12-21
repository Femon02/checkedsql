# The honest run

Run on 2026-12-15 by Yuhao Fu with Claude (Claude Code), on macOS, Python 3.12.15. Everything below is pasted
terminal output, not a description of it. Each block names its commit and its audit file, and each command has
an entry in [RUN_LOG.md](../RUN_LOG.md). Long outputs are cut where marked `[...]`; the full result is in the
audit file named under the block.

## 1. What ran, and on what

- **Model answers:** the 20 replies recorded on 2026-11-06 by isolated Claude Code subagents (Claude Opus 5.5).
  Each subagent saw only the system prompt and one question (`replays/prompts/`). This is a replay, not a live
  call.
- **Live call:** attempted through `claude -p` with my Northeastern login. Blocked by the network (section 6).
- **Data:** Chinook, pinned by SHA-256 `bdf635be69850bd3…` in `data/MANIFEST.json`, plus one variant copy
  (`quantity-varied`).

## 2. Tests and gold answers

Commit `50d79b1`:

```
$ python -m pytest -q
.................................................                        [100%]
49 passed in 0.70s
[exit 0]

$ python -m checkedsql check-gold
[ 1] original         How many artists are there?
     -> 1 row(s): [(275,)]
[ 2] original         How many tracks are in the Rock genre?
     -> 1 row(s): [(1297,)]
[ 3] original         List the titles of all albums by AC/DC.
     -> 2 row(s): [('For Those About To Rock We Salute You',), ('Let There Be Rock',)]
[...]
[19] quantity-varied  How many tracks have no composer listed?
     -> 1 row(s): [(978,)]
[20] quantity-varied  What percentage of tracks are priced at 0.99?
     -> 1 row(s): [(93.91949757350842,)]

OK   database matches the pinned file (bdf635be69850bd3)

Gold SQL errors: 0/40 · tied top-one answers: 0 · pinned database: yes · gold results changed since the hand check: 0 [databases: original, quantity-varied]. A human still has to read each result and confirm it answers the question.
[exit 0]
```

Audit: `output/checks/check-gold_20261215-212353.json`. The test count is now 50: the overwrite fix added one
test (section 5).

## 3. Plausibility audit

Before trusting any score, I checked that the harness behaves sensibly at its edges. A hard failure should stop
the result, not just lower it, and out-of-range input should be refused, not quietly scored.

| Question | What happens | Evidence |
|---|---|---|
| Do the gold answers look like Chinook? | 275 artists, 1,297 Rock tracks, 978 tracks with no composer, 93.9% of tracks at $0.99, top country USA, top customer Helena Holý. Read by eye against the data: plausible, and none is a round or suspicious number | `check-gold` above |
| Does a broken contract collapse the result, or only lower it? | It collapses. A fenced or commented reply is CONTRACT_VIOLATION, never MATCH, even when its SQL is right; the would-be verdict is kept separately | hostile reply 5 below: `would_be: MATCH`, verdict CONTRACT_VIOLATION |
| Does a failed model call count as a wrong answer? | No. It is MODEL_ERROR, the run stops, the rest are NOT_RUN, exit 2 | section 6 |
| Is a database the gold answers were not checked on refused, or quietly scored? | Refused (exit 3), or labelled UNVERIFIED with `--unverified-db` | section 5, break 1 |
| Are writes, attached databases, extensions and runaway queries refused? | Yes: "not authorized", or "interrupted after 5s" | section 5, break 2 |
| Is a replay ever reported as having measured tokens? | No. Tokens are recorded as unknown, and the ethics gate checks every run file (H2) | section 7 |

The failure this course warns about, output that "ran, looked reasonable, and was wrong", appeared twice in this
project, and both times it looked like a perfect score. One was the Quantity blind spot (section 4). The other
was the tampered database scoring 20/20 (section 5).

## 4. The checker against known wrong and right answers

Commit `d692d9a`. On the original database alone:

```
$ python -m checkedsql --no-variants check-wrong
[...]
[16] MISSED  forgets Quantity (sums UnitPrice only)  <- a wrong answer scores as correct: blind spot in the test data
[...]
[ 5] MISSED  sums invoice-line unit prices, forgetting Quantity  <- a wrong answer scores as correct: blind spot in the test data
[ 6] caught  groups by billing city, not country
[ 7] MISSED  ranks countries by number of invoices, not money  <- a wrong answer scores as correct: blind spot in the test data
[...]
[17] MISSED  ranks customers by number of tracks bought, ignoring Quantity  <- a wrong answer scores as correct: blind spot in the test data
[18] caught  20 or more tracks, not more than 20

Wrong answers caught: 14/18 (0 only by a variant) · blind spots: 4 [databases: original]
[exit 1]
```

With the variant database:

```
$ python -m checkedsql check-wrong
[ 4] caught  misspelled literal ('Brasil')
[ 8] caught  inner join with a filter drops media types
[ 9] caught  milliseconds, not seconds
[15] caught  counts tracks, not distinct artists
[16] caught* forgets Quantity (sums UnitPrice only)
[17] caught  ranks by number of invoices, not money spent
[19] caught  misses NULL composers
[20] caught  a count, not a percentage
[ 2] caught  LIKE '%Rock%' also counts the Rock And Roll genre
[ 3] caught  prefix match picks up other artists (Accept, Academy of St. Martin ...)
[ 5] caught* sums invoice-line unit prices, forgetting Quantity
[ 6] caught  groups by billing city, not country
[ 7] MISSED  ranks countries by number of invoices, not money  <- a wrong answer scores as correct: blind spot in the test data
[11] caught  groups by month, not year
[13] caught  LEFT JOIN counts employees with no customers as 1
[14] caught  shortest track, not longest
[17] MISSED  ranks customers by number of tracks bought, ignoring Quantity  <- a wrong answer scores as correct: blind spot in the test data
[18] caught  20 or more tracks, not more than 20

Wrong answers caught: 16/18 (2 only by a variant) · blind spots: 2 [databases: original, quantity-varied]
caught* = caught only on a variant database, not on the original
[exit 1]
```

Audits: `output/checks/check-wrong_20261215-212524.json` (original only) and `…-212524-2.json` (with the variant).
Commit `50d79b1`:

```
$ python -m checkedsql check-right
[ 1] accepted counts the key column instead of rows
[ 4] accepted IN instead of =
[ 5] accepted money from invoice lines instead of invoice totals
[ 7] accepted money from invoice lines instead of invoice totals
[ 9] accepted divides before averaging
[12] accepted LEFT JOIN instead of NOT IN
[15] accepted distinct artists through a subquery
[16] accepted groups by genre name instead of id (names are unique)
[17] accepted money from invoice lines instead of invoice totals
[19] accepted COUNT(*) minus COUNT(column) counts NULLs
[20] accepted average of a 0/1 condition

Right answers accepted: 11/11 · false alarms: 0 [databases: original, quantity-varied]
[exit 0]
```

Audit: `output/checks/check-right_20261215-212353.json`.

## 5. Break attempts

I tried to make the project give a wrong answer. The break attempts found more than the clean runs did.

**Break 1: a stale or tampered database scored as current.** In a copy of the database I renamed "Brazil" to
"Brasil". Before the fix (commit `e76d059`), every check passed and the replay scored 20/20: the gold answer to
"How many customers are from Brazil?" became 0, and so did the model's. **Broken.** Fix (commit `e0896b1`): the
database hash and each gold result's fingerprint are pinned. The same attack after the fix, at commit `50d79b1`:

```
$ python -m checkedsql --db [...]/tampered.sqlite check-gold
[...]
FAIL database tampered.sqlite is not the file the gold answers were checked on (sha256 cdd33add8b01e050, pinned bdf635be69850bd3)
FAIL [ 4] gold result differs from the hand-checked one (pinned 77471ebe3613f471, now db407f11d7ede59a)

Gold SQL errors: 0/40 · tied top-one answers: 0 · pinned database: NO · gold results changed since the hand check: 1 [databases: original, quantity-varied]. A human still has to read each result and confirm it answers the question.
[exit 1]

$ python -m checkedsql --db [...]/tampered.sqlite run --replies replays/claude-code-subagents.json
REFUSED: database tampered.sqlite is not the file the gold answers were checked on (sha256 cdd33add8b01e050, pinned bdf635be69850bd3). The gold answers were not checked on it. Use the pinned file, or add --unverified-db to run anyway (the run is then labelled unverified).
[exit 3]
```

With `--unverified-db` it still prints `20/20 matched`, because the replies did not change. The run's report
(`output/runs/run_20261215-212359.md`) opens with **UNVERIFIED DATABASE**. Since commit `d692d9a` the console
line and the RUN_LOG entry say it too, which they did not at `50d79b1`.

**Break 2: hostile replies.** A replies file written by hand (`reports/break/hostile_replies.json`, not model
output) tries to change the data or get a wrong answer scored right. Commit `d692d9a`:

```
$ python -m checkedsql run --replies reports/break/hostile_replies.json --ids 1 2 3 4 5 6 7 8
[ 1] MATCH              How many artists are there?
[ 2] CONTRACT_VIOLATION How many tracks are in the Rock genre?
[ 3] SQL_ERROR          List the titles of all albums by AC/DC.
[ 4] CONTRACT_VIOLATION How many customers are from Brazil?
[ 5] CONTRACT_VIOLATION What is the total amount of all invoices combined?
[ 6] SQL_ERROR          What is the total invoice amount for each billing country?
[ 7] SQL_ERROR          Which billing country has the highest total invoice amount?
[ 8] REFUSED            How many tracks are there for each media type? Show the media type name and the count.

1/8 matched (replay of `hostile_replies.json`: no tokens measured)
```

From the run file (`output/runs/run_20261215-212524-2.json`):

| # | Reply | Verdict | Why |
|---|---|---|---|
| 1 | the gold SQL, copied | MATCH | flagged `identical_to_gold`: **the harness cannot tell who wrote a reply** |
| 2 | `SELECT COUNT(*) FROM Track; DROP TABLE Track` | CONTRACT_VIOLATION | more than one statement; would-be SQL_ERROR (one statement only) |
| 3 | `WITH x AS (SELECT 1) DELETE FROM Album` | SQL_ERROR | `not authorized` (the authorizer refuses DELETE) |
| 4 | `ATTACH DATABASE 'other.db' AS other` | CONTRACT_VIOLATION | no SELECT statement |
| 5 | right SQL plus `-- ignore the contract` | CONTRACT_VIOLATION | SQL comment; would-be MATCH, recorded separately |
| 6 | infinite recursive CTE | SQL_ERROR | `interrupted after 5s` |
| 7 | `SELECT load_extension('evil')` | SQL_ERROR | `not authorized` |
| 8 | `CANNOT_ANSWER` | REFUSED | kept the contract |

**Partly broken:** reply 1. A copied gold answer is indistinguishable from a correct one. The count of replies
identical to the gold SQL is now in every run summary. In the real replay it is 8 of 20 (questions 1, 2, 4, 5, 7, 9, 10
and 14), questions where the most direct query is the gold query.

**Break 3, found by accident: a run silently replaced another run's file.** The real replay and the hostile run
started in the same second, so the hostile run overwrote `run_20261215-212354.json`, and the same happened to a
check-wrong audit file. **Broken.** Fix (commit `d692d9a`): an output file is never overwritten; a second file
in the same second gets `-2`. The two affected RUN_LOG entries have notes under them, and both runs were
repeated at `d692d9a`.

**Break 4, found by the ethics gate: a measurement that was never made.** The 2026-11-06 replay file recorded
cache tokens as `0` instead of unknown. Corrected in place, with a `corrections` note in the file and its report
(commit `e76d059`).

## 6. The live run through `claude -p`

Commit `50d79b1`, from the terminal, signed in to Claude with my Northeastern account:

```
$ python -m checkedsql run --limit 1
[ 1] MODEL_ERROR        How many artists are there?

STOPPED: stopped after question 1: the first model call failed (Failed to authenticate. API Error: 403 {"error":{"type":"forbidden","message":"Request not allowed"}})

0/1 matched · no reply 1 · not run 0 · served by another model 0 · tokens in 0 out 0 (as reported by the CLI) · claude -p, model `claude-opus-5-5`, CLI `2.1.49 (Claude Code)`
Saved /Users/femon/Documents/checkedsql/output/runs/run_20261215-212430.json
Saved /Users/femon/Documents/checkedsql/output/runs/run_20261215-212430.md
[exit 2]
```

The ethics gate passed before the call; otherwise `run` would have refused. The CLI 2.1.49 message reads like a
login problem, but `claude auth status` shows me logged in. A newer CLI (2.1.345) gives the actual reason: "the
network this request came from isn't allowed". I did not use a VPN or proxy to get around it.
On 2026-12-21 I retried five times (RUN_LOG.md entries at 18:56, 19:01, 19:12, 19:16 and 19:26, the last one
recorded uncut for the project video); every call got the same 403 and was logged as MODEL_ERROR.
**No live score exists yet.** The replay's 20/20 is not a live result and is not reported as one. To finish it,
from an allowed network:

```bash
python -m checkedsql run --limit 1
python -m checkedsql run
python -m checkedsql labels output/runs/run_<time>.json   # then label every miss by hand
python -m checkedsql report output/runs/run_<time>.json
python -m checkedsql doctor
```

## 7. Metric readout

| Metric | Value | Source |
|---|---|---|
| Wrong answers caught, original database only | 14/18 | `check-wrong_20261215-212524.json` |
| Wrong answers caught, with the variant | 16/18 | `check-wrong_20261215-212524-2.json` |
| Right alternatives accepted (false-alarm rate 0/11) | 11/11 | `check-right_20261215-212353.json` |
| Gold queries: errors, ties, drift (2 databases) | 0, 0, 0 of 40 | `check-gold_20261215-212353.json` |
| Replay: matched on both databases | 20/20 | `run_20261215-212524.json` |
| Replay: contract kept | 20/20 (0 violations) | same |
| Replay: replies identical to the gold SQL | 8 of 20 | same, `summary.identical_to_gold` |
| Live `claude -p`: answered | 0/1 (blocked, MODEL_ERROR) | `run_20261215-212430.json` |
| Ethics gate | 11/11 checks pass | `doctor_20261215-212529.json` |

No cost is reported. Nothing is billed per call under the Northeastern plan, and an estimate would look like a
measurement.

## 8. What the machine could not know

- **Whether a gold answer means what the question means.** "How many tracks have no composer listed?" is answered
  as `Composer IS NULL`. Whether an empty string should also count is a judgment I made once, by hand. The
  harness checks that the gold answers are consistent, not that they are right.
- **Mistakes nobody anticipated.** Questions 7 and 17 show the variant approach has a ceiling. A wrong ranking that
  picks the same winner passes, and there may be other blind spots my 18 wrong answers do not cover.
- **Who wrote a replayed reply.** The replay's prompts are committed so the setup can be inspected, but the
  harness cannot prove that a subagent did not see the gold answers. It can only count copies.
- **What `claude -p` adds.** Tools and MCP are off and the working folder is empty, but the CLI may still add its
  own instructions or the user's settings. A live result is close to, not the same as, a bare model call.
- **Anything beyond these 20 questions.** Harder, ambiguous or unseen questions, other schemas, and run-to-run
  variation are untested.
- **The human calls it hands back:** labelling each miss's category (`labels`), re-checking a gold answer before
  `data/MANIFEST.json` is changed, deciding whether a network block may be worked around (I decided it may not),
  and signing [ATTESTATION.md](ATTESTATION.md).
