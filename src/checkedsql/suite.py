"""Judge a query on more than one database (after Zhong, Yu and Klein, EMNLP 2020).

A query that returns the gold rows on the published Chinook data may be right only by
accident of that data. Question 16 is the case found on 2026-11-06: every
InvoiceLine.Quantity is 1, so a query that forgets to multiply by Quantity returns the
same numbers as the right one. The 2020 test-suite paper's fix is to compare on several
databases; this module does the smallest version of that.

Each variant in data/variants.json is a copy of the database with declared changes and a
written reason. A candidate counts as MATCH only if it returns the gold query's rows on
the original AND on every variant. The gold query is re-run on each variant: the gold
answers are hand-checked on the original only, so a variant must not change what the
question means (see `why` in variants.json, and check-gold, which runs on every variant).

What a variant cannot do: it only catches the mistakes someone thought to vary the data
against. A wrong query that agrees with the gold one on every variant is still scored MATCH.
"""
import json
import shutil
import sqlite3
import tempfile
from pathlib import Path

from . import compare, db, runlog


def load(path):
    variants = json.loads(Path(path).read_text(encoding="utf-8"))
    for v in variants:
        for key in ("name", "why", "sql"):
            if key not in v:
                raise ValueError(f"{path}: variant without {key!r}")
    return variants


class Suite:
    """The original database plus its variants, each open read-only. Use as a context manager."""

    def __init__(self, db_path, variants=()):
        self.db_path, self.variants = Path(db_path), list(variants)
        self._tmp, self.dbs = None, []

    def __enter__(self):
        self.dbs = [{"name": "original", "why": "the database as published",
                     "sha256": runlog.sha256(self.db_path), "conn": db.connect(self.db_path)}]
        if self.variants:
            self._tmp = tempfile.TemporaryDirectory(prefix="checkedsql-variants-")
        for v in self.variants:
            path = Path(self._tmp.name) / f"{v['name']}.sqlite"
            shutil.copyfile(self.db_path, path)
            w = sqlite3.connect(path)
            try:
                for stmt in v["sql"]:
                    w.execute(stmt)
                w.commit()
            finally:
                w.close()
            self.dbs.append({"name": v["name"], "why": v["why"], "sha256": runlog.sha256(path),
                             "conn": db.connect(path)})
        return self

    def __exit__(self, *exc):
        for d in self.dbs:
            d["conn"].close()
        if self._tmp:
            self._tmp.cleanup()

    @property
    def original(self):
        return self.dbs[0]["conn"]

    def describe(self):
        return [{k: d[k] for k in ("name", "why", "sha256")} for d in self.dbs]

    def judge(self, sql, gold_sql):
        """(verdict, detail, rows on the original). Verdict: MATCH, WRONG_RESULT, SQL_ERROR or GOLD_ERROR."""
        first_rows = None
        for i, d in enumerate(self.dbs):
            gold_rows, gold_err = db.run(d["conn"], gold_sql)
            if gold_err:
                return "GOLD_ERROR", f"gold query failed on {d['name']}: {gold_err}", first_rows
            rows, err = db.run(d["conn"], sql)
            if err:
                return "SQL_ERROR", err if i == 0 else f"on {d['name']}: {err}", first_rows
            if i == 0:
                first_rows = rows
            ok, reason = compare.compare(rows, gold_rows)
            if not ok:
                if i == 0:
                    return "WRONG_RESULT", reason, first_rows
                return "WRONG_RESULT", f"matches the original data only; on {d['name']}: {reason}", first_rows
        return "MATCH", None, first_rows
