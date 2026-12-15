"""Run the test set through the model and give every question a verdict.

Verdicts:
  MATCH               contract kept, SQL ran, result equals the gold result on the original
                      database and on every variant (see suite.py)
  WRONG_RESULT        contract kept, SQL ran, result differs from gold on at least one database
  SQL_ERROR           contract kept, SQL failed (bad column, blocked write, timeout, ...)
  REFUSED             the model replied CANNOT_ANSWER
  CONTRACT_VIOLATION  the reply broke the contract (fences, prose, two statements, ...);
                      the SQL inside is still run and its would-be verdict recorded
  MODEL_REFUSAL       the model declined the request (stop reason "refusal")
  MODEL_ERROR         no reply came back (login, network, timeout, unreadable CLI output).
                      An error, never scored as a wrong answer or an empty one
  NOT_RUN             the run stopped before this question (see the summary's "stopped")
  GOLD_ERROR          the gold query itself failed: a checker bug, not a model error
Every non-MATCH row then gets a failure category by hand (see labels.py).
"""
import datetime
import json
from pathlib import Path

from . import contract, db, suite as suite_mod

VERDICTS = ("MATCH", "WRONG_RESULT", "SQL_ERROR", "REFUSED", "CONTRACT_VIOLATION",
            "MODEL_REFUSAL", "MODEL_ERROR", "NOT_RUN", "GOLD_ERROR")
TOKEN_KEYS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def _row(q):
    return {"id": q["id"], "tag": q["tag"], "question": q["question"], "gold_sql": q["gold_sql"],
            "reply": None, "stop_reason": None, "served_by": None, "fell_back": False,
            "request_id": None, "usage": dict.fromkeys(TOKEN_KEYS), "model_sql": None,
            "contract_problems": [], "verdict": None, "detail": None, "would_be": None,
            "pred_rows_sample": None}


def evaluate_one(suite, backend, system, q):
    row = _row(q)
    _, gold_err = db.run(suite.original, q["gold_sql"])
    if gold_err:
        row.update(verdict="GOLD_ERROR", detail=gold_err)
        return row
    reply = backend.ask(system, q["question"])
    row.update(reply=reply.text, stop_reason=reply.stop_reason, served_by=reply.served_by,
               fell_back=reply.fell_back, request_id=reply.request_id,
               usage={k: reply.usage.get(k) for k in TOKEN_KEYS})
    if reply.error:
        row.update(verdict="MODEL_ERROR", detail=reply.error)
        return row
    if reply.stop_reason == "refusal":
        row.update(verdict="MODEL_REFUSAL", detail="the model declined the request")
        return row

    kind, sql, problems = contract.check(reply.text)
    row.update(model_sql=sql, contract_problems=problems, identical_to_gold=_same_text(sql, q["gold_sql"]))
    if kind == "REFUSAL":
        row.update(verdict="REFUSED")
    elif kind == "SELECT":
        verdict, detail, rows = suite.judge(sql, q["gold_sql"])
        row.update(verdict=verdict, detail=detail, pred_rows_sample=_sample(rows))
    else:
        row.update(verdict="CONTRACT_VIOLATION", detail="; ".join(problems))
        if sql:
            would_be, _, rows = suite.judge(sql, q["gold_sql"])
            row.update(would_be=would_be, pred_rows_sample=_sample(rows))
    return row


def _same_text(a, b):
    """Same SQL text after whitespace, case and a trailing semicolon: a copy of the gold answer?"""
    norm = lambda t: " ".join((t or "").replace(";", " ").split()).lower()
    return bool(a) and norm(a) == norm(b)


def _sample(rows, n=5):
    return None if rows is None else [list(r) for r in rows[:n]]


def _total(values):
    """Sum, or None when any value is unknown (a replay has no token counts)."""
    values = list(values)
    return None if any(v is None for v in values) else sum(values)


def run(db_path, questions, backend, out_dir="output/runs", echo=print, source=None, effort=None, variants=()):
    """backend: model.ClaudeCLI or replay.ReplayBackend (anything with .ask(system, question) -> Reply).

    Stop condition: if the very first model call fails (no login, blocked network, CLI
    missing), the run stops there and the remaining questions are recorded as NOT_RUN,
    instead of failing the same way 20 times.
    """
    with suite_mod.Suite(db_path, variants) as suite:
        return _run(suite, db_path, questions, backend, out_dir, echo, source, effort)


def _run(suite, db_path, questions, backend, out_dir, echo, source, effort):
    system = contract.system_prompt(db.schema(suite.original))
    started = datetime.datetime.now().astimezone()
    rows, stopped = [], None
    for q in questions:
        if stopped:
            r = _row(q)
            r.update(verdict="NOT_RUN", detail=stopped)
        else:
            r = evaluate_one(suite, backend, system, q)
            if r["verdict"] == "MODEL_ERROR" and not any(x["reply"] is not None for x in rows):
                stopped = f"stopped after question {q['id']}: the first model call failed ({r['detail']})"
        rows.append(r)
        flag = " (served by: %s)" % r["served_by"] if r["fell_back"] else ""
        echo(f"[{q['id']:>2}] {r['verdict']:<18} {q['question']}{flag}")
    if stopped:
        echo(f"\nSTOPPED: {stopped}")

    summary = {
        "run_at": started.isoformat(timespec="seconds"),
        "source": source or {"kind": getattr(backend, "kind", "unknown")},
        "model": backend.model, "effort": effort, "db": Path(db_path).name,
        "questions": len(rows),
        "suite": suite.describe(),
        "stopped": stopped,
        "verdicts": {v: sum(r["verdict"] == v for r in rows) for v in VERDICTS},
        "fallbacks": sum(r["fell_back"] for r in rows),
        "identical_to_gold": sum(bool(r.get("identical_to_gold")) for r in rows),
        "tokens": {k: _total(r["usage"].get(k) for r in rows if r["verdict"] != "NOT_RUN") for k in TOKEN_KEYS},
        "system_prompt": system,
    }
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"run_{started.strftime('%Y%m%d-%H%M%S')}.json"
    path.write_text(json.dumps({"summary": summary, "results": rows}, indent=2, ensure_ascii=False) + "\n")
    return path, summary
