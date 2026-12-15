"""Pin what the gold answers were hand-checked against (data/MANIFEST.json).

Break found on 2026-12-15: in a copy of the database with 'Brazil' renamed 'Brasil',
every gold query still ran, check-gold passed, and the replay still scored 20/20,
because the gold answer and the model's answer both quietly became 0. A hand-checked
gold answer is only checked for the exact data it was checked on.

So the manifest records:
  - the SHA-256 of the database file the gold answers were checked against;
  - a fingerprint (SHA-256 of the sorted, rounded result rows) of each gold query's
    result on that file, as checked by hand.
check-gold fails when either differs; `run` refuses a database that is not the
pinned one unless --unverified-db is given, and then the run says so.

Updating the manifest is a human step: re-check the changed gold answers by hand,
then rewrite the entry, and say who checked it and when (`checked_by`, `checked_on`).
"""
import hashlib
import json
from pathlib import Path

from . import compare, db, runlog


def fingerprint(rows):
    return hashlib.sha256(json.dumps(compare.normalize(rows), default=str).encode()).hexdigest()[:16]


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def db_status(manifest, db_path):
    """(ok, message) for the database file."""
    actual = runlog.sha256(db_path)
    if actual == manifest["database"]["sha256"]:
        return True, f"database matches the pinned file ({actual[:16]})"
    return False, (f"database {Path(db_path).name} is not the file the gold answers were checked on "
                   f"(sha256 {actual[:16]}, pinned {manifest['database']['sha256'][:16]})")


def gold_drift(manifest, conn, questions):
    """Questions whose gold result on the original database differs from the hand-checked fingerprint."""
    pinned = {int(k): v for k, v in manifest["gold_fingerprints"].items()}
    drift = []
    for q in questions:
        rows, err = db.run(conn, q["gold_sql"])
        got = None if err else fingerprint(rows)
        if pinned.get(q["id"]) != got:
            drift.append({"id": q["id"], "pinned": pinned.get(q["id"]), "now": got})
    return drift
