# Run log

Appended automatically by `python -m checkedsql`, one entry per run. Do not edit entries; add a note under one if it needs explaining.

## 2026-12-15T21:23:53+08:00 · check-gold

- Command: `python -m checkedsql check-gold`
- Commit: `50d79b1`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `data/MANIFEST.json` sha256 `502112ac9f328be7`
- Result: Gold SQL errors: 0/40 · tied top-one answers: 0 · pinned database: yes · gold results changed since the hand check: 0 [databases: original, quantity-varied]
- Audit: `output/checks/check-gold_20261215-212353.json`

## 2026-12-15T21:23:53+08:00 · check-wrong

- Command: `python -m checkedsql --no-variants check-wrong`
- Commit: `50d79b1`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/wrong_answers.json` sha256 `8cf910e12a405691`
- Result: Wrong answers caught: 14/18 (0 only by a variant) · blind spots: 4 [databases: original] (questions 16, 5, 7, 17)
- Audit: `output/checks/check-wrong_20261215-212353.json`
- Note (2026-12-15, Yuhao Fu with Claude): this audit file was overwritten 0 s later by the next check-wrong run, which started in the same second. The result line above is this run's own; the file now holds the next run's result. Bug fixed in the next commit (output files are never overwritten); rerun below.

## 2026-12-15T21:23:53+08:00 · check-wrong

- Command: `python -m checkedsql check-wrong`
- Commit: `50d79b1`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `data/wrong_answers.json` sha256 `8cf910e12a405691`
- Result: Wrong answers caught: 16/18 (2 only by a variant) · blind spots: 2 [databases: original, quantity-varied] (questions 7, 17)
- Audit: `output/checks/check-wrong_20261215-212353.json`

## 2026-12-15T21:23:53+08:00 · check-right

- Command: `python -m checkedsql check-right`
- Commit: `50d79b1`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `data/right_answers.json` sha256 `d120e6d2e4e67513`
- Result: Right answers accepted: 11/11 · false alarms: 0 [databases: original, quantity-varied]
- Audit: `output/checks/check-right_20261215-212353.json`

## 2026-12-15T21:23:54+08:00 · run

- Command: `python -m checkedsql run --replies replays/claude-code-subagents.json`
- Commit: `50d79b1`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `replays/claude-code-subagents.json` sha256 `4ac3c84a36769cab`
- Result: 20/20 matched (replay of `claude-code-subagents.json`: no tokens measured)
- Audit: `output/runs/run_20261215-212354.json`
- Audit: `output/runs/run_20261215-212354.md`
- Note (2026-12-15, Yuhao Fu with Claude): this run file was overwritten by the hostile-replies run below, which started in the same second. The result line above is this run's own; the file now holds the hostile run. Bug fixed in the next commit; rerun below.

## 2026-12-15T21:23:59+08:00 · run

- Command: `python -m checkedsql run --replies reports/break/hostile_replies.json --ids 1 2 3 4 5 6 7 8`
- Commit: `50d79b1`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `reports/break/hostile_replies.json` sha256 `1047195b7d3213f2`
- Result: 1/8 matched (replay of `hostile_replies.json`: no tokens measured)
- Audit: `output/runs/run_20261215-212354.json`
- Audit: `output/runs/run_20261215-212354.md`

## 2026-12-15T21:23:59+08:00 · check-gold

- Command: `python -m checkedsql --db /private/tmp/claude-501/s/746081932824/scratchpad/transcript/tampered.sqlite check-gold`
- Commit: `50d79b1`
- Python: 3.12.15
- Input: `/private/tmp/claude-501/s/746081932824/scratchpad/transcript/tampered.sqlite` sha256 `cdd33add8b01e050`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `data/MANIFEST.json` sha256 `502112ac9f328be7`
- Result: Gold SQL errors: 0/40 · tied top-one answers: 0 · pinned database: NO · gold results changed since the hand check: 1 [databases: original, quantity-varied]
- Audit: `output/checks/check-gold_20261215-212359.json`

## 2026-12-15T21:23:59+08:00 · run

- Command: `python -m checkedsql --db /private/tmp/claude-501/s/746081932824/scratchpad/transcript/tampered.sqlite run --replies replays/claude-code-subagents.json --unverified-db`
- Commit: `50d79b1`
- Python: 3.12.15
- Input: `/private/tmp/claude-501/s/746081932824/scratchpad/transcript/tampered.sqlite` sha256 `cdd33add8b01e050`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `replays/claude-code-subagents.json` sha256 `4ac3c84a36769cab`
- Result: 20/20 matched (replay of `claude-code-subagents.json`: no tokens measured)
- Audit: `output/runs/run_20261215-212359.json`
- Audit: `output/runs/run_20261215-212359.md`

## 2026-12-15T21:24:33+08:00 · run

- Command: `python -m checkedsql run --limit 1`
- Commit: `50d79b1`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Result: 0/1 matched · no reply 1 · not run 0 · served by another model 0 · tokens in 0 out 0 (as reported by the CLI) · claude -p, model `claude-opus-5-5`, CLI `2.1.49 (Claude Code)` · STOPPED: stopped after question 1: the first model call failed (Failed to authenticate. API Error: 403 {"error":{"type":"forbidden","message":"Request not allowed"}})
- Audit: `output/runs/run_20261215-212430.json`
- Audit: `output/runs/run_20261215-212430.md`

## 2026-12-15T21:25:24+08:00 · check-wrong

- Command: `python -m checkedsql --no-variants check-wrong`
- Commit: `d692d9a`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/wrong_answers.json` sha256 `8cf910e12a405691`
- Result: Wrong answers caught: 14/18 (0 only by a variant) · blind spots: 4 [databases: original] (questions 16, 5, 7, 17)
- Audit: `output/checks/check-wrong_20261215-212524.json`

## 2026-12-15T21:25:24+08:00 · check-wrong

- Command: `python -m checkedsql check-wrong`
- Commit: `d692d9a`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `data/wrong_answers.json` sha256 `8cf910e12a405691`
- Result: Wrong answers caught: 16/18 (2 only by a variant) · blind spots: 2 [databases: original, quantity-varied] (questions 7, 17)
- Audit: `output/checks/check-wrong_20261215-212524-2.json`

## 2026-12-15T21:25:24+08:00 · run

- Command: `python -m checkedsql run --replies replays/claude-code-subagents.json`
- Commit: `d692d9a`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `replays/claude-code-subagents.json` sha256 `4ac3c84a36769cab`
- Result: 20/20 matched (replay of `claude-code-subagents.json`: no tokens measured)
- Audit: `output/runs/run_20261215-212524.json`
- Audit: `output/runs/run_20261215-212524.md`

## 2026-12-15T21:25:29+08:00 · run

- Command: `python -m checkedsql run --replies reports/break/hostile_replies.json --ids 1 2 3 4 5 6 7 8`
- Commit: `d692d9a`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `reports/break/hostile_replies.json` sha256 `1047195b7d3213f2`
- Result: 1/8 matched (replay of `hostile_replies.json`: no tokens measured)
- Audit: `output/runs/run_20261215-212524-2.json`
- Audit: `output/runs/run_20261215-212524-2.md`

## 2026-12-15T21:25:29+08:00 · doctor

- Command: `python -m checkedsql doctor`
- Commit: `d692d9a`
- Python: 3.12.15
- Result: Ethics gate: PASS · 11/11 checks pass
- Audit: `output/checks/doctor_20261215-212529.json`

## 2026-12-15T21:27:37+08:00 · doctor

- Command: `python -m checkedsql doctor`
- Commit: `22e2f59`
- Python: 3.12.15
- Result: Ethics gate: PASS · 11/11 checks pass
- Audit: `output/checks/doctor_20261215-212737.json`

## 2026-12-15T21:39:04+08:00 · doctor

- Command: `python -m checkedsql doctor`
- Commit: `ea6c839` (plus uncommitted changes)
- Python: 3.12.15
- Result: Ethics gate: PASS · 11/11 checks pass
- Audit: `output/checks/doctor_20261215-213904.json`

## 2026-12-15T21:39:41+08:00 · doctor

- Command: `python -m checkedsql doctor`
- Commit: `3fe5413` (plus uncommitted changes)
- Python: 3.12.15
- Result: Ethics gate: PASS · 11/11 checks pass
- Audit: `output/checks/doctor_20261215-213941.json`

## 2026-12-21T18:55:10+08:00 · doctor

- Command: `python -m checkedsql doctor`
- Commit: `78fc144`
- Python: 3.12.15
- Result: Ethics gate: PASS · 11/11 checks pass
- Audit: `output/checks/doctor_20261221-185510.json`

## 2026-12-21T18:55:28+08:00 · check-wrong

- Command: `python -m checkedsql check-wrong`
- Commit: `78fc144`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `data/wrong_answers.json` sha256 `8cf910e12a405691`
- Result: Wrong answers caught: 16/18 (2 only by a variant) · blind spots: 2 [databases: original, quantity-varied] (questions 7, 17)
- Audit: `output/checks/check-wrong_20261221-185528.json`

## 2026-12-21T18:56:05+08:00 · run

- Command: `python -m checkedsql run --replies replays/claude-code-subagents.json`
- Commit: `78fc144`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `replays/claude-code-subagents.json` sha256 `4ac3c84a36769cab`
- Result: 20/20 matched (replay of `claude-code-subagents.json`: no tokens measured)
- Audit: `output/runs/run_20261221-185605.json`
- Audit: `output/runs/run_20261221-185605.md`

## 2026-12-21T18:56:48+08:00 · run

- Command: `python -m checkedsql run --limit 1`
- Commit: `78fc144`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Result: 0/1 matched · no reply 1 · not run 0 · served by another model 0 · tokens in 0 out 0 (as reported by the CLI) · claude -p, model `claude-opus-5-5`, CLI `2.1.49 (Claude Code)` · STOPPED: stopped after question 1: the first model call failed (Failed to authenticate. API Error: 403 {"error":{"type":"forbidden","message":"Request not allowed"}})
- Audit: `output/runs/run_20261221-185646.json`
- Audit: `output/runs/run_20261221-185646.md`

## 2026-12-21T18:59:31+08:00 · doctor

- Command: `python -m checkedsql doctor`
- Commit: `78fc144`
- Python: 3.12.15
- Result: Ethics gate: PASS · 11/11 checks pass
- Audit: `output/checks/doctor_20261221-185931.json`

## 2026-12-21T18:59:56+08:00 · check-wrong

- Command: `python -m checkedsql check-wrong`
- Commit: `78fc144`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `data/wrong_answers.json` sha256 `8cf910e12a405691`
- Result: Wrong answers caught: 16/18 (2 only by a variant) · blind spots: 2 [databases: original, quantity-varied] (questions 7, 17)
- Audit: `output/checks/check-wrong_20261221-185956.json`

## 2026-12-21T19:00:31+08:00 · run

- Command: `python -m checkedsql run --replies replays/claude-code-subagents.json`
- Commit: `78fc144`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `replays/claude-code-subagents.json` sha256 `4ac3c84a36769cab`
- Result: 20/20 matched (replay of `claude-code-subagents.json`: no tokens measured)
- Audit: `output/runs/run_20261221-190031.json`
- Audit: `output/runs/run_20261221-190031.md`

## 2026-12-21T19:01:03+08:00 · run

- Command: `python -m checkedsql run --limit 1`
- Commit: `78fc144`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Result: 0/1 matched · no reply 1 · not run 0 · served by another model 0 · tokens in 0 out 0 (as reported by the CLI) · claude -p, model `claude-opus-5-5`, CLI `2.1.49 (Claude Code)` · STOPPED: stopped after question 1: the first model call failed (Failed to authenticate. API Error: 403 {"error":{"type":"forbidden","message":"Request not allowed"}})
- Audit: `output/runs/run_20261221-190101.json`
- Audit: `output/runs/run_20261221-190101.md`

## 2026-12-21T19:10:43+08:00 · doctor

- Command: `python -m checkedsql doctor`
- Commit: `59bcece`
- Python: 3.12.15
- Result: Ethics gate: PASS · 11/11 checks pass
- Audit: `output/checks/doctor_20261221-191043.json`

## 2026-12-21T19:11:04+08:00 · check-wrong

- Command: `python -m checkedsql check-wrong`
- Commit: `59bcece`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `data/wrong_answers.json` sha256 `8cf910e12a405691`
- Result: Wrong answers caught: 16/18 (2 only by a variant) · blind spots: 2 [databases: original, quantity-varied] (questions 7, 17)
- Audit: `output/checks/check-wrong_20261221-191104.json`

## 2026-12-21T19:11:36+08:00 · run

- Command: `python -m checkedsql run --replies replays/claude-code-subagents.json`
- Commit: `59bcece`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `replays/claude-code-subagents.json` sha256 `4ac3c84a36769cab`
- Result: 20/20 matched (replay of `claude-code-subagents.json`: no tokens measured)
- Audit: `output/runs/run_20261221-191136.json`
- Audit: `output/runs/run_20261221-191136.md`

## 2026-12-21T19:12:04+08:00 · run

- Command: `python -m checkedsql run --limit 1`
- Commit: `59bcece`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Result: 0/1 matched · no reply 1 · not run 0 · served by another model 0 · tokens in 0 out 0 (as reported by the CLI) · claude -p, model `claude-opus-5-5`, CLI `2.1.49 (Claude Code)` · STOPPED: stopped after question 1: the first model call failed (Failed to authenticate. API Error: 403 {"error":{"type":"forbidden","message":"Request not allowed"}})
- Audit: `output/runs/run_20261221-191202.json`
- Audit: `output/runs/run_20261221-191202.md`

## 2026-12-21T19:15:39+08:00 · doctor

- Command: `python -m checkedsql doctor`
- Commit: `59bcece`
- Python: 3.12.15
- Result: Ethics gate: PASS · 11/11 checks pass
- Audit: `output/checks/doctor_20261221-191539.json`

## 2026-12-21T19:15:57+08:00 · check-wrong

- Command: `python -m checkedsql check-wrong`
- Commit: `59bcece`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `data/wrong_answers.json` sha256 `8cf910e12a405691`
- Result: Wrong answers caught: 16/18 (2 only by a variant) · blind spots: 2 [databases: original, quantity-varied] (questions 7, 17)
- Audit: `output/checks/check-wrong_20261221-191557.json`

## 2026-12-21T19:16:27+08:00 · run

- Command: `python -m checkedsql run --replies replays/claude-code-subagents.json`
- Commit: `59bcece`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `replays/claude-code-subagents.json` sha256 `4ac3c84a36769cab`
- Result: 20/20 matched (replay of `claude-code-subagents.json`: no tokens measured)
- Audit: `output/runs/run_20261221-191627.json`
- Audit: `output/runs/run_20261221-191627.md`

## 2026-12-21T19:16:57+08:00 · run

- Command: `python -m checkedsql run --limit 1`
- Commit: `59bcece`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Result: 0/1 matched · no reply 1 · not run 0 · served by another model 0 · tokens in 0 out 0 (as reported by the CLI) · claude -p, model `claude-opus-5-5`, CLI `2.1.49 (Claude Code)` · STOPPED: stopped after question 1: the first model call failed (Failed to authenticate. API Error: 403 {"error":{"type":"forbidden","message":"Request not allowed"}})
- Audit: `output/runs/run_20261221-191655.json`
- Audit: `output/runs/run_20261221-191655.md`

## 2026-12-21T19:25:47+08:00 · doctor

- Command: `python -m checkedsql doctor`
- Commit: `59bcece`
- Python: 3.12.15
- Result: Ethics gate: PASS · 11/11 checks pass
- Audit: `output/checks/doctor_20261221-192547.json`

## 2026-12-21T19:26:06+08:00 · check-wrong

- Command: `python -m checkedsql check-wrong`
- Commit: `59bcece`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `data/wrong_answers.json` sha256 `8cf910e12a405691`
- Result: Wrong answers caught: 16/18 (2 only by a variant) · blind spots: 2 [databases: original, quantity-varied] (questions 7, 17)
- Audit: `output/checks/check-wrong_20261221-192606.json`

## 2026-12-21T19:26:32+08:00 · run

- Command: `python -m checkedsql run --replies replays/claude-code-subagents.json`
- Commit: `59bcece`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Input: `replays/claude-code-subagents.json` sha256 `4ac3c84a36769cab`
- Result: 20/20 matched (replay of `claude-code-subagents.json`: no tokens measured)
- Audit: `output/runs/run_20261221-192632.json`
- Audit: `output/runs/run_20261221-192632.md`

## 2026-12-21T19:26:56+08:00 · run

- Command: `python -m checkedsql run --limit 1`
- Commit: `59bcece`
- Python: 3.12.15
- Input: `data/Chinook_Sqlite.sqlite` sha256 `bdf635be69850bd3`
- Input: `data/questions.json` sha256 `0f3298dafcec23de`
- Input: `data/variants.json` sha256 `405e7790212cf048`
- Result: 0/1 matched · no reply 1 · not run 0 · served by another model 0 · tokens in 0 out 0 (as reported by the CLI) · claude -p, model `claude-opus-5-5`, CLI `2.1.49 (Claude Code)` · STOPPED: stopped after question 1: the first model call failed (Failed to authenticate. API Error: 403 {"error":{"type":"forbidden","message":"Request not allowed"}})
- Audit: `output/runs/run_20261221-192654.json`
- Audit: `output/runs/run_20261221-192654.md`

## 2026-12-21T19:36:25+08:00 · doctor

- Command: `python -m checkedsql doctor`
- Commit: `7ee95f7` (plus uncommitted changes)
- Python: 3.12.15
- Result: Ethics gate: PASS · 11/11 checks pass
- Audit: `output/checks/doctor_20261221-193625.json`
