"""The ethics gate: privacy and honesty checks. `run` refuses to call the model unless both pass.

PRIVACY
  P1 no credential in any file Git would commit (tracked, or untracked and not ignored)
  P2 no credential anywhere in the Git history (every commit, every branch)
  P3 no credential-type file tracked (.env, *.pem, id_rsa, credentials.json, ...)
  P4 no email address in a tracked text file (personal data); Chinook's fictional
     customers live in the binary .sqlite file, which is public sample data (data/NOTICE.md)
  P5 no code that reads an API key (an SDK import, or any read of the environment)
  P6 untracked files that are not ignored are listed, so nothing is committed by accident

HONESTY
  H1 every saved run says where its answers came from (replay or claude -p)
  H2 no run records a measurement it did not make: a replay has no token counts,
     and no run records a dollar cost
  H3 every headline number in docs/CLAIMS.json is recomputed now and must equal the
     stated value, and must appear word for word in the file it is claimed in (drift check)
  H4 no placeholder text ([ASK ME], TODO, TBD, FILL IN) in the README, docs or reports
  H5 every saved run made since the run log started has a RUN_LOG.md entry

A PASS here is not proof of honesty. It shows that these specific failures were not
found. A person still reads the output and signs the attestation (reports/ATTESTATION.md).
"""
import json
import re
import subprocess
from pathlib import Path

SECRET_PATTERNS = {
    "Anthropic key": re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"),
    "OpenAI-style key": re.compile(r"\bsk-[A-Za-z0-9]{32,}"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    "private key block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "key assigned a value": re.compile(r"(?:API_KEY|AUTH_TOKEN|SECRET)\s*=\s*['\"]?[A-Za-z0-9_\-]{16,}"),
}
FORBIDDEN_NAMES = re.compile(r"(^|/)(\.env(\..*)?|id_rsa|id_ed25519|credentials\.json|.*\.pem|.*\.p12|"
                             r"settings\.local\.json|\.netrc)$")
EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
# Built from pieces so that this file does not match its own pattern.
_SDK = "anth" + "ropic"
KEY_READING = re.compile("|".join([f"import {_SDK}", f"from {_SDK}", "get" + "env", r"environ\[", r"environ\.get"]))
PLACEHOLDER = re.compile(r"\[ASK ME\]|\bTODO\b|\bTBD\b|\[FILL IN|FILL IN:")
DOC_GLOBS = ("README.md", "AGENTS.md", "docs/*.md", "reports/*.md")


def _git(root, *args):
    p = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=120)
    if p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {p.stderr.strip()}")
    return p.stdout


def _text(path, limit=2_000_000):
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if len(data) > limit or b"\0" in data[:8192]:
        return None
    return data.decode("utf-8", errors="replace")


def _check(name, ok, detail, failures=()):
    return {"check": name, "ok": ok, "detail": detail, "failures": list(failures)[:20]}


def key_readers(root):
    """Lines in src/ that import an SDK or read the environment (check P5). Needs no Git."""
    readers = []
    for f in sorted((Path(root) / "src").rglob("*.py")):
        for i, line in enumerate(f.read_text().splitlines(), 1):
            if KEY_READING.search(line):
                readers.append(f"{f.relative_to(root)}:{i}")
    return readers


def privacy(root):
    root = Path(root)
    try:
        tracked = [l for l in _git(root, "ls-files").splitlines() if l]
        untracked = [l for l in _git(root, "ls-files", "--others", "--exclude-standard").splitlines() if l]
    except (OSError, RuntimeError) as e:
        readers = key_readers(root)
        return [_check("P1-P4 blocked: not a Git checkout, or git is not installed", False, str(e)[:200]),
                _check("P5 no code reads an API key", not readers, "src/ scanned", readers)]
    out = []

    hits, scanned = [], 0
    for rel in tracked + untracked:
        text = _text(root / rel)
        if text is None:
            continue
        scanned += 1
        for label, pat in SECRET_PATTERNS.items():
            for m in pat.finditer(text):
                hits.append(f"{rel}:{text.count(chr(10), 0, m.start()) + 1}: {label}")
    out.append(_check("P1 no credential in files Git would commit", not hits,
                      f"{scanned} text files scanned ({len(tracked)} tracked, {len(untracked)} untracked)", hits))

    history = _git(root, "log", "-p", "--all", "--no-color", "--format=commit %h")
    hist_hits, commit = [], None
    for line in history.splitlines():
        if line.startswith("commit "):
            commit = line.split()[1]
        elif line.startswith("+") and not line.startswith("+++"):
            for label, pat in SECRET_PATTERNS.items():
                if pat.search(line):
                    hist_hits.append(f"commit {commit}: {label}")
    n_commits = int(_git(root, "rev-list", "--all", "--count").strip())
    out.append(_check("P2 no credential in the Git history", not hist_hits,
                      f"{n_commits} commits scanned (every line ever added)", hist_hits))

    bad_names = [r for r in tracked if FORBIDDEN_NAMES.search(r)]
    out.append(_check("P3 no credential-type file tracked", not bad_names, f"{len(tracked)} tracked files", bad_names))

    emails = []
    for rel in tracked:
        text = _text(root / rel)
        if text:
            emails += [f"{rel}: {m.group(0)}" for m in EMAIL.finditer(text)]
    out.append(_check("P4 no email address in tracked text files", not emails,
                      "personal data check; the .sqlite sample data is binary and fictional (data/NOTICE.md)", emails))

    readers = key_readers(root)
    out.append(_check("P5 no code reads an API key", not readers, "src/ scanned for SDK imports and environment reads",
                      readers))

    out.append(_check("P6 untracked files listed (not a failure)", True,
                      f"{len(untracked)} untracked, not ignored" + (": " + ", ".join(untracked[:10]) if untracked else ""),
                      []))
    return out


def honesty(root, compute_claims):
    """compute_claims: callable returning {claim_id: value as a string}, recomputed from the code and data."""
    root = Path(root)
    runs = sorted((root / "output" / "runs").glob("run_*.json"))
    out = []

    unlabeled, invented = [], []
    for p in runs:
        s = json.loads(p.read_text())["summary"]
        kind = (s.get("source") or {}).get("kind")
        if kind not in ("replay", "claude-cli", "api"):
            unlabeled.append(p.name)
        if s.get("cost_usd") is not None:
            invented.append(f"{p.name}: records a dollar cost")
        if kind == "replay" and any(v is not None for v in (s.get("tokens") or {}).values()):
            invented.append(f"{p.name}: a replay records token counts")
    out.append(_check("H1 every run says where its answers came from", not unlabeled, f"{len(runs)} runs", unlabeled))
    out.append(_check("H2 no run records a measurement it did not make", not invented, f"{len(runs)} runs", invented))

    claims_file = root / "docs" / "CLAIMS.json"
    drift = []
    claims = json.loads(claims_file.read_text()) if claims_file.exists() else []
    actual = compute_claims() if claims else {}
    for c in claims:
        got = actual.get(c["id"])
        if got != c["value"]:
            drift.append(f"{c['id']}: claimed {c['value']!r}, recomputed {got!r}")
        for rel in c["appears_in"]:
            text = _text(root / rel) or ""
            if c["text"] not in text:
                drift.append(f"{c['id']}: {rel} does not say {c['text']!r}")
    out.append(_check("H3 every headline number recomputes and appears where claimed", bool(claims) and not drift,
                      f"{len(claims)} claims in docs/CLAIMS.json" if claims else "docs/CLAIMS.json missing", drift))

    placeholders = []
    for pattern in DOC_GLOBS:
        for f in sorted(root.glob(pattern)):
            for i, line in enumerate((_text(f) or "").splitlines(), 1):
                if PLACEHOLDER.search(line):
                    placeholders.append(f"{f.relative_to(root)}:{i}")
    out.append(_check("H4 no placeholder text in README, docs or reports", not placeholders,
                      ", ".join(DOC_GLOBS), placeholders))

    log = _text(root / "RUN_LOG.md") or ""
    first = re.search(r"^## (\S+)", log, re.MULTILINE)
    unlogged, before = [], []
    for p in runs:
        run_at = json.loads(p.read_text())["summary"]["run_at"]
        if first and run_at < first.group(1):
            before.append(p.name)
        elif p.name not in log:
            unlogged.append(p.name)
    out.append(_check("H5 every run since the log started has a RUN_LOG.md entry", not unlogged,
                      f"{len(runs) - len(before)} runs checked; {len(before)} predate the log "
                      + (f"({', '.join(before)})" if before else ""), unlogged))
    return out
