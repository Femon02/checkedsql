"""Turn a run file and its hand labels into a short Markdown report."""
import json
from collections import Counter
from pathlib import Path

from . import labels


def build(run_path):
    data = json.loads(Path(run_path).read_text())
    s, rows = data["summary"], data["results"]
    lab = labels.load(run_path)
    misses = [r for r in rows if r["verdict"] != "MATCH"]
    unlabelled = [r["id"] for r in misses if r["id"] not in lab]
    checker = [r["id"] for r in misses if lab.get(r["id"], {}).get("category") == "checker-mistake"]
    matched = s["verdicts"]["MATCH"]
    not_model = [r["id"] for r in misses if r["verdict"] in ("MODEL_ERROR", "NOT_RUN", "GOLD_ERROR")]
    model_errors = len(misses) - len(checker) - len(set(not_model) - set(checker))

    src = s.get("source") or {"kind": "api"}
    replayed = src.get("kind") == "replay"
    t = s["tokens"]
    out = [f"# CheckedSQL run {s['run_at']}", ""]
    if replayed:
        out += [f"**Replay, not a live model run.** Replies from `{src['file']}`: model `{s['model']}`. {src['how']}",
                "Token counts, stop reason and the serving model are not measured in a replay.", ""]
    else:
        how = {"claude-cli": "live run through `claude -p` (Claude Code CLI, no API key)",
               "api": "live API run (before 2026-12-15)"}.get(src.get("kind"), src.get("kind"))
        out += [f"Model `{s['model']}`, effort `{s['effort']}`, {how}."
                + (f" CLI version: `{src['cli_version']}`." if src.get("cli_version") else "")]
    if src.get("database_pinned") is False:
        out += ["**UNVERIFIED DATABASE.** This run used a database file that is not the one the gold answers were "
                "hand-checked on (data/MANIFEST.json). A MATCH here does not mean the answer is right.", ""]
    for c in s.get("corrections") or []:
        out += [f"**Corrected {c['date']}:** {c['fields']} was {c['was']!r}, now {c['now']!r}. {c['why']}", ""]
    if s.get("stopped"):
        out += ["", f"**Run stopped early:** {s['stopped']}. Questions after that point are NOT_RUN, "
                "not wrong answers.", ""]
    if s.get("suite"):
        out += [f"Judged on {len(s['suite'])} database(s): "
                + ", ".join(f"`{v['name']}`" for v in s["suite"]) + ". A MATCH must match on every one.", ""]
    out += [
        f"Database `{s['db']}`, {s['questions']} questions.",
        "",
        f"- **Matched the hand-checked answer:** {matched}/{s['questions']}",
        f"- **Model errors:** {model_errors}" + (f" (plus {len(checker)} checker mistake(s), counted separately)" if checker else ""),
        *([f"- **No answer to score** (call failed, not run, or gold error): {len(not_model)}"] if not_model else []),
        *([f"- **Replies word for word the same as the gold SQL:** {s['identical_to_gold']} "
            "(not wrong in itself for a short question, but in a replay it is the first thing to check: "
            "the harness cannot tell who wrote a reply)"] if s.get("identical_to_gold") else []),
        *([] if replayed else [
            f"- **Served by a model other than the one requested:** {s['fallbacks']}",
            f"- **Tokens (as reported by the CLI):** {t['input_tokens']} in, {t['output_tokens']} out, "
            f"{t['cache_read_input_tokens']} cache read"]),
        "",
        "| Verdict | Count |", "|---|---|",
        *[f"| {v} | {n} |" for v, n in s["verdicts"].items() if n],
        "",
    ]
    if misses:
        cats = Counter(lab[r["id"]]["category"] for r in misses if r["id"] in lab)
        out += ["## Failure categories (assigned by hand)", ""]
        out += [f"- **{c}** ({labels.CATEGORIES[c]}): {n}" for c, n in cats.most_common()]
        if unlabelled:
            out.append(f"- **not labelled yet:** questions {', '.join(map(str, unlabelled))}")
        out += ["", "## Every miss", "",
                "| # | Question | Verdict | Category | Note |", "|---|---|---|---|---|"]
        for r in misses:
            e = lab.get(r["id"], {})
            out.append(f"| {r['id']} | {r['question']} | {r['verdict']} | {e.get('category', '—')} | "
                       f"{(e.get('note') or r.get('detail') or '').replace('|', '/')} |")
    return "\n".join(out) + "\n"
