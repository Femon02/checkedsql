"""Offline mode: score replies that were collected earlier, without calling a model.

A replies file is JSON:

    {"model": "claude-opus-5-5",
     "how": "one sentence on how the replies were produced",
     "replies": {"1": "SELECT ...", "2": "CANNOT_ANSWER", ...}}

Every reply goes through exactly the same contract check, read-only database and
comparator as a live run. What a replay cannot give you: token counts, the stop
reason, or which model actually served the request. Those fields are recorded as
unknown, never as zero, and the report says the run was a replay.
"""
import json
from pathlib import Path

from .model import Reply


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    for key in ("model", "how", "replies"):
        if key not in data:
            raise ValueError(f"{path}: missing {key!r}")
    return data


class ReplayBackend:
    """Answers each question from a replies file, in place of `claude -p`."""

    kind = "replay"

    def __init__(self, replies_by_id, questions, model="replay"):
        by_text = {q["question"]: str(q["id"]) for q in questions}
        missing = [i for i in by_text.values() if i not in replies_by_id]
        if missing:
            raise ValueError(f"replies file has no reply for question(s) {', '.join(missing)}")
        self._replies = {text: replies_by_id[i] for text, i in by_text.items()}
        self.model = model

    def ask(self, system, question):
        usage = dict.fromkeys(("input_tokens", "output_tokens", "cache_read_input_tokens",
                               "cache_creation_input_tokens"))
        return Reply(self._replies[question], None, self.model, None, False, None, usage)
