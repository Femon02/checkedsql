"""Offline tests: no API key, no login, no network. The model is a fake that returns fixed replies."""
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

from checkedsql import compare, contract, db, evaluate, gold, labels, model, report, sensitivity, suite

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "Chinook_Sqlite.sqlite"
QUESTIONS = json.loads((ROOT / "data" / "questions.json").read_text())
VARIANTS = suite.load(ROOT / "data" / "variants.json")
WRONG = sensitivity.load(ROOT / "data" / "wrong_answers.json")
RIGHT = sensitivity.load(ROOT / "data" / "right_answers.json")


@pytest.fixture
def conn():
    return db.connect(DB)


# --- the database guard -------------------------------------------------------------

@pytest.mark.parametrize("sql", [
    "DELETE FROM Artist",
    "UPDATE Artist SET Name = 'x'",
    "INSERT INTO Artist (Name) VALUES ('x')",
    "DROP TABLE Artist",
    "CREATE TABLE t (x)",
    "ATTACH DATABASE ':memory:' AS other",
    "PRAGMA writable_schema = 1",
])
def test_writes_are_refused(conn, sql):
    rows, err = db.run(conn, sql)
    assert rows is None and err
    assert db.run(conn, "SELECT COUNT(*) FROM Artist")[0] == [(275,)]


def test_two_statements_are_refused(conn):
    rows, err = db.run(conn, "SELECT 1; SELECT 2")
    assert rows is None and "one statement" in err


def test_runaway_query_is_stopped(conn, monkeypatch):
    monkeypatch.setattr(db, "TIME_LIMIT_S", 0.2)
    rows, err = db.run(conn, "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) SELECT COUNT(*) FROM n")
    assert rows is None and "interrupted" in err


# --- the contract ---------------------------------------------------------------------

def test_clean_select_keeps_contract():
    assert contract.check("SELECT COUNT(*) FROM Artist;") == ("SELECT", "SELECT COUNT(*) FROM Artist", [])


def test_refusal_keeps_contract():
    assert contract.check("CANNOT_ANSWER")[0] == "REFUSAL"


@pytest.mark.parametrize("reply, problem", [
    ("```sql\nSELECT 1\n```", "code fence"),
    ("Here is the query: SELECT 1", "text before the SQL"),
    ("SELECT 1; SELECT 2", "more than one statement"),
    ("SELECT 1 -- count", "SQL comment"),
    ("I can't answer that.", "no SELECT statement"),
])
def test_violations_are_named(reply, problem):
    kind, _, problems = contract.check(reply)
    assert kind == "VIOLATION" and problem in problems


def test_violation_still_yields_sql_to_score():
    kind, sql, _ = contract.check("```sql\nSELECT COUNT(*) FROM Artist\n```")
    assert kind == "VIOLATION" and sql == "SELECT COUNT(*) FROM Artist"


# --- the comparator -------------------------------------------------------------------

def test_compare_ignores_row_order_and_rounds_floats():
    assert compare.compare([("b", 2.004), ("a", 1)], [("a", 1), ("b", 2.0)])[0]


def test_compare_reports_extra_column():
    ok, reason = compare.compare([("Helena", "Holý", 49.62)], [("Helena", "Holý")])
    assert not ok and "column count" in reason


# --- the checker checks itself --------------------------------------------------------

def test_every_gold_query_runs(conn):
    results = list(gold.check(conn, QUESTIONS))
    assert len(results) == 20 and not [r for r in results if r["error"]]


def test_gold_queries_run_without_ties_on_every_variant():
    with suite.Suite(DB, VARIANTS) as st:
        results = list(gold.check_suite(st, QUESTIONS))
    assert len(results) == 40 and not [r for r in results if r["error"] or r["tie"]]


def test_tie_detector_finds_the_busiest_year_tie(conn):
    """The arbitrary gold answer found by hand on 2026-10-21: 2009-2012 all have 83 invoices."""
    busiest = "SELECT strftime('%Y', InvoiceDate) FROM Invoice GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT 1;"
    tie = gold.tie_at_top(conn, busiest)
    assert tie and tie[0][-1] == tie[1][-1] == 83


def test_no_tie_in_current_top_one_questions(conn):
    assert [r["id"] for r in gold.check(conn, QUESTIONS) if r["tie"]] == []


# --- the whole loop, with a fake model ------------------------------------------------

class FakeBackend:
    """Stands in for model.ClaudeCLI: replies[question] -> text."""

    kind = "fake"

    def __init__(self, replies, stop_reason="end_turn", error=None, model="claude-opus-5-5"):
        self.replies, self.stop_reason, self.error, self.model, self.calls = replies, stop_reason, error, model, []

    def ask(self, system, question):
        self.calls.append((system, question))
        if self.error:
            return model.Reply(None, None, self.model, None, False, None, {}, self.error)
        usage = {"input_tokens": 100, "output_tokens": 20, "cache_read_input_tokens": 0,
                 "cache_creation_input_tokens": 0}
        return model.Reply(self.replies.get(question, "CANNOT_ANSWER"), self.stop_reason, self.model,
                           self.model, False, "session-1", usage)


def _q(i):
    return next(q for q in QUESTIONS if q["id"] == i)


def test_run_end_to_end(tmp_path):
    qs = [_q(1), _q(4), _q(17), _q(3)]
    backend = FakeBackend({
        _q(1)["question"]: "SELECT COUNT(*) FROM Artist",                                  # MATCH
        _q(4)["question"]: "SELECT COUNT(*) FROM Customer WHERE Country = 'Brasil'",       # WRONG_RESULT
        _q(17)["question"]: "```sql\n" + _q(17)["gold_sql"] + "\n```",                     # CONTRACT_VIOLATION, would MATCH
        _q(3)["question"]: "SELECT Title FROM Albums",                                     # SQL_ERROR
    })
    path, s = evaluate.run(DB, qs, backend, out_dir=tmp_path, echo=lambda *_: None)
    rows = {r["id"]: r for r in json.loads(path.read_text())["results"]}
    assert rows[1]["verdict"] == "MATCH"
    assert rows[4]["verdict"] == "WRONG_RESULT"
    assert rows[17]["verdict"] == "CONTRACT_VIOLATION" and rows[17]["would_be"] == "MATCH"
    assert rows[3]["verdict"] == "SQL_ERROR"
    assert s["verdicts"]["MATCH"] == 1 and s["tokens"]["input_tokens"] == 400
    assert "cost_usd" not in s   # nothing is billed per call under the Northeastern plan; no cost is invented
    system, question = backend.calls[0]
    assert "CANNOT_ANSWER" in system and "CREATE TABLE" in system and question == _q(1)["question"]


def test_api_refusal_is_its_own_verdict(tmp_path):
    path, s = evaluate.run(DB, [_q(1)], FakeBackend({}, stop_reason="refusal"), out_dir=tmp_path, echo=lambda *_: None)
    assert s["verdicts"]["MODEL_REFUSAL"] == 1


def test_failed_first_call_stops_the_run_and_is_never_scored_as_an_answer(tmp_path):
    """EMPTY vs ERROR: a blocked network is MODEL_ERROR, the rest NOT_RUN; nothing counts as a wrong answer."""
    backend = FakeBackend({}, error="API Error: 403 network not allowed")
    path, s = evaluate.run(DB, [_q(1), _q(2), _q(3)], backend, out_dir=tmp_path, echo=lambda *_: None)
    assert s["verdicts"]["MODEL_ERROR"] == 1 and s["verdicts"]["NOT_RUN"] == 2
    assert s["verdicts"]["WRONG_RESULT"] == 0 and len(backend.calls) == 1 and "403" in s["stopped"]
    text = report.build(path)
    assert "Run stopped early" in text and "Model errors:** 0" in text


def test_labels_template_never_overwrites_and_report_counts_checker_mistakes(tmp_path):
    backend = FakeBackend({_q(1)["question"]: "SELECT 1", _q(4)["question"]: "SELECT 2"})
    path, _ = evaluate.run(DB, [_q(1), _q(4)], backend, out_dir=tmp_path, echo=lambda *_: None)
    lp, made = labels.write_template(path)
    assert made and not labels.write_template(path)[1]
    data = json.loads(lp.read_text())
    data["labels"][0].update(category="checker-mistake", note="test", labelled_by="test")
    lp.write_text(json.dumps(data))
    text = report.build(path)
    assert "checker mistake" in text and "not labelled yet" in text


# --- the claude -p backend, with a fake subprocess ------------------------------------

class FakeRunner:
    def __init__(self, stdout, returncode=0, exc=None):
        self.stdout, self.returncode, self.exc, self.calls = stdout, returncode, exc, []

    def __call__(self, argv, **kw):
        self.calls.append((argv, kw))
        if self.exc:
            raise self.exc
        return SimpleNamespace(returncode=self.returncode, stdout=self.stdout, stderr="")


CLI_OK = json.dumps({"type": "result", "is_error": False, "result": "SELECT COUNT(*) FROM Artist",
                     "stop_reason": "end_turn", "session_id": "s-1",
                     "usage": {"input_tokens": 900, "output_tokens": 12, "cache_read_input_tokens": 0,
                               "cache_creation_input_tokens": 0},
                     "modelUsage": {"claude-opus-5-5": {}}})


def test_cli_call_is_isolated_and_never_passes_an_api_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "dummy-value")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "test-token")
    runner = FakeRunner(CLI_OK)
    reply = model.ClaudeCLI(runner=runner).ask("SYSTEM", "How many artists are there?")
    argv, kw = runner.calls[0]
    assert argv[:2] == ["claude", "-p"] and argv[argv.index("--tools") + 1] == ""
    assert "--strict-mcp-config" in argv and "--no-session-persistence" in argv
    assert argv[argv.index("--system-prompt") + 1] == "SYSTEM" and argv[argv.index("--model") + 1] == "claude-opus-5-5"
    assert "How many artists" not in " ".join(argv) and kw["input"] == "How many artists are there?"
    assert "ANTHROPIC_API_KEY" not in kw["env"] and "ANTHROPIC_AUTH_TOKEN" not in kw["env"]
    assert Path(kw["cwd"]).resolve() != ROOT.resolve() and not Path(kw["cwd"]).exists()   # empty temp dir, removed
    assert reply.text == "SELECT COUNT(*) FROM Artist" and reply.served_by == "claude-opus-5-5"
    assert not reply.fell_back and reply.usage["input_tokens"] == 900 and reply.error is None


@pytest.mark.parametrize("runner, needle", [
    (FakeRunner(json.dumps({"is_error": True, "result": "API Error: 403 network not allowed"}), returncode=1), "403"),
    (FakeRunner("not json at all", returncode=1), "not JSON"),
    (FakeRunner("", exc=FileNotFoundError()), "not found"),
    (FakeRunner("", exc=subprocess.TimeoutExpired("claude", 1)), "no reply within"),
])
def test_cli_failures_are_errors_not_empty_answers(runner, needle):
    reply = model.ClaudeCLI(runner=runner).ask("S", "Q")
    assert reply.text is None and needle in reply.error


def test_cli_reports_a_different_serving_model():
    out = json.loads(CLI_OK)
    out["modelUsage"] = {"claude-opus-5-5": {}, "claude-sonnet-5-5": {}}
    reply = model.parse(0, json.dumps(out), "", "claude-opus-5-5")
    assert reply.fell_back and "claude-sonnet-5-5" in reply.served_by


def test_source_code_never_reads_an_api_key():
    """The course rule: no code may read ANTHROPIC_API_KEY. The only mention allowed is the list
    of variables model.py removes from the child's environment."""
    from checkedsql import doctor
    assert doctor.key_readers(ROOT) == []
    assert "anthropic" not in (ROOT / "requirements.txt").read_text()
    assert "dependencies = []" in (ROOT / "pyproject.toml").read_text()


# --- replay mode (no model call) ------------------------------------------------------

def test_replay_scores_offline_and_never_claims_tokens(tmp_path):
    from checkedsql import replay
    qs = [_q(1), _q(4)]
    backend = replay.ReplayBackend({"1": "SELECT COUNT(*) FROM Artist", "4": "```sql\nSELECT 1\n```"}, qs,
                                   model="claude-opus-5-5")
    src = {"kind": "replay", "file": "r.json", "how": "test"}
    path, s = evaluate.run(DB, qs, backend, out_dir=tmp_path, echo=lambda *_: None, source=src)
    assert s["verdicts"]["MATCH"] == 1 and s["verdicts"]["CONTRACT_VIOLATION"] == 1
    assert s["tokens"]["input_tokens"] is None
    text = report.build(path)
    assert "Replay, not a live model run" in text and "Tokens" not in text


def test_replay_refuses_a_file_with_missing_replies():
    from checkedsql import replay
    with pytest.raises(ValueError, match="no reply for question"):
        replay.ReplayBackend({"1": "SELECT 1"}, [_q(1), _q(2)])


# --- does the checker catch wrong answers, and accept right ones? --------------------

def _missed(variants):
    with suite.Suite(DB, variants) as st:
        return sorted(r["id"] for r in sensitivity.check(st, QUESTIONS, WRONG) if not r["caught"])


def test_original_data_alone_misses_four_wrong_answers(conn):
    """Found 2026-11-06 (question 16) and 2026-12-15 (5, 7, 17): on the published data alone these
    wrong answers score as correct. 16 and 5 because every InvoiceLine.Quantity is 1."""
    assert _missed([]) == [5, 7, 16, 17]
    assert db.run(conn, "SELECT DISTINCT Quantity FROM InvoiceLine")[0] == [(1,)]


def test_quantity_variant_closes_the_quantity_blind_spot_but_not_the_ranking_ones():
    """The variant catches 5 and 16. Questions 7 and 17 remain: a wrong ranking key (count instead of
    money; price without quantity) happens to pick the same winner. Fails if that changes."""
    assert _missed(VARIANTS) == [7, 17]


def test_harness_fails_on_the_target_bug_and_passes_when_fixed():
    """Question 16's wrong answer: MATCH without the variant (the bug hides), WRONG_RESULT with it."""
    wrong16 = next(w for w in WRONG if w["id"] == 16)["sql"]
    with suite.Suite(DB) as st:
        assert st.judge(wrong16, _q(16)["gold_sql"])[0] == "MATCH"
    with suite.Suite(DB, VARIANTS) as st:
        verdict, detail, _ = st.judge(wrong16, _q(16)["gold_sql"])
        assert verdict == "WRONG_RESULT" and "original data only" in detail
        assert st.judge(_q(16)["gold_sql"], _q(16)["gold_sql"])[0] == "MATCH"


@pytest.mark.parametrize("variants", [[], VARIANTS], ids=["original", "with-variants"])
def test_every_right_alternative_is_accepted(variants):
    """No false alarms: correct queries written differently from the gold one still MATCH,
    on the original and on the variant (it recomputes Invoice.Total, so the data stays consistent)."""
    with suite.Suite(DB, variants) as st:
        rejected = [(r["id"], r["reason"]) for r in sensitivity.check_right(st, QUESTIONS, RIGHT) if not r["accepted"]]
    assert rejected == [] and len(RIGHT) == 11


def test_variant_databases_are_temporary_and_read_only():
    with suite.Suite(DB, VARIANTS) as st:
        conn = st.dbs[1]["conn"]
        assert db.run(conn, "SELECT COUNT(DISTINCT Quantity) FROM InvoiceLine")[0] == [(3,)]
        assert db.run(conn, "DELETE FROM InvoiceLine")[1]
    assert db.run(db.connect(DB), "SELECT DISTINCT Quantity FROM InvoiceLine")[0] == [(1,)]


# --- every run leaves an audit file and a RUN_LOG.md entry -----------------------------

def test_every_command_appends_a_run_log_entry_and_writes_an_audit(tmp_path):
    from checkedsql import cli
    log, out = tmp_path / "RUN_LOG.md", tmp_path / "output"
    common = ["--log", str(log), "--out-root", str(out)]
    assert cli.main(common + ["check-gold"]) == 0
    assert cli.main(common + ["check-wrong"]) == 1        # two known blind spots remain
    assert cli.main(common + ["check-right"]) == 0
    assert cli.main(common + ["run", "--replies", str(ROOT / "replays" / "claude-code-subagents.json")]) == 0
    text = log.read_text()
    assert text.startswith("# Run log") and text.count("\n## ") == 4
    assert "· check-gold" in text and "· check-wrong" in text and "· run" in text
    assert "- Commit: " in text and "sha256" in text and "Gold SQL errors: 0/40" in text
    assert len(list((out / "checks").glob("*.json"))) == 3
    assert len(list((out / "runs").glob("run_*.json"))) == 1 and len(list((out / "runs").glob("run_*.md"))) == 1


# --- the ethics gate --------------------------------------------------------------------

def _git_repo(path):
    run = lambda *a: subprocess.run(["git", *a], cwd=path, check=True, capture_output=True)
    run("init", "-q")
    run("config", "user.email", "test@localhost")
    run("config", "user.name", "test")
    return run


needs_git = pytest.mark.skipif(__import__("shutil").which("git") is None, reason="git is not installed")


@needs_git
def test_privacy_gate_catches_a_planted_key_in_files_and_in_history(tmp_path):
    from checkedsql import doctor
    run = _git_repo(tmp_path)
    (tmp_path / "src").mkdir()
    fake = "sk-ant-" + "x" * 30                      # built at runtime so this test file holds no key-shaped string
    (tmp_path / "notes.txt").write_text(f"key {fake}\n")
    checks = {c["check"][:2]: c for c in doctor.privacy(tmp_path)}
    assert not checks["P1"]["ok"] and "notes.txt:1" in checks["P1"]["failures"][0]
    run("add", "notes.txt")
    run("commit", "-qm", "oops")
    (tmp_path / "notes.txt").write_text("removed\n")
    run("commit", "-qam", "remove it")
    checks = {c["check"][:2]: c for c in doctor.privacy(tmp_path)}
    assert checks["P1"]["ok"] and not checks["P2"]["ok"]   # deleting the file does not clean the history


@needs_git
def test_privacy_gate_catches_a_tracked_env_file_and_an_email(tmp_path):
    from checkedsql import doctor
    run = _git_repo(tmp_path)
    (tmp_path / "src").mkdir()
    (tmp_path / ".env").write_text("X=1\n")
    (tmp_path / "people.md").write_text("write to someone" + "@" + "example.com\n")
    run("add", "-f", ".env", "people.md")
    checks = {c["check"][:2]: c for c in doctor.privacy(tmp_path)}
    assert not checks["P3"]["ok"] and not checks["P4"]["ok"]


def test_privacy_gate_without_git_fails_closed_and_still_checks_the_code(tmp_path):
    from checkedsql import doctor
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "x.py").write_text("import os\nkey = os.get" + "env('X')\n")
    checks = doctor.privacy(tmp_path)
    assert not checks[0]["ok"] and "blocked" in checks[0]["check"]
    assert not checks[1]["ok"] and checks[1]["failures"] == ["src/x.py:2"]


def test_honesty_gate_catches_claim_drift_and_a_replay_with_invented_tokens(tmp_path):
    from checkedsql import doctor
    (tmp_path / "docs").mkdir()
    (tmp_path / "output" / "runs").mkdir(parents=True)
    (tmp_path / "README.md").write_text("We catch 16/18 wrong answers.\n")
    (tmp_path / "docs" / "CLAIMS.json").write_text(json.dumps(
        [{"id": "wrong_suite", "value": "16/18", "text": "16/18 wrong answers", "appears_in": ["README.md"]}]))
    (tmp_path / "output" / "runs" / "run_x.json").write_text(json.dumps({"summary": {
        "run_at": "2026-12-01", "source": {"kind": "replay"}, "tokens": {"input_tokens": 0}}}))
    checks = {c["check"][:2]: c for c in doctor.honesty(tmp_path, lambda: {"wrong_suite": "15/18"})}
    assert not checks["H2"]["ok"] and "replay records token counts" in checks["H2"]["failures"][0]
    assert not checks["H3"]["ok"] and "recomputed '15/18'" in checks["H3"]["failures"][0]
    assert not checks["H5"]["ok"]                        # no RUN_LOG.md entry for the run


def test_run_is_refused_when_the_gate_fails(monkeypatch, tmp_path, capsys):
    from checkedsql import cli
    monkeypatch.setattr(cli, "_gate", lambda a, quiet=False: (False, [{"check": "P1 test", "ok": False}]))
    monkeypatch.setattr(cli.model, "ClaudeCLI", lambda **kw: pytest.fail("the model must not be called"))
    assert cli.main(["--log", str(tmp_path / "L.md"), "--out-root", str(tmp_path), "run", "--limit", "1"]) == 3
    assert "REFUSED" in capsys.readouterr().out and not (tmp_path / "L.md").exists()


# --- break attempt 2026-12-15: a different database file must not pass silently ---------

def _tampered(tmp_path):
    import shutil, sqlite3
    path = tmp_path / "tampered.sqlite"
    shutil.copyfile(DB, path)
    c = sqlite3.connect(path)
    c.execute("UPDATE Customer SET Country = 'Brasil' WHERE Country = 'Brazil'")
    c.commit()
    c.close()
    return path


def test_tampered_database_fails_check_gold_and_is_refused_by_run(tmp_path, capsys):
    from checkedsql import cli
    bad = _tampered(tmp_path)
    common = ["--log", "-", "--out-root", str(tmp_path), "--db", str(bad)]
    assert cli.main(common + ["check-gold"]) == 1
    out = capsys.readouterr().out
    assert "not the file the gold answers were checked on" in out and "[ 4] gold result differs" in out
    replies = str(ROOT / "replays" / "claude-code-subagents.json")
    assert cli.main(common + ["run", "--replies", replies]) == 3
    assert cli.main(common + ["run", "--replies", replies, "--unverified-db"]) == 0
    md = next((tmp_path / "runs").glob("*.md")).read_text()
    assert "UNVERIFIED DATABASE" in md


def test_pinned_database_and_gold_fingerprints_hold():
    from checkedsql import manifest
    m = manifest.load(ROOT / "data" / "MANIFEST.json")
    assert manifest.db_status(m, DB)[0]
    assert manifest.gold_drift(m, db.connect(DB), QUESTIONS) == []


def test_two_runs_in_the_same_second_never_overwrite_each_other(tmp_path):
    """Found 2026-12-15: the subagent replay and the hostile-replies run started in the same second,
    and the second run file replaced the first."""
    backend = FakeBackend({_q(1)["question"]: "SELECT COUNT(*) FROM Artist"})
    paths = {evaluate.run(DB, [_q(1)], backend, out_dir=tmp_path, echo=lambda *_: None)[0] for _ in range(3)}
    assert len(paths) == 3 and len(list(tmp_path.glob("run_*.json"))) == 3
