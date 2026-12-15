"""Command line: python -m checkedsql <command>.

  check-gold              run every gold query on every database, flag errors and tied "top one" answers
  check-wrong             score deliberately wrong answers; any that still match are blind spots
  check-right             score correct queries written differently; any that fail are false alarms
  (checks and runs use the original database plus data/variants.json; --no-variants for the original only)
  run [--limit N]         ask Claude every question through `claude -p` (your Claude login, no API key),
                          write output/runs/run_<time>.json and its report
  run --replies FILE      score replies collected earlier instead of calling a model (offline)
  doctor                  the ethics gate: privacy and honesty checks (run refuses to call the model if it fails)
  labels RUN              write the hand-labelling template for a run's misses
  report RUN              write the run's Markdown report (uses the labels filled in so far)

Every command except labels and report writes an audit file under output/ and appends
an entry to RUN_LOG.md (see runlog.py).
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

from . import doctor, evaluate, gold, labels, manifest, model, replay, report, runlog, sensitivity, suite

def _find_root():
    """The project folder: the source checkout this file is in, or else the current folder
    (after a plain `pip install .` the code lives in site-packages, away from data/)."""
    for candidate in (Path(__file__).resolve().parents[2], Path.cwd()):
        if (candidate / "data" / "questions.json").exists():
            return candidate
    raise SystemExit("checkedsql: run this from the project folder (the one with data/questions.json)")


ROOT = _find_root()
DEFAULT_DB = ROOT / "data" / "Chinook_Sqlite.sqlite"
DEFAULT_QUESTIONS = ROOT / "data" / "questions.json"
DEFAULT_WRONG = ROOT / "data" / "wrong_answers.json"
DEFAULT_RIGHT = ROOT / "data" / "right_answers.json"
DEFAULT_VARIANTS = ROOT / "data" / "variants.json"
DEFAULT_REPLAY = ROOT / "replays" / "claude-code-subagents.json"
DEFAULT_MANIFEST = ROOT / "data" / "MANIFEST.json"
DEFAULT_LOG = ROOT / "RUN_LOG.md"
DEFAULT_OUT = ROOT / "output"


def _questions(path, limit=None, ids=None):
    qs = json.loads(Path(path).read_text(encoding="utf-8"))
    if ids:
        qs = [q for q in qs if q["id"] in ids]
    return qs[:limit] if limit else qs


def _audit(a, name, data, when):
    """Write output/checks/<name>_<time>.json and return its path."""
    path = runlog.new_path(Path(a.out_root) / "checks", f"{name}_{when.strftime('%Y%m%d-%H%M%S')}", ".json")
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=list) + "\n")
    return path


def _variants(a):
    return [] if a.no_variants else suite.load(a.variants)


def _inputs(a, *extra):
    return [a.db, a.questions, *([] if a.no_variants else [a.variants]), *extra]


def _dbs_note(st):
    return f" [databases: {', '.join(d['name'] for d in st.dbs)}]"


def _log(a, name, result, outputs, inputs, when):
    if a.log != "-":
        runlog.append(a.log, ROOT, name, a.argv, result, outputs, inputs, when)


def cmd_check_gold(a):
    when = runlog.stamp()
    qs = _questions(a.questions)
    m = manifest.load(DEFAULT_MANIFEST)
    with suite.Suite(a.db, _variants(a)) as st:
        results = list(gold.check_suite(st, qs))
        note = _dbs_note(st)
        db_ok, db_msg = manifest.db_status(m, a.db)
        drift = manifest.gold_drift(m, st.original, qs)
    errors = ties = 0
    for r in results:
        status = f"ERROR {r['error']}" if r["error"] else f"{len(r['rows'])} row(s): {r['rows'][:5]}"
        print(f"[{r['id']:>2}] {r['db']:<16} {r['question']}\n     -> {status}")
        if r["tie"]:
            ties += 1
            print(f"     !! TIE at first place: {r['tie']} — the gold answer is an arbitrary pick")
        errors += bool(r["error"])
    print(f"\n{'OK  ' if db_ok else 'FAIL'} {db_msg}")
    for d in drift:
        print(f"FAIL [{d['id']:>2}] gold result differs from the hand-checked one (pinned {d['pinned']}, now {d['now']})")
    line = (f"Gold SQL errors: {errors}/{len(results)} · tied top-one answers: {ties} · pinned database: "
            f"{'yes' if db_ok else 'NO'} · gold results changed since the hand check: {len(drift)}" + note)
    print(f"\n{line}. A human still has to read each result and confirm it answers the question.")
    audit = _audit(a, "check-gold", {"errors": errors, "ties": ties, "questions": len(qs), "database_pinned": db_ok,
                                     "database": db_msg, "gold_drift": drift,
                                     "results": [{**r, "rows": (r["rows"] or [])[:20]} for r in results]}, when)
    _log(a, "check-gold", line, [audit], _inputs(a, DEFAULT_MANIFEST), when)
    return 1 if errors or ties or drift or not db_ok else 0


def cmd_check_wrong(a):
    when = runlog.stamp()
    with suite.Suite(a.db, _variants(a)) as st:
        results = list(sensitivity.check(st, _questions(a.questions), sensitivity.load(a.wrong)))
        note = _dbs_note(st)
    for r in results:
        mark = {"original": "caught ", "variant": "caught*"}.get(r["caught_by"], "MISSED ")
        print(f"[{r['id']:>2}] {mark} {r['mistake']}" + ("" if r["caught"] else
              "  <- a wrong answer scores as correct: blind spot in the test data"))
    missed = [r for r in results if not r["caught"]]
    by_variant = sum(r["caught_by"] == "variant" for r in results)
    line = (f"Wrong answers caught: {len(results) - len(missed)}/{len(results)} "
            f"({by_variant} only by a variant) · blind spots: {len(missed)}" + note)
    print(f"\n{line}" + ("\ncaught* = caught only on a variant database, not on the original" if by_variant else ""))
    audit = _audit(a, "check-wrong", {"caught": len(results) - len(missed), "total": len(results),
                                      "missed_ids": [r["id"] for r in missed], "results": results}, when)
    _log(a, "check-wrong", line + (f" (questions {', '.join(str(r['id']) for r in missed)})" if missed else ""),
         [audit], _inputs(a, a.wrong), when)
    return 1 if missed else 0


def cmd_check_right(a):
    when = runlog.stamp()
    with suite.Suite(a.db, _variants(a)) as st:
        results = list(sensitivity.check_right(st, _questions(a.questions), sensitivity.load(a.right)))
        note = _dbs_note(st)
    for r in results:
        print(f"[{r['id']:>2}] {'accepted' if r['accepted'] else 'REJECTED'} {r['why']}"
              + ("" if r["accepted"] else f"  <- a right answer scored wrong: {r['reason']}"))
    bad = [r for r in results if not r["accepted"]]
    line = f"Right answers accepted: {len(results) - len(bad)}/{len(results)} · false alarms: {len(bad)}" + note
    print(f"\n{line}")
    audit = _audit(a, "check-right", {"accepted": len(results) - len(bad), "total": len(results),
                                      "rejected_ids": [r["id"] for r in bad], "results": results}, when)
    _log(a, "check-right", line, [audit], _inputs(a, a.right), when)
    return 1 if bad else 0


def compute_claims():
    """The headline numbers, recomputed from the code and the committed data (for doctor's H3)."""
    qs = _questions(DEFAULT_QUESTIONS)
    out = {}
    with suite.Suite(DEFAULT_DB) as st:
        w = list(sensitivity.check(st, qs, sensitivity.load(DEFAULT_WRONG)))
        out["wrong_original"] = f"{sum(r['caught'] for r in w)}/{len(w)}"
    with suite.Suite(DEFAULT_DB, suite.load(DEFAULT_VARIANTS)) as st:
        g = list(gold.check_suite(st, qs))
        out["gold"] = f"{sum(bool(r['error']) for r in g)} errors, {sum(bool(r['tie']) for r in g)} ties, {len(g)} checks"
        w = list(sensitivity.check(st, qs, sensitivity.load(DEFAULT_WRONG)))
        out["wrong_suite"] = f"{sum(r['caught'] for r in w)}/{len(w)}"
        out["blind_spots"] = ", ".join(str(r["id"]) for r in w if not r["caught"])
        r = list(sensitivity.check_right(st, qs, sensitivity.load(DEFAULT_RIGHT)))
        out["right_suite"] = f"{sum(x['accepted'] for x in r)}/{len(r)}"
    rep = replay.load(DEFAULT_REPLAY)
    with tempfile.TemporaryDirectory() as tmp:
        _, s = evaluate.run(DEFAULT_DB, qs, replay.ReplayBackend(rep["replies"], qs, model=rep["model"]),
                            out_dir=tmp, echo=lambda *_: None, variants=suite.load(DEFAULT_VARIANTS))
    out["replay_suite"] = f"{s['verdicts']['MATCH']}/{s['questions']}"
    out["replay_identical_to_gold"] = f"{s['identical_to_gold']} of the {s['questions']}"
    return out


def _gate(a, quiet=False):
    """Run the ethics gate; print it; return (ok, checks)."""
    checks = doctor.privacy(ROOT) + doctor.honesty(ROOT, compute_claims)
    if not quiet:
        for c in checks:
            print(f"{'PASS' if c['ok'] else 'FAIL'}  {c['check']}  ({c['detail']})")
            for f in c["failures"]:
                print(f"        - {f}")
    return all(c["ok"] for c in checks), checks


def cmd_doctor(a):
    when = runlog.stamp()
    ok, checks = _gate(a)
    failed = [c["check"].split()[0] for c in checks if not c["ok"]]
    line = f"Ethics gate: {'PASS' if ok else 'FAIL'} · {len(checks) - len(failed)}/{len(checks)} checks pass" + (
        f" · failing: {', '.join(failed)}" if failed else "")
    print(f"\n{line}\nA PASS means these specific failures were not found; a person still signs reports/ATTESTATION.md.")
    audit = _audit(a, "doctor", {"ok": ok, "checks": checks}, when)
    _log(a, "doctor", line, [audit], [], when)
    return 0 if ok else 1


def cmd_run(a):
    if not a.replies:
        ok, checks = _gate(a, quiet=True)
        if not ok:
            failed = ", ".join(c["check"] for c in checks if not c["ok"])
            print(f"REFUSED: the ethics gate fails ({failed}). Run `python -m checkedsql doctor`, fix it, then run again.")
            return 3
    db_ok, db_msg = manifest.db_status(manifest.load(DEFAULT_MANIFEST), a.db)
    if not db_ok and not a.unverified_db:
        print(f"REFUSED: {db_msg}. The gold answers were not checked on it. "
              "Use the pinned file, or add --unverified-db to run anyway (the run is then labelled unverified).")
        return 3
    qs = _questions(a.questions, a.limit, a.ids)
    out_dir = Path(a.out_root) / "runs"
    inputs = _inputs(a)
    if a.replies:
        r = replay.load(a.replies)
        source = {"kind": "replay", "file": Path(a.replies).name, "how": r["how"], "database_pinned": db_ok}
        path, s = evaluate.run(a.db, qs, replay.ReplayBackend(r["replies"], qs, model=r["model"]),
                               out_dir=out_dir, source=source, variants=_variants(a))
        inputs.append(a.replies)
        line = f"{s['verdicts']['MATCH']}/{s['questions']} matched (replay of `{source['file']}`: no tokens measured)"
    else:
        backend = model.ClaudeCLI(model=a.model, effort=a.effort, binary=a.claude)
        source = {"kind": "claude-cli", "cli_version": backend.version(), "database_pinned": db_ok,
                  "argv": model.command("<system prompt>", a.model, a.effort, a.claude)}
        path, s = evaluate.run(a.db, qs, backend, out_dir=out_dir, source=source, effort=a.effort,
                               variants=_variants(a))
        line = (f"{s['verdicts']['MATCH']}/{s['questions']} matched · no reply {s['verdicts']['MODEL_ERROR']} · "
                f"not run {s['verdicts']['NOT_RUN']} · served by another model {s['fallbacks']} · "
                f"tokens in {s['tokens']['input_tokens']} out {s['tokens']['output_tokens']} (as reported by the CLI)"
                f" · claude -p, model `{a.model}`, CLI `{source['cli_version']}`")
    if not db_ok:
        line = f"UNVERIFIED DATABASE ({db_msg}) · " + line
    md = path.with_suffix(".md")
    md.write_text(report.build(path))
    print(f"\n{line}\nSaved {path}\nSaved {md}\nNext: python -m checkedsql labels {path}")
    _log(a, "run", line + (f" · STOPPED: {s['stopped']}" if s["stopped"] else ""), [path, md], inputs,
         runlog.stamp())
    return 2 if s["stopped"] else 0


def cmd_labels(a):
    path, made = labels.write_template(a.run)
    print(("Wrote " if made else "Already exists (not overwritten): ") + str(path))
    print("Fill in category, note and labelled_by for every entry; categories are listed at the top of the file.")
    return 0


def cmd_report(a):
    text = report.build(a.run)
    out = Path(a.run).with_suffix(".md")
    out.write_text(text)
    print(text)
    print(f"Saved {out}")
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    p = argparse.ArgumentParser(prog="checkedsql", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--db", default=str(DEFAULT_DB))
    p.add_argument("--questions", default=str(DEFAULT_QUESTIONS))
    p.add_argument("--log", default=str(DEFAULT_LOG), help="run log to append to ('-' for none)")
    p.add_argument("--out-root", default=str(DEFAULT_OUT), help="where audit files go (default output/)")
    p.add_argument("--variants", default=str(DEFAULT_VARIANTS), help="variant databases (see suite.py)")
    p.add_argument("--no-variants", action="store_true", help="judge on the original database only")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check-gold").set_defaults(fn=cmd_check_gold)
    w = sub.add_parser("check-wrong")
    w.add_argument("--wrong", default=str(DEFAULT_WRONG))
    w.set_defaults(fn=cmd_check_wrong)
    rt = sub.add_parser("check-right")
    rt.add_argument("--right", default=str(DEFAULT_RIGHT))
    rt.set_defaults(fn=cmd_check_right)
    sub.add_parser("doctor").set_defaults(fn=cmd_doctor)
    r = sub.add_parser("run")
    r.add_argument("--limit", type=int)
    r.add_argument("--ids", type=int, nargs="+", help="only these question ids")
    r.add_argument("--model", default=model.DEFAULT_MODEL)
    r.add_argument("--effort", default=model.DEFAULT_EFFORT, choices=model.EFFORTS)
    r.add_argument("--claude", default="claude", help="path to the Claude Code CLI (default: claude on PATH)")
    r.add_argument("--replies", help="replies file to score offline instead of calling a model")
    r.add_argument("--unverified-db", action="store_true",
                   help="allow a database that is not the pinned file (the run is labelled unverified)")
    r.set_defaults(fn=cmd_run)
    for name, fn in (("labels", cmd_labels), ("report", cmd_report)):
        s = sub.add_parser(name)
        s.add_argument("run", help="path to output/runs/run_<time>.json")
        s.set_defaults(fn=fn)
    a = p.parse_args(argv)
    a.argv = argv
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
