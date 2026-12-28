---
description: Implements a behaviour test-first — a failing test, the minimal code that passes it, a refactor on green, then one review by the other model (Codex reviews Claude's work, Claude reviews Codex's). Use it whenever code behaviour in this repository is added, fixed or restructured, in the app or in the Python under scripts/, even when the request does not mention tests or TDD ("add this feature", "fix this bug", "clean this up without changing what it does"), and for a phases/ step that writes code. Not for docs or config edits, questions, reviews, commits, or a one-line type or lint fix.
argument-hint: "[red|green|refactor] <behaviour> (no phase = the full cycle and the cross-review)"
---

Build a change in Kent Beck's red → green → refactor order, then have the model that did not write it
review it, because a model reading its own change tends to miss again what it missed while writing. Claude and
Codex run these same files: `.agents/skills/tdd` is a link to this directory.

If you were started to *review* a change, this skill is not for you: report your findings and stop.
Running it would start a second review from inside the first.

## Arguments

- No phase: the full cycle — red, green, refactor, then the cross-review.
- `red`, `green` or `refactor` as the first word: that phase alone. Stop when it is done, with no review —
  the cycle is not finished, so there is nothing whole to review yet.
- The rest is the behaviour to build. When it is empty, take it from the conversation or from the
  `phases/` step file being run.

## Procedure

1. **List the behaviours.** Take them from the request or the step file, one checkable sentence each, and
   write the list in the conversation. Keep it there, not in a file. It holds what the request asks for and
   nothing else: report a missing behaviour or a nearby problem you find on the way, and leave it.
   Review findings have their own rule in step 5.
   - A request that changes no behaviour has nothing to turn red: skip to step 4.
2. **Red.** Read [`references/red.md`](references/red.md) and follow it.
3. **Green.** Read [`references/green.md`](references/green.md) and follow it.
4. **Refactor.** Read [`references/refactor.md`](references/refactor.md) and follow it.
5. **Cross-review.** Read [`references/cross-review.md`](references/cross-review.md) and follow it, once.

Whoever does a phase reads its reference when that phase starts, not before. Each one forbids what the next
one asks for, so reading ahead blurs the phase you are in.

## When a sub-agent does the work

- Brief it with the behaviour list as it stands, adding nothing, and tell it to follow this file and to read
  each phase's reference itself. A summary in your own words drops rules you will not notice are gone.
- One of you runs the cross-review, once, and handles its findings: the sub-agent when it has the whole cycle,
  you when the phases are split up. Say which in the brief.
- Copy the sub-agent's phase lines and review result into your final answer, because the user does not see its report.

## Which tests to run

| Area | One test while you work | The whole layer |
|---|---|---|
| The app (TypeScript, JavaScript) | `npm test -- <file>` | `npm test` |
| The harness (the Python in `scripts/`) | `python3 -m pytest scripts/<test file>` | `python3 -m pytest scripts` |

Edit this table when the project's stack differs. Run the layer the change is in, or both when it crosses two.
Start a layer that takes minutes in the background from the main session, and in the foreground inside a
sub-agent. A skipped suite is neither red nor green.

A test that starts a child process or opens a port can fail with `EPERM` in Codex's default sandbox. Request
escalated permissions for that command rather than skipping the phase that needs it.

The TDD guard hook denies an edit to a TypeScript or JavaScript source file that has no test file. It only checks
that the file exists, so passing it is not red: the test still has to be seen failing.

Commit only when the user or the step file says to.

## Output

One line per phase that ran, as its reference words it, then for a full cycle:

- the review: who reviewed, and for each finding whether it was fixed or dismissed and why —
  or `review not run: <reason>`;
- the last test command and its pass and fail counts.

---

The three phase references are adapted from the `tdd-red`, `tdd-green` and `tdd-refactor` commands of
[claude-code-expert/markdown-editor](https://github.com/claude-code-expert/markdown-editor) (Apache-2.0),
translated and with the milestone file removed.
