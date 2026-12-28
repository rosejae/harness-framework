# Green — the least code that passes

Write just enough code to pass the failing tests, and no more. Anything extra is behaviour no test asked for.

## Before you start

There must be failing tests for this behaviour. If there are none, stop and say that red comes first.

## Steps

1. Make the failing tests pass one at a time, in list order, with the simplest code that works. Returning a
   constant is a fair first move, because the next test forces the general form.
2. Keep domain logic in pure functions, away from the file system and HTTP.
3. Run the whole layer. Every test must pass, the old ones as well as the new.

## Do not

- Build something the current tests do not require.
- Weaken a test to get a pass: no loosened assertion, no skip, no deleted case, no expected value copied from
  the output. If a test turns out to be wrong, say so, correct it to the requested behaviour, and see it fail
  again before you go on.
- Restructure code. That is the next phase, when the tests can catch a slip.

## Done

`GREEN confirmed: <N> passed, 0 failed`

Add one line naming any hard-coded value or duplication you left for the refactor. If only this phase was
asked for, stop here.
