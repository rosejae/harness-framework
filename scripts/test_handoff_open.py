"""scripts/test_handoff_open.py — the tab a full session hands its work over to.

Driven from the outside with a fake `herdr` on PATH, so no test opens a real tab, and from a copy
of the script inside a throwaway checkout, because it accepts only its own checkout's documents. The fake logs
each call's argv next to the names `.handoff/` held at that moment, which is what pins the order
the rename and the calls happen in.
"""

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent / "handoff_open.py"
DOC = ".handoff/1a2b3c4d.md"
OPENED = ".handoff/1a2b3c4d.opened.md"
CONTINUE = f'claude "/handoff resume {DOC}"'

FAKE_HERDR = f"""#!{sys.executable}
import json, os, sys, time
call = sys.argv[1:]
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps([call, sorted(os.listdir(".handoff"))]) + "\\n")
step = " ".join(call[:2])
if step in os.environ.get("FAKE_FAIL", "").split(","):
    sys.exit('{{"error": {{"code": "' + step.replace(" ", "_") + '_refused"}}}}')
if step == os.environ.get("FAKE_HANG"):
    time.sleep(30)
if step == os.environ.get("FAKE_GARBLE"):
    print("not json")
elif step == "tab create":
    print(json.dumps({{"result": {{"tab": {{"tab_id": "w7:t9"}}, "root_pane": {{"pane_id": "w7:p9"}}}}}}))
"""


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    (root / ".handoff").mkdir(parents=True)
    (root / DOC).write_text("next: finish it\n")
    (root / "scripts").mkdir()
    shutil.copy(SCRIPT, root / "scripts")
    return root


@pytest.fixture
def run(repo, tmp_path):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    fake = bindir / "herdr"
    fake.write_text(FAKE_HERDR)
    fake.chmod(0o755)
    log = tmp_path / "herdr.log"

    def _run(doc=DOC, inside=True, interrupt=None, **env):
        """Returns (process, the herdr calls it made, the names .handoff/ ends with). `interrupt` is
        the signal the script gets once herdr hangs at the FAKE_HANG step."""
        log.write_text("")
        base = {k: v for k, v in os.environ.items() if not k.startswith("HERDR_")}
        if inside:
            base |= {"HERDR_ENV": "1", "HERDR_WORKSPACE_ID": "w7"}
        with subprocess.Popen(
            [sys.executable, "scripts/handoff_open.py", doc], cwd=repo, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env={**base, "PATH": f"{bindir}:{base['PATH']}", "FAKE_LOG": str(log), **env},
        ) as child:
            if interrupt:
                hang = json.dumps(env["FAKE_HANG"].split())[1:-1]
                deadline = time.monotonic() + 10
                while hang not in log.read_text() and time.monotonic() < deadline:
                    time.sleep(0.02)
                child.send_signal(interrupt)
            out, err = child.communicate(timeout=60)
        proc = subprocess.CompletedProcess(child.args, child.returncode, out, err)
        calls = [json.loads(line) for line in log.read_text().splitlines()]
        return proc, calls, sorted(os.listdir(repo / ".handoff"))

    return _run


def test_inside_herdr_a_new_tab_resumes_the_document(repo, run):
    proc, calls, left = run()
    assert proc.returncode == 0, proc.stderr
    argvs = [argv for argv, _ in calls]
    assert [argv[:2] for argv in argvs] == [["tab", "create"], ["agent", "start"], ["agent", "prompt"]]
    create, start, prompt = argvs

    assert create[create.index("--workspace") + 1] == "w7"
    assert create[create.index("--cwd") + 1] == str(repo)
    assert "--label" in create and "--no-focus" in create

    name = start[2]
    assert re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", name) and name == "handoff-1a2b3c4d"
    assert start[start.index("--kind") + 1] == "claude"
    assert start[start.index("--pane") + 1] == "w7:p9"

    assert prompt[2:4] == [name, f"/handoff resume {OPENED}"]
    assert "--wait" in prompt and prompt[prompt.index("--until") + 1] == "working"
    assert int(prompt[prompt.index("--timeout") + 1]) > 0

    # Renamed only once an agent is there to read it, and before it is told the path.
    assert [names for _, names in calls] == [
        ["1a2b3c4d.md"], ["1a2b3c4d.md"], ["1a2b3c4d.opened.md"]]
    assert left == ["1a2b3c4d.opened.md"]
    assert (repo / OPENED).read_text() == "next: finish it\n"


@pytest.mark.parametrize("env, closes", [
    ({"FAKE_FAIL": "tab create"}, False),
    ({"FAKE_GARBLE": "tab create"}, False),
    ({"FAKE_FAIL": "agent start"}, True),
    ({"FAKE_FAIL": "agent prompt"}, True),
    ({"PATH": "/nonexistent"}, False),
], ids=["create-fails", "create-garbled", "start-fails", "prompt-fails", "no-herdr"])
def test_a_failed_handover_is_undone_and_leaves_the_manual_command(run, env, closes):
    proc, calls, left = run(**env)
    assert proc.returncode != 0
    assert left == ["1a2b3c4d.md"], "the document must end under its original name"
    closed = [argv for argv, _ in calls if argv[:2] == ["tab", "close"]]
    assert closed == ([["tab", "close", "w7:t9"]] if closes else [])
    assert CONTINUE in proc.stdout + proc.stderr
    assert "Traceback" not in proc.stderr, proc.stderr
    if "FAKE_FAIL" in env:
        assert "_refused" in proc.stderr, "herdr's own reason must reach the reader"


def test_a_tab_that_will_not_close_keeps_the_document_claimed(run):
    """The prompt may have been delivered, so that tab may be working: a document back under its
    own name, or a command to continue, would start the same work a second time."""
    proc, _, left = run(FAKE_FAIL="agent prompt,tab close")
    assert proc.returncode != 0
    assert left == ["1a2b3c4d.opened.md"]
    said = proc.stdout + proc.stderr
    assert "w7:t9" in said and OPENED in said, said
    assert "claude \"" not in said, said
    assert "Traceback" not in proc.stderr, proc.stderr


@pytest.mark.parametrize("step", ["agent start", "agent prompt"])
@pytest.mark.parametrize("sig", [signal.SIGINT, signal.SIGTERM], ids=["SIGINT", "SIGTERM"])
def test_an_interrupted_handover_is_undone_like_a_failed_one(run, sig, step):
    """SIGTERM is what the Bash tool sends at its timeout."""
    proc, calls, left = run(interrupt=sig, FAKE_HANG=step)
    assert proc.returncode != 0
    assert calls[-1][0] == ["tab", "close", "w7:t9"], calls
    assert left == ["1a2b3c4d.md"]
    assert CONTINUE in proc.stdout + proc.stderr
    assert "Traceback" not in proc.stderr, proc.stderr


def _symlinked_dir(repo):
    (repo / ".handoff").rename(repo.parent / "elsewhere")
    (repo / ".handoff").symlink_to(repo.parent / "elsewhere")
    return DOC


def _symlinked_file(repo):
    (repo / "notes.md").write_text("x")
    (repo / ".handoff" / "abcd1234.md").symlink_to(repo / "notes.md")
    return ".handoff/abcd1234.md"


def _file(rel):
    def make(repo):
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")
        return rel
    return make


def _directory(repo):
    (repo / ".handoff" / "abcd1234.md").mkdir()
    return ".handoff/abcd1234.md"


@pytest.mark.parametrize("make", [
    _file("scripts/execute.py"), _file("docs/note.md"), _file(".handoff/sub/abcd1234.md"),
    _file("../other/.handoff/abcd1234.md"), _file(".handoff/abcd1234.txt"),
    _file(".handoff/Abcd 1234.md"), _file(f".handoff/{'a' * 25}.md"),
    _symlinked_file, _symlinked_dir, _directory,
], ids=["script", "other-doc", "nested", "other-checkout", "not-md", "bad-name", "long-name",
        "symlink", "symlinked-dir", "directory"])
def test_anything_but_a_document_of_this_checkout_is_refused(repo, run, make):
    """settings.json allows this script with any argument, so the check on the argument is all
    that keeps it from renaming an arbitrary file."""
    doc = make(repo)
    before = sorted(repo.parent.rglob("*"))
    proc, calls, _ = run(doc)
    assert proc.returncode != 0
    assert calls == []
    log_free = [p for p in sorted(repo.parent.rglob("*")) if p.name != "herdr.log"]
    assert log_free == [p for p in before if p.name != "herdr.log"]
    assert "nothing opened" in proc.stderr and "Traceback" not in proc.stderr, proc.stderr


def test_outside_herdr_it_only_prints_the_command(run):
    proc, calls, left = run(inside=False)
    assert proc.returncode == 0, proc.stderr
    assert calls == [] and left == ["1a2b3c4d.md"]
    assert proc.stdout.strip().splitlines() == [CONTINUE]


@pytest.mark.parametrize("inside", [True, False], ids=["herdr", "plain"])
@pytest.mark.parametrize("doc", [".handoff/deadbeef.md", OPENED], ids=["missing", "opened"])
def test_a_document_that_cannot_be_handed_over_opens_nothing(repo, run, doc, inside):
    if doc == OPENED:
        (repo / DOC).rename(repo / OPENED)
    before = sorted(os.listdir(repo / ".handoff"))
    proc, calls, left = run(doc, inside=inside)
    assert proc.returncode != 0
    assert calls == [] and left == before
    assert doc in proc.stderr and "Traceback" not in proc.stderr, proc.stderr
    assert "/handoff resume" not in proc.stdout, "there is nothing to continue from here"
