# Recommendations and proof

For step 5. Contents: [Options](#options) · [What each entry names](#what-each-entry-names) · [Proof both ways](#proof-both-ways) · [Accepted exceptions](#accepted-exceptions)

## Options

| Option | Use it when | Main risk |
|---|---|---|
| Run only when its inputs change | the suite is slow and most changes do not touch what it reads | a forgotten input; see [repeated work](repeated-work.md#run-only-when-its-inputs-change) |
| Merge, or share the setup | the same setup is paid many times | tests that influence each other |
| Move | the same mistake can be seen earlier or cheaper | the cheaper place sees less |
| Add | a kind of mistake got through | a rule that everyday changes trip over |
| Remove | another check catches every mistake this one catches | the last check for that mistake is gone |

For a slow test, separate setup, waits and assertions. Try shortening a needless wait while keeping the check. Cost alone never justifies removal.

## What each entry names

1. **The failure** it is about, in words a user of the product understands. "Coverage is low" is not a failure.
2. **The check that stays** and would notice it, with its command.
3. **The proof both ways**, and whether it was done.
4. What it saves or closes, with the source of the number.
5. The work and the risk, and the entry that has to come first, if there is one.

## Proof both ways

In a copy outside the repository, verify a green baseline. Try the proposal (including any removal) there before testing the remaining check. Compare timings under similar load before claiming savings.

- **A planted mistake turns the remaining check red.** Plant the failure from point 1, not an easier one. Read the output: red for this reason, not for a missing file.
- **A harmless everyday change passes.** Restore the fault first and confirm green. Try a change from history or describe a realistic example if history is missing.

Take the mistake out again and see green, so that the red came from it. Red in both runs says that the check or its command is broken, not that it found the mistake. When only the everyday change is red, read why. The check may be too strict, or a limit may be almost used up. Both belong in the report.

Write one of these next to each entry:

- **proven**, with both commands, their results and the date;
- **not proven yet**, with the two changes that would prove it. Say this also in the summary. It is advice, not a finding.

Half a proof is "not proven yet".

## Accepted exceptions

An ignore entry, a suppressed rule, an allowed failure or a skipped folder is a check that was switched off on purpose. Ask what else the same entry lets through. An entry for one known case that names a whole folder or rule hides the next mistake too. Recommend the narrowest entry that still covers the case, and prove it both ways: the accepted case passes, and a second, different mistake in the same place is red.
