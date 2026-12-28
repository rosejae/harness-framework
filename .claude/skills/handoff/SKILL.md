---
description: Writes the work left in this session to `.handoff/`, or resumes the work an earlier session left there. Use it when the user asks for a handoff or wants to go on in another session ("write a handoff", "I'll pick this up in another session"), when they hand you a handoff file to work from ("continue from @handoff.md"), and when the Stop hook asks for one. Not for a question about what a handoff says, nor for running phases/ steps.
argument-hint: "[write [focus of the next session] | resume [path]] (empty = write)"
---

Carry unfinished work from one session to the next. The document is per session so that no other session
overwrites it, and outside git so that an old one never looks as current as the tree. A Claude-only Stop hook,
`scripts/hooks/handoff.py`, asks for it every turn because nobody remembers to.

If this body is already in your context, follow it without calling the skill again.

## Arguments

- `write`, or nothing: write this session's document. Any other text is the focus of the next session: put the
  tasks that serve it first and cut detail that does not. The user's instructions and limits stay whatever the focus.
- `resume [path]`: continue from a document. A request to work from a handoff file is this mode too.

## `write`

1. **Checks first.** If a lint, build or test failure arrived together with the hook's request, fix it and see
   `npm run lint && npm run build && npm run test` pass before you write: the Stop hook does not run them again on
   this turn. If you cannot fix it, the failure is the first next task.
2. **Decide whether work is left.** Work is left when something the user asked for is unfinished, or waits on an
   answer from them. An idea nobody asked for is not, and neither is an uncommitted diff by itself.
   - Nothing left: write no file, delete this session's file with a plain `rm` if there is one, and go to step 5.
3. **Write the file whole**, over the previous version: the path the hook named, or
   `.handoff/<first 8 characters of $CLAUDE_CODE_SESSION_ID>.md` at the repository root. Take the time, branch and
   HEAD from `date`, `git branch --show-current` and `git rev-parse --short HEAD`, not from memory.
4. **Hand over, only if the hook asked for it**: `python3 scripts/handoff_open.py <the file>`, with the
   path relative to the repository root, as a Bash call of its own: chained to anything else, or piped, it no
   longer matches its `allow` rule. If it is refused, do not try another way; give the user the command to
   continue by hand. The script opens a tab in herdr, a terminal workspace manager for coding agents; outside
   herdr it opens nothing and prints that command itself. Once it has opened the new tab, the work belongs to that
   session: do not continue it here.
5. **Report** as in Output.

### The document

English, except the user's own words, which stay quoted as they were typed. Keep it to about a page. Leave out a
section that has nothing in it.

```markdown
# Handoff — <the goal in a few words>

Written <date and time>, branch `<branch>`, HEAD `<short sha>`. True at that moment only: check it against the tree.

## Goal, and what the user said
## Done
## Next tasks
## Waiting for the user
## Tried and failed
## Working tree
## Skills to use
```

- **Goal, and what the user said**: every instruction and limit still in force, quoted. Do not soften, widen or
  drop one, and do not present your own inference as theirs.
- **Done**: by commit or file path. Give the check that proved each item, and mark `unverified` anything you
  did not see pass.
- **Next tasks**: in order, each with the condition that makes it done.
- **Waiting for the user**: the question, the options, and what it blocks. An approval to commit or push goes no
  further than this session, so a commit or push still to be made belongs here.
- **Tried and failed**: what was tried and the result that ruled it out.
- **Working tree**: uncommitted files, which of them are not this session's, and processes left running.
- **Skills to use**: the skills the next tasks call for.
- Point at what a document, an ADR or a diff already holds instead of copying it. Write a path in backticks, not
  as a markdown link.
- No secrets: no key, token, password or personal data, not even inside a quoted command or log.

## `resume`

1. **Claim the document.** Use the path you were given. With none, take the newest file in `.handoff/` whose name
   does not end in `.opened.md`, and name any others you passed over. If there is none, say so and stop.
   - `.handoff/<id>.md`: rename it to `.handoff/<id>.opened.md`, so no other session picks it up.
   - Already `.opened.md`, or a file outside `.handoff/`: use it as it is.
2. **Compare it with the tree.** Read it, then check the branch, HEAD, the commits it names and the uncommitted
   files with `git status` and `git log`. Tell the user what no longer matches before anything else. The tree wins.
3. **Take over its limits, not its approvals.** The quoted instructions and limits still bind. Everything else is
   an earlier session's account, so check a claim before you build on it. Commit, push, or do anything else that
   needs approval only when the user approves it in this session.
4. **Start the first next task now**, without asking whether to begin. If it depends on an item under *Waiting for
   the user*, take the next one that does not. If they all do, ask the question and stop.

What is still left when this session ends goes into this session's own file, never back into the `.opened.md`.

## Output

- **`write` asked for by the hook**: the user already has the answer to their request, so do not repeat it. Finish
  with one line that starts with `📝 Handoff`, with the rest in the user's language, for example:
  - `📝 Handoff: 2 tasks left — .handoff/1a2b3c4d.md`
  - `📝 Handoff: nothing left`
  - `📝 Handoff: continuing in a new tab — .handoff/1a2b3c4d.opened.md`
  - `📝 Handoff: no new tab was opened, continue by hand — <the command the script printed>`
  - `📝 Handoff: not handed over, look at tab <tab id> — .handoff/1a2b3c4d.opened.md`, when the script said
    that tab may already be working on the document

  That line is the whole reply, unless a lint, build or test failure arrived on this turn. Then say above it what
  you fixed, or that the checks still fail or could not be run, and why.
- **`write` asked for by the user**: the path, the next tasks in a line each, and `/handoff resume <path>` for the
  next session.
- **`resume`**: what no longer matches, or that everything does, then the work itself.
