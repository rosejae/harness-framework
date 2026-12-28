# Red — write the failing tests

Prove that the behaviour is missing before you build it. A test never seen failing may be testing nothing.

## Steps

1. Go down the behaviour list and write one test per behaviour, in the test file that already covers the
   module, or in a new sibling that follows the naming around it.
   - Name the test after the behaviour (`prints a negative zero as 0`), not after the function.
   - Assert so that the failure message alone says what is wrong.
   - Call domain logic as a pure function, and build fixtures inside the test.
   - For a bug, the test reproduces the reported symptom.
2. Run the new tests in a command of their own, and read the failures before any fix is written. Chained to the
   edit that passes them, the failure scrolls by unread and proves nothing.
   - A test that passes at once asks for nothing new. Sharpen it until it fails, or drop it and say the
     behaviour already exists.
   - The reason must be a failed assertion or the missing function or module. A typo, a bad import path or a
     broken fixture is not red: fix the test and run it again.
3. Keep one representative failing line for the report.

## Do not

- Write or edit implementation code, not even a stub to make an import resolve. The missing module is a
  valid red.
- Write a test for a behaviour that is not on the list.

## Done

`RED confirmed: <N> failing tests in <file> — "<failing line>"`

If only this phase was asked for, stop here.
