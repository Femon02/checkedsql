"""RUN_LOG.md: one entry per run, appended, never rewritten.

Every command that produces a result (check-gold, check-wrong, suite, run, doctor)
appends an entry with: when, the exact command, the commit it ran at and whether the
working tree had uncommitted changes, a SHA-256 of every input file, the one-line
result, and the audit file(s) the run wrote. A number in the README or a report can
then be traced to the entry, and the entry to the commit and the inputs.
"""
import datetime
import hashlib
import shlex
import subprocess
import sys
from pathlib import Path

HEADER = ("# Run log\n\nAppended automatically by `python -m checkedsql`, one entry per run. "
          "Do not edit entries; add a note under one if it needs explaining.\n")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 16), b""):
            h.update(block)
    return h.hexdigest()


def git_state(root):
    """('abc1234', clean?) or (None, None) outside a Git checkout. Run outputs don't count as changes."""
    try:
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True,
                              text=True, timeout=10)
        status = subprocess.run(["git", "status", "--porcelain", "--", ".", ":!output", ":!RUN_LOG.md"],
                                cwd=root, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None, None
    if head.returncode != 0:
        return None, None
    return head.stdout.strip(), status.stdout.strip() == ""


def new_path(folder, stem, suffix):
    """folder/stem<suffix>, or stem-2, stem-3, ... : an output file is never overwritten.
    (Found 2026-12-15: two runs started in the same second and the second replaced the first.)"""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    n = 1
    while True:
        path = folder / (f"{stem}{suffix}" if n == 1 else f"{stem}-{n}{suffix}")
        try:
            with open(path, "x"):
                return path
        except FileExistsError:
            n += 1


def stamp():
    return datetime.datetime.now().astimezone()


def _rel(p, root):
    p, root = Path(p).resolve(), Path(root).resolve()
    return str(p.relative_to(root)) if p.is_relative_to(root) else str(p)


def append(log_path, root, name, argv, result, outputs=(), inputs=(), when=None):
    """name: the command (run, check-gold, ...); argv: the arguments after `python -m checkedsql`."""
    log_path, root = Path(log_path), Path(root)
    when = when or stamp()
    commit, clean = git_state(root)
    where = (f"`{commit}`" + ("" if clean else " (plus uncommitted changes)")) if commit else "not a Git checkout"
    lines = [f"## {when.isoformat(timespec='seconds')} · {name}", "",
             f"- Command: `python -m checkedsql {shlex.join(argv)}`",
             f"- Commit: {where}",
             f"- Python: {sys.version.split()[0]}"]
    lines += [f"- Input: `{_rel(p, root)}` sha256 `{sha256(p)[:16]}`" for p in inputs]
    lines.append(f"- Result: {result}")
    lines += [f"- Audit: `{_rel(p, root)}`" for p in outputs]
    text = ("" if log_path.exists() else HEADER) + "\n" + "\n".join(lines) + "\n"
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(text)
    return commit
