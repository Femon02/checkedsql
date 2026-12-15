# Frictional log: CheckedSQL

Yuhao Fu · INFO 7375 Computational Skepticism for AI · Fall 2026

Entries dated before 2026-12-15 are **retrospective**. I wrote them on 2026-12-15 from the commit history, the
run files in this repository and the build log of my two project films. The repository's first two commits both
carry the time 2026-11-06 17:10. Before that date the work lived in a folder that was not under Git, so those
two commits are not a record of when each piece was written. From 2026-12-15 on, each entry is written at the time
of the work it describes, and points to its commit.

Claude (Opus 5.5, in Claude Code) drafted these entries with me from that record. I read every entry and corrected it.

## Dated entry

Date (mark retrospective entries): 2026-10-21 (retrospective)
What I tried and expected: Pick a project a stranger can check, not one that only looks impressive. I wrote 20 English questions about the public Chinook music-store database, with a gold SQL answer for each, and asked Claude for a first script that sends each question to the model and compares the result rows with the gold rows. I expected the hard part to be the model.
What happened / what I found difficult or checked: Before trusting my own gold answers I ran them all. All 20 ran without errors, but running is not being right. Checked by hand, the question "which year had the most invoices?" turned out to have no single answer: 2009, 2010, 2011 and 2012 all have 83 invoices, so my `ORDER BY … LIMIT 1` gold query just picked one.
What I did next: Replaced that question, and decided that the checker's own mistakes would be a separate failure category, never counted against the model.
What Claude or another person contributed: Claude wrote the first draft script (`docs/run_eval_draft_2026-10-21.py`). I chose the project and the database, wrote the questions and the gold SQL, and found the tie by hand.
What I understand now / still do not understand: A gold answer can be wrong in ways that do not raise an error. I did not yet know how many other gold answers were only accidentally right.
Evidence, commit, and next step: commit `b84d372` (original files and the draft script). Next: make the tie check automatic.

## Dated entry

Date (mark retrospective entries): 2026-11-06 (retrospective)
What I tried and expected: Turn the draft into a tested package: read-only database guard, an output contract (one SELECT or `CANNOT_ANSWER`), an order-insensitive comparator, an automatic tie detector, hand labels for every miss, and a report. Then run the 20 questions on the API, one question first.
What happened / what I found difficult or checked: I had no Anthropic API key, so the live mode could not run. Instead I replayed the test: 20 fresh Claude subagents in Claude Code, each seeing only the system prompt and one question, with the replies saved word for word. The first batch failed because the prompt files were in a temporary folder that was deleted before the subagents read them. The replay scored 20/20. That looked too good to mean much, so Claude wrote 8 deliberately wrong answers to test the checker itself. 7 were caught. The miss was question 16: every `InvoiceLine.Quantity` in Chinook is 1, so a query that forgets to multiply by Quantity returns exactly the right numbers.
What I did next: Moved the prompts into the repository (`replays/prompts/`) and reran. Made the blind spot a test that fails if it changes (`test_wrong_answers_are_caught_except_the_known_quantity_blind_spot`). Published the repository.
What Claude or another person contributed: Claude wrote the package, the 28 tests and the wrong answers, and answered the 20 questions as the replay subagents. I chose the replay instead of pretending to have an API run, reviewed the results and decided what went into the repository.
What I understand now / still do not understand: A perfect score on 20 easy questions says more about the test than the model. Even a hand-checked gold answer can fail to tell a wrong query from a right one, when the data happens to make them agree. I did not know how to fix that yet.
Evidence, commit, and next step: commit `4a3c927`; `results/run_20261106-170720.json`; `python -m checkedsql check-wrong` prints 7/8. Next: close the Quantity blind spot.

## Dated entry

Date (mark retrospective entries): 2026-11-24 (retrospective)
What I tried and expected: Make the project film for the new course brief: executive summary, prior work, methods, evaluation.
What happened / what I found difficult or checked: Prior work had to be checked in the original papers, not remembered. BIRD's abstract gives ChatGPT 40.08%, not the higher GPT-4 figure that circulates. Zhong, Yu and Klein (EMNLP 2020) show in their Figure 1 that checking a query against a single database "might create false positives". That is exactly my question 16 problem, and their fix is to compare against several databases.
What I did next: Put the real terminal output of `run --replies` and `check-wrong` in the film, captured at commit `4a3c927`.
What Claude or another person contributed: Claude looked up the papers, built the film with the Brutalist toolkit and ran its gates. I approved the plan and the narration and signed off after watching it.
What I understand now / still do not understand: The test-suite idea from the 2020 paper could close my blind spot: run the same query on a second copy of the database where Quantity is not always 1. I had not built it.
Evidence, commit, and next step: the film's fact-check table in the course repository. Next: the final project build.

## Dated entry

Date (mark retrospective entries): 2026-12-15
What I tried and expected: Read the final-project requirements and compare them with my repository. I expected to add documentation.
What happened / what I found difficult or checked: Two real problems, not just paperwork. (1) The live mode uses the `anthropic` SDK and an API key, and the README tells the reader to `export ANTHROPIC_API_KEY`. The course now forbids that: model calls must go through `claude -p` with my Northeastern login. (2) The Frictional audit (run on commit `4a3c927`) found no `FRICTIONAL.md`, no `LICENSE`, and no install section in the README.
What I did next: Started the branch `contrib/yuhao-f-validation-harness`. Plan, one commit each: this log and a licence; replace the SDK with `claude -p`; a `RUN_LOG.md` entry and an audit file for every run; close the Quantity blind spot with a perturbed copy of the database; the instructions file and the human card; a privacy and honesty gate; a real run with a break attempt.
What Claude or another person contributed: Claude compared the requirements with the repository and ran the audit. I decided to keep CheckedSQL as the final project rather than switch.
What I understand now / still do not understand: My earlier README told people to export an API key. That is now a rule violation, not just a style choice. I do not yet know whether `claude -p` with tools turned off behaves like the bare API call my replay imitated.
Evidence, commit, and next step: this commit. Next: the `claude -p` backend.

## Dated entry

Date (mark retrospective entries): 2026-12-15
What I tried and expected: Replace the `anthropic` SDK with `claude -p` and try one call with my Northeastern login. I expected it to work, since `claude auth status` says I am logged in on the "Premium Seat - Northeastern University" plan.
What happened / what I found difficult or checked: Every call failed with HTTP 403. The `claude` on my PATH is version 2.1.49 and only said "Failed to authenticate", which pointed at the login. The newer CLI (2.1.345, bundled with the Claude desktop app) gave the real reason: the request was blocked before it reached Anthropic's API because the network it came from is not allowed (an unsupported region, or a VPN, proxy or hosting network). Signing in again would not have helped. I will not route around that.
What I did next: Built the `claude -p` backend anyway and tested it offline with a fake subprocess. A failed call is now its own verdict (MODEL_ERROR), never an empty or wrong answer. If the first call fails, the run stops and marks the rest NOT_RUN, instead of failing 20 times. I also removed the price table and every cost figure: under the Northeastern plan there is no per-call bill, so any dollar figure would have been invented.
What Claude or another person contributed: Claude wrote the backend and its tests, and found the clearer error message by trying the newer CLI binary. I decided not to work around the network block, and to run the live test only from an allowed network.
What I understand now / still do not understand: An old CLI can turn a network problem into a message that looks like a login problem. I still do not know whether the live answers will match the replay's 20/20.
Evidence, commit, and next step: commit `009692d` (backend), `5cba89b` (run log). Next: close the Quantity blind spot.

## Dated entry

Date (mark retrospective entries): 2026-12-15
What I tried and expected: Close the question 16 blind spot with the idea from Zhong, Yu and Klein (2020): judge every query on a second copy of the database (`quantity-varied`) where Quantity is 1, 2 or 3. I expected 8/8 wrong answers caught.
What happened / what I found difficult or checked: My first version only changed Quantity. That would have made `Invoice.Total` disagree with its own invoice lines, so a correct query that computes money from the lines instead of the totals would have been marked wrong: the fix would have created false alarms. So the variant also recomputes each `Invoice.Total` from its lines. To measure both directions, I added 10 more wrong answers (18 in all) and 11 correct queries written differently from the gold ones. Results: on the original data alone, 14/18 wrong answers are caught. Three more Quantity mistakes hide there besides question 16: question 5, which forgets Quantity in a sum; question 7, which ranks countries by count; and question 17, which ranks customers by price without Quantity. With the variant, 16/18 are caught, and 11/11 correct alternatives are still accepted on both databases. Questions 7 and 17 remain blind spots: the wrong ranking happens to pick the same winner (USA; Helena Holý), and changing Quantity does not change that.
What I did next: Locked all of these numbers into tests, including a test that the harness fails on the question 16 bug without the variant and passes with it, and that the variant copy is temporary and read-only.
What Claude or another person contributed: Claude wrote `suite.py`, the new wrong and right answers and the tests, and spotted the Invoice.Total consistency problem before it shipped. I chose to report the two remaining blind spots instead of tuning a variant until the number looked perfect.
What I understand now / still do not understand: A variant only catches the mistakes I thought to vary the data against. A wrong ranking key that happens to pick the same winner needs a different kind of variant, and I have not designed one.
Evidence, commit, and next step: this commit; `python -m checkedsql check-wrong` and `check-right`. Next: the instructions file and the human card.

## Dated entry

Date (mark retrospective entries): 2026-12-15
What I tried and expected: Add a privacy and honesty gate (`doctor`), then try to break my own project on purpose. I expected the break attempts to confirm the safety guards, nothing more.
What happened / what I found difficult or checked: Four real problems. (1) On its first run, the gate failed on my own 2026-11-06 replay file: it recorded cache tokens as 0 instead of "not measured". (2) A copy of the database with "Brazil" renamed "Brasil" passed every check, and the replay still scored 20/20, because the gold answer and the model's answer both quietly became 0. (3) A hand-written "hostile" reply that just copies the gold SQL scores MATCH, and nothing can tell it apart from a correct model answer. 8 of the 20 real replies are also word for word the gold SQL. (4) While recording the evidence, two runs that started in the same second wrote the same file name, and the second silently replaced the first. The SQL-level attacks (DROP, DELETE in a CTE, ATTACH, a comment, a runaway query, load_extension) all failed, as intended.
What I did next: (1) Corrected the old file in place, with a visible `corrections` note, and kept the original in the history. (2) Pinned the database hash and each gold result's fingerprint in `data/MANIFEST.json`. Now check-gold fails and run refuses an unpinned database, unless it is explicitly labelled unverified. (3) Every run now counts replies identical to the gold SQL. I report that number and its limit instead of hiding it. (4) Output files are never overwritten. I noted the two affected RUN_LOG entries instead of editing them, and reran both.
What Claude or another person contributed: Claude wrote the gate, the pinning and the hostile replies, ran the break attempts, and noticed the overwritten file while writing the honest-run report. I decided to keep the copied-gold weakness as a stated limitation, and to show the live call's real failure instead of skipping it.
What I understand now / still do not understand: The clean runs found nothing. Every real problem came from attacking the project or from the gate. A checker can be fooled by its own data, as with Brasil, as easily as by the model. I still cannot prove who wrote a replayed reply.
Evidence, commit, and next step: commits `e76d059`, `e0896b1`, `41ccd13`, `d692d9a`; `reports/HONEST-RUN.md` §5. Next: the live run from an allowed network, then the Frictional audit, the pull request and the video.

## Dated entry

Date (mark retrospective entries): 2026-12-15
What I tried and expected: Run the course's Frictional audit on the branch, with `--run`, so the project is installed and tested in a clean Linux container. I expected it to pass, because the tests pass locally.
What happened / what I found difficult or checked: The static audit went from three next steps (no FRICTIONAL.md, no LICENSE, no install section) to one: the README had install commands but no heading named Install. The container run never started: `docker pull python:3.12-slim` made no progress for over ten minutes. Preparing for it also showed that the slim image has no `git`, so the gate and four tests would have crashed there.
What I did next: Split the README's run section into Install, Test and Usage; the audit now lists no next steps. Made the gate fail closed without git, and skipped only the tests that need a git binary. Stopped the stuck pull. Cloned the repository into an empty folder and followed the README word for word: everything passed.
What Claude or another person contributed: Claude ran the audits, found the missing-git problem by reading the run spec against the slim image, and did the fresh-clone check. I decided a clean-folder check, clearly labelled, was better than claiming a container run that did not happen.
What I understand now / still do not understand: "It works on my machine" hides missing tools, not just missing packages. I have not seen it run on a clean Linux machine. The instructor's `--run` will be the first time.
Evidence, commit, and next step: `reports/frictional-audit/` (audit at `3fe5413`); `frictional-run.json`. Next: push the branch and open the pull request, with Yuhao's approval.
