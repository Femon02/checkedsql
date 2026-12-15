"""Does the checker catch a wrong answer, and does it accept a right one?

check(): every entry in data/wrong_answers.json is a plausible mistake, written on purpose (by Claude; see SOURCES.md).
A wrong answer that still MATCHES is a blind spot: the test data cannot tell that mistake
from the right answer, so a model making it would be scored correct.

check_right(): every entry in data/right_answers.json is a correct query written
differently from the gold one. One that does NOT match is a false alarm: the checker
would mark a right answer wrong (a comparator problem, or a variant that changed what
the question means).

Both are judged on the original database and on every variant (suite.py), and record
which database decided the result.
"""
import json
from pathlib import Path


def check(suite, questions, wrong_answers):
    gold = {q["id"]: q["gold_sql"] for q in questions}
    for w in wrong_answers:
        verdict, detail, _ = suite.judge(w["sql"], gold[w["id"]])
        caught = verdict != "MATCH"
        by = None
        if caught:
            by = "variant" if detail and detail.startswith(("matches the original data only", "on ")) else "original"
        yield {**w, "caught": caught, "caught_by": by, "verdict": verdict, "reason": detail}


def check_right(suite, questions, right_answers):
    gold = {q["id"]: q["gold_sql"] for q in questions}
    for r in right_answers:
        verdict, detail, _ = suite.judge(r["sql"], gold[r["id"]])
        yield {**r, "accepted": verdict == "MATCH", "verdict": verdict, "reason": detail}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
