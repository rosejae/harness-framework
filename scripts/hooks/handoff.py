#!/usr/bin/env python3
"""Stop hook, Claude only: ask for the session's handoff document at the end of a turn, and from
THRESHOLD_TOKENS up ask for a new session to be opened on it.

A hook can neither run `/clear` nor open a session, so it only tells Claude what to do; the
`handoff` skill writes the document and scripts/handoff_open.py opens the tab. Unlike validate.sh
this is an auxiliary, not a guard: whatever it cannot read ends in silence, never in a block.
The contract is locked by scripts/test_hooks.py.

To turn it off, delete its entry under `Stop` in .claude/settings.json; `/handoff` keeps working by
hand. THRESHOLD_TOKENS suits a 1,000,000-token context window. With a 200,000-token window lower it,
or automatic compaction comes first and the handover is never asked for.
"""

import json
import os
import sys
from pathlib import Path

THRESHOLD_TOKENS = 200_000

USAGE_FIELDS = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens",
                "output_tokens")


def is_work(task):
    """A background task whose result the turn is waiting for. An artifact subscription is not:
    it stays open for the whole session."""
    return not (task.get("type") == "monitor"
                and (task.get("description") or "").startswith("live updates for artifact"))


def read_transcript(path):
    """(context tokens of the last main-thread turn, the session's entrypoint)."""
    tokens = entrypoint = None
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            record = json.loads(line)
            entrypoint = record.get("entrypoint") or entrypoint
            if record.get("type") == "assistant" and not record.get("isSidechain"):
                usage = record["message"].get("usage") or {}
                # A synthetic record (an API error shown as a reply) carries all zeros.
                tokens = sum(usage.get(f) or 0 for f in USAGE_FIELDS) or tokens
    return tokens, entrypoint


def reason(payload):
    """What to tell Claude, or None to let the turn end."""
    if (payload.get("stop_hook_active") or payload.get("agent_id")
            or payload.get("permission_mode") == "plan" or payload.get("session_crons")
            or any(is_work(task) for task in payload.get("background_tasks") or [])):
        return None
    name = payload["session_id"][:8]
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload["cwd"])
    if (root / ".handoff" / f"{name}.opened.md").exists():
        return None
    tokens, entrypoint = read_transcript(payload["transcript_path"])
    if tokens is None or entrypoint != "cli":
        return None

    doc = f".handoff/{name}.md"
    checks = ("If a lint, build or test failure arrived with this, fix it first and see the "
              "checks pass.")
    write = (f"use the `handoff` skill in `write` mode to update {doc}. "
             "If no work is left, leave no file (delete the one that is there).")
    answer = ("Reply with one line only, starting with `📝 Handoff` (if there was a failure, say above "
              "that line what you fixed, or that you could not fix it or could not run the checks).")
    if tokens < THRESHOLD_TOKENS:
        return f"{checks} Before you end the turn, {write} {answer}"
    return (f"{checks} The context has reached {tokens:,} tokens, past the handover threshold "
            f"({THRESHOLD_TOKENS:,}), so hand the remaining work to a new session. First, {write} "
            f"Once the document is written, run `python3 scripts/handoff_open.py {doc}` exactly as it "
            "is, as a command of its own, not chained to any other. If no work is left there is "
            f"no file and no session to open, so do not run it. {answer}")


def main():
    try:
        text = reason(json.load(sys.stdin))
    except Exception as err:
        print(f"handoff.py: skipped — {err!r}", file=sys.stderr)
        return
    if text:
        print(json.dumps({"decision": "block", "reason": text}, ensure_ascii=False))


if __name__ == "__main__":
    main()
