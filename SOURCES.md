# Sources and contributions

## What I did (Yuhao Fu)
- Chose the project and the Chinook database.
- Wrote the 20 questions and their gold SQL (`data/questions.json`), and checked each gold answer by hand (2026-10-21).
- Found the tied "busiest year" gold answer by hand on 2026-10-21.
- Chose the replay approach when I had no API key, reviewed the results and decided what goes in this repo.
- 2026-12-15: chose to keep CheckedSQL as the final project, to switch to `claude -p`, not to work around the
  network block, and to report the two remaining blind spots rather than tune them away. Review every document
  in this repository, and sign the attestation (`reports/ATTESTATION.md`): no tool signs it for me.

## What Claude did (Anthropic; Claude Opus 5.5 in Claude Code)
- Wrote the first draft script, `docs/run_eval_draft_2026-10-21.py`.
- Wrote the `checkedsql` package and its tests: the read-only guard, contract check, comparator, tie detector,
  wrong- and right-answer checks, variant databases, data pinning, `claude -p` backend, replay mode, run log,
  ethics gate, labels and report.
- Wrote the wrong answers (`data/wrong_answers.json`), the right alternatives (`data/right_answers.json`) and the
  variant (`data/variants.json`). Found the Quantity = 1 blind spot when one of the wrong answers still matched,
  and the "Brasil" break when it tried a tampered database.
- Drafted the README, AGENTS.md, the card, the case study, the reports and the FRICTIONAL entries from the record;
  I corrected them.
- Answered the 20 questions in the replay: 20 separate fresh subagents, one question each, prompts in
  `replays/prompts/`, replies verbatim in `replays/claude-code-subagents.json`.

The model that answered the questions and the model that wrote the checker are the same model family.
That is a real limitation: a checker can share the blind spots of the thing it checks.

## Data and prior work
- Chinook database, Luis Rocha, MIT License: see `data/NOTICE.md`.
- The variant-database idea: Zhong, Yu and Klein, "Semantic Evaluation for Text-to-SQL with Distilled Test
  Suites", EMNLP 2020.
