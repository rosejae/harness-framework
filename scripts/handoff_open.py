#!/usr/bin/env python3
"""Hand a session's work over: open a herdr tab whose new Claude resumes the handoff document.

    python3 scripts/handoff_open.py .handoff/<id8>.md

The document is renamed to <id8>.opened.md, which is what tells scripts/hooks/handoff.py that this
session is handed over. A failure or an interruption undoes the run: the tab is closed, so a retry
piles up none and a prompt that may or may not have been delivered cannot be worked on twice, and the
document gets its name back. When the tab will not close, the document stays claimed for it.

herdr is a terminal workspace manager for coding agents. Outside it nothing is opened and the
command to continue by hand is printed.
"""

import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

HANDOFF_DIR = Path(__file__).resolve().parents[1] / ".handoff"
# `handoff-<id>` has to be a herdr agent name, [a-z][a-z0-9_-]{0,31}.
DOC_NAME = re.compile(r"[a-z0-9_-]{1,24}\.md")


def herdr(*args):
    # agent start gives up by itself after 30 s; this deadline is for a herdr that hangs.
    proc = subprocess.run(["herdr", *args], capture_output=True, text=True, timeout=45)
    if proc.returncode:
        raise RuntimeError(f"herdr {args[0]} {args[1]} failed: {(proc.stderr or proc.stdout).strip()}")
    return proc.stdout


def main(argv):
    if len(argv) != 1:
        sys.exit("usage: handoff_open.py .handoff/<id8>.md")
    doc = Path(argv[0])
    if doc.name.endswith(".opened.md"):
        sys.exit(f"{doc} was already handed over; nothing opened.")
    # .claude/settings.json allows this script with any argument, so this is what keeps it from
    # renaming some other file. A symlinked .handoff/ resolves elsewhere and fails the comparison.
    if doc.parent.resolve() != HANDOFF_DIR or not DOC_NAME.fullmatch(doc.name):
        sys.exit(f"{doc} is not an <id>.md in {HANDOFF_DIR}; nothing opened.")
    if doc.is_symlink() or not doc.is_file():
        sys.exit(f"{doc} does not exist or is not a regular file; nothing opened.")
    doc = doc.resolve()
    opened = doc.with_suffix(".opened.md")
    agent = f"handoff-{doc.stem}"
    by_hand = f'claude "/handoff resume .handoff/{doc.name}"'

    if os.environ.get("HERDR_ENV") != "1":
        print(by_hand)
        return

    # SIGTERM is the Bash tool's timeout; as a KeyboardInterrupt it reaches the cleanup below.
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, signal.default_int_handler)
    tab = None
    renamed = False
    try:
        created = json.loads(herdr(
            "tab", "create", "--workspace", os.environ["HERDR_WORKSPACE_ID"],
            "--cwd", str(doc.parent.parent), "--label", agent, "--no-focus"))["result"]
        tab = created["tab"]["tab_id"]
        herdr("agent", "start", agent, "--kind", "claude", "--pane", created["root_pane"]["pane_id"])
        doc.rename(opened)
        renamed = True
        herdr("agent", "prompt", agent, f"/handoff resume .handoff/{opened.name}",
              "--wait", "--until", "working", "--timeout", "20000")
    except (Exception, KeyboardInterrupt) as err:
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, signal.SIG_IGN)  # a second one must not cut the cleanup short
        print(f"handoff failed: {err!r}", file=sys.stderr)
        if tab:
            try:
                herdr("tab", "close", tab)
            except Exception as close_err:
                print(f"tab {tab} could not be closed: {close_err!r}", file=sys.stderr)
                if renamed:
                    sys.exit(f"tab {tab} may be working on .handoff/{opened.name}: look at it "
                             "before continuing that work anywhere else.")
        if renamed:
            opened.rename(doc)
        sys.exit(f"continue by hand: {by_hand}")
    print(f"handed over to {agent} in tab {tab}")


if __name__ == "__main__":
    main(sys.argv[1:])
