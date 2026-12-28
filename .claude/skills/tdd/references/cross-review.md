# Cross-review — the other model reads the change

Run this once, at the end of a full cycle, with the tests green and before any commit. The model that wrote
the code does not review it, because it tends to repeat its own blind spots.

## Pick the row by who you are

Go by your own identity, not by environment variables: a Codex started from inside Claude can inherit
`CLAUDECODE`, and would then ask itself for the review.

### You are Claude → Codex reviews

```bash
codex exec review --uncommitted --disable hooks -c sandbox_mode=read-only -o <file> < /dev/null
```

- In the main session, start it with the Bash tool's `run_in_background` and wait for the notification. In a
  sub-agent, run it in the foreground with the Bash tool's `timeout` parameter at 600000 ms: a notification that
  comes after your final response reaches nobody.
- Then read `<file>`: a summary and findings marked `[P1]` to `[P3]` with path and line. Leave stdout alone, it
  is the full transcript.
- `<file>` is an absolute path outside the repository, such as the session scratchpad. Inside the tree it
  would become part of the change under review.
- Keep `-c sandbox_mode=read-only`. Without it the reviewer can write to the tree, and this subcommand has no
  `--sandbox` flag.
- Put nothing in front of the command, neither `cd` nor a shell `timeout`: the permission rule matches
  `codex exec review` at the start of the line.
- `--uncommitted` already takes in untracked files. It, `--base` and a prompt exclude one another.

### You are Codex → Claude reviews

```bash
claude -p "/code-review high Review the uncommitted changes in this working tree: the unstaged and staged diff against HEAD, plus every untracked file listed by git status (read those files in full, because git diff does not show them). This is read-only: do not edit, stage or commit anything, and do not invoke the tdd skill." --permission-mode dontAsk --allowedTools "Read,Grep,Glob,Bash(git diff:*),Bash(git status:*),Bash(git log:*),Bash(git show:*)" --disallowedTools "Edit,Write,NotebookEdit,Bash(npm *),Bash(python3 *),Bash(codex *),Bash(git * --output*)" --settings '{"disableAllHooks":true}' < /dev/null
```

- The default Codex sandbox blocks the network, so request escalated permissions for this one command. A
  `scripts/execute.py` run has no sandbox and needs no request.
- Codex's automatic approval review may refuse the request, because the command sends code to Claude, unless
  the user has said that is allowed. A refusal means `review not run`.
- Keep the whole `--disallowedTools` list. The project's own allow rules would otherwise let the reviewer run
  the tests, start a review of its own and hand work over, and `git diff --output` writes a file.
- Keep `high`. Without a level, `/code-review` reuses the last one typed on this machine.
- The findings are printed, as a list or as a JSON array. A side command denied inside the review does not
  make it a failed review.

Both commands turn the reviewer's hooks off so that its Stop checks do not run on top of yours, and `< /dev/null`
keeps either CLI from waiting on stdin.

### The change is already committed

Give either reviewer the same range. For Codex, use `--base <branch>` in place of `--uncommitted`. For Claude,
have the prompt name `git diff <branch>...HEAD` in place of the uncommitted changes and untracked files, and
keep its last sentence.

## Handle the findings

The review is a claim, not a verdict. For each finding, open the code and decide:

- **A real bug in this change, or one it causes in other code:** write a test that fails because of
  it, run it on its own and read the failure, then fix it and run the whole layer again.
- **Wrong, a matter of taste, or outside what was asked:** leave the code alone and give the reason in one line.
- **Real, but there before this change:** report it and leave it.

Do not ask for a second review after the fixes. The new tests are what covers them.

## When the review does not run

A missing login, a usage limit, a refused approval, a timeout, a non-zero exit or an empty answer all mean there
was no review. Report `review not run: <reason>`, never a pass, and do not review the change yourself in its place.
Do not work around a refusal.

In a `phases/` step, run the review before the step's commit, and when it did not run put that line in the step's
`summary` and finish the step. The review counts against the step's time limit (`timeout_s`, 1800 seconds unless
the step sets it), so a large step may need a longer one.
