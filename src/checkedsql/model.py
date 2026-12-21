"""One call to Claude per question, through the Claude Code CLI (`claude -p`). No API key.

The CLI answers with the reader's own Claude login (at Northeastern, the Claude Premium
seat). This module never reads an API key. It removes ANTHROPIC_API_KEY and
ANTHROPIC_AUTH_TOKEN from the child process's environment, so that `claude -p` cannot
quietly bill a key instead of the login.

Each call is isolated so the model sees only the system prompt and the question:
  - every built-in tool is turned off (`--tools ""`) and no MCP server is loaded,
    so it cannot open this repository and read the gold answers;
  - it runs from a new, empty temporary folder, not from the repository;
  - no session is saved, so one question cannot see another.

What is recorded per call: the raw reply, the CLI's stop reason, which model(s) the CLI
reports as having answered, token counts, and an error message when no reply came back.
Nothing about the reply is fixed up here; contract.py judges it. No cost is recorded:
under the Northeastern plan there is no per-call bill to report, and any dollar figure
the CLI prints is its own estimate, not a measurement.
"""
import json
import os
import subprocess
import tempfile
from dataclasses import dataclass, field

DEFAULT_MODEL = "claude-opus-5-5"
DEFAULT_EFFORT = "medium"
EFFORTS = ("low", "medium", "high")
CREDENTIAL_VARS = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")
TIMEOUT_S = 300


@dataclass
class Reply:
    text: str | None                  # None when no reply came back (see error)
    stop_reason: str | None
    requested_model: str
    served_by: str | None             # model name(s) the CLI reports, or None if it reported none
    fell_back: bool                   # True when the CLI reports a model other than the one requested
    request_id: str | None            # the CLI's session id
    usage: dict = field(default_factory=dict)
    error: str | None = None          # why there is no reply: login, network, timeout, bad output


def command(system, model=DEFAULT_MODEL, effort=DEFAULT_EFFORT, binary="claude"):
    """The exact argv of one call. The question goes on stdin, never on the command line."""
    argv = [binary, "-p", "--output-format", "json", "--model", model,
            "--system-prompt", system, "--tools", "", "--strict-mcp-config",
            "--no-session-persistence", "--disable-slash-commands"]
    if effort:
        argv += ["--effort", effort]
    return argv


def child_env(environ=None):
    """The child's environment: the caller's, minus any API credential."""
    env = dict(os.environ if environ is None else environ)
    for name in CREDENTIAL_VARS:
        env.pop(name, None)
    return env


class ClaudeCLI:
    """Asks Claude through `claude -p`. `runner` is subprocess.run, or a fake in the tests."""

    kind = "claude-cli"

    def __init__(self, model=DEFAULT_MODEL, effort=DEFAULT_EFFORT, binary="claude",
                 runner=subprocess.run, timeout=TIMEOUT_S):
        self.model, self.effort, self.binary = model, effort, binary
        self.runner, self.timeout = runner, timeout

    def version(self):
        try:
            p = self.runner([self.binary, "--version"], capture_output=True, text=True, timeout=60,
                            env=child_env())
            return (p.stdout or "").strip() or None
        except (OSError, subprocess.SubprocessError):
            return None

    def ask(self, system, question):
        argv = command(system, self.model, self.effort, self.binary)
        with tempfile.TemporaryDirectory(prefix="checkedsql-call-") as empty:
            try:
                p = self.runner(argv, input=question, capture_output=True, text=True,
                                timeout=self.timeout, cwd=empty, env=child_env())
            except FileNotFoundError:
                return self._failed(f"`{self.binary}` not found: install Claude Code and sign in")
            except subprocess.TimeoutExpired:
                return self._failed(f"no reply within {self.timeout}s")
        return parse(p.returncode, p.stdout, p.stderr, self.model)

    def _failed(self, error):
        return Reply(None, None, self.model, None, False, None, {}, error)


def parse(returncode, stdout, stderr, requested_model):
    """Turn the CLI's JSON result into a Reply. A failed call is an error, never an empty answer."""
    try:
        data = json.loads(stdout or "")
    except json.JSONDecodeError:
        msg = (stderr or stdout or "").strip().splitlines()
        return Reply(None, None, requested_model, None, False, None, {},
                     f"exit {returncode}, output was not JSON: {msg[-1] if msg else 'empty'}")
    served = sorted((data.get("modelUsage") or {}).keys())
    u = data.get("usage") or {}
    usage = {k: u.get(k) for k in ("input_tokens", "output_tokens",
                                   "cache_read_input_tokens", "cache_creation_input_tokens")}
    reply = Reply(
        text=data.get("result"),
        stop_reason=data.get("stop_reason"),
        requested_model=requested_model,
        served_by=", ".join(served) or None,
        fell_back=bool(served) and any(not m.startswith(requested_model) for m in served),
        request_id=data.get("session_id"),
        usage=usage,
    )
    if data.get("is_error") or returncode != 0:
        reply.text, reply.error = None, (data.get("result") or f"exit {returncode}").strip()
    return reply
