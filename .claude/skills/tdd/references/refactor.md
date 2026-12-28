# Refactor — change the structure, not the behaviour

## Before you start

- Run the whole layer. If anything fails, stop and say that green comes first: on red you cannot tell a slip
  of yours from the failure that was already there.
- When the code to reshape was not written in this cycle, check that a test covers the behaviour you are
  about to move. If none does, first add one that pins what the code does today. It passes at once, and that
  is right here: it guards the behaviour rather than asking for a new one.

## Steps

1. Look for cleanups in the code this cycle wrote or changed, or in the code the request names:
   - a hard-coded value → a named constant or an argument;
   - duplication → Extract Function;
   - a name that hides the intent → Rename;
   - a function doing two jobs → split it, and keep side effects and state small.

   Moving code into a new TypeScript or JavaScript source file needs a test file for it first, or the TDD guard
   denies the write. Move the tests that cover that code, or add one that pins what it does today.
2. Apply one and call it by its pattern name.
3. Run the tests before you start the next: one edit, one run, so that a failure points at a single change. If
   they fail, undo that refactoring at once rather than patching forward. If two cannot be separated, make them
   together and say so in the report.
4. Stop when no cleanup from step 1 is left. Finding nothing to clean up is a normal result, so say so.

## Do not

- Add behaviour, or a test for new behaviour. One you discover here is not on the list: report it and leave it.
- Clean up neighbouring code the request did not name. Mention it instead.
- Mix a structural and a behavioural change in one commit. When you are told to commit, the structural one
  goes separately and says so: `refactor(<scope>): extract <name> (structural)`.

## Done

`REFACTOR done: <pattern names, or none needed> — <N> passed, 0 failed`

If only this phase was asked for, stop here.
