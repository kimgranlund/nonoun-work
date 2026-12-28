# Does the selection pick the right suites?

For steps 3 and 4, when a project runs only the suites that a change touches. Contents: [Expected suites first](#expected-suites-first) · [The cases](#the-cases) · [Tracked tests and the listing](#tracked-tests-and-the-listing) · [Smoke tests](#smoke-tests) · [Four sets](#four-sets) · [What to report](#what-to-report)

A selector can know a file and still pick too little. Its answer looks plausible, because one right suite is in it. So compare it with the exact set of suites, not with "something ran". Report what is wrong. How the selector should work is for the project to decide.

## Expected suites first

Write down for each input the exact set of suites that must run, before you ask the selector. Take it from what the suites read: their imports, the files they open, a manifest or catalog they load, the build they use. A set copied from the selector's own rules or from its test cases only shows that the selector agrees with itself.

If you cannot tell who reads a file, break it in a copy, run all suites, and note which turn red. A suite that stays green may still read the file, so this adds consumers and removes none. An import chain is a hint and no proof: it can name suites that never use the file.

Suites that run on every change belong in a list of their own. Then they hide nothing.

Compare both ways, with one suite name per line in each file (bash or zsh):

```sh
comm -23 <(sort -u expected.txt) <(sort -u selected.txt)   # missed: a gap
comm -13 <(sort -u expected.txt) <(sort -u selected.txt)   # extra: an unnecessary run
```

No output from both is the only match. An extra suite is a cost, not a gap, and may be wanted: name the policy that wants it, or list it as repeated work.

## The cases

| Input | Expected | Finds |
|---|---|---|
| Read by several suites | all of them, no other | a rule that stops at the first owner |
| Its neighbor, read by one suite | that one alone | a rule for the whole folder that is too wide |
| Moved from an area of suite A to one of suite B | A and B, not the unrelated suite C | a list of changes that shows only the new path |
| A path no rule knows | what the project's policy says, usually everything | an unknown path that runs nothing |

- Take the shared input and its neighbor from the same folder if you can. Mistakes that got through before are the best inputs: run them against the selector from before the fix too, and see them missed there.
- Always keep a suite C that must stay out. Without it, "everything ran" looks like a pass.
- Write the move twice in a copy: once with `git mv`, once as a deleted file plus a new file that git does not track yet. Both must give the same set.
- Where the project has two modes, such as a quick one and one for landing, write the expected set for each. A mode that runs everything for a moved file on purpose cannot show that C stays out.

## Tracked tests and the listing

Ask the test runner once for a listing that a script can read (for Playwright `npx playwright test --list --reporter=json`), save it, and use that one file for this section and the next. Listing loads the test files and the settings, so read them first. If the runner is not installed, compare the settings with the files by reading, and write that the listing did not run.

Compare the test files in git (`git ls-files`, from the whole repository and not only the test folder) with the files in the listing:

- **Orphaned**: in git, in no suite.
- **Duplicate**: in more suites than the project allows. Ask for the allowed overlaps; the same test in two browsers may be wanted.
- **Wrong owner**: in one suite, but not in the one the project declares for it. Two swapped files leave every count, name and total as it was, so compare pairs of file and suite.

A listing that matches proves that the files are found. It does not prove that the right suite is selected, that a test runs, or that it checks anything.

## Smoke tests

Take the numbers from the project's own rule: which suites need a smoke test, how many, and which are exempt. If there is no written rule, report that and do not invent one.

Count per suite, not in total: one missing here and one too many there add up to the right number. Look for a missing test, a duplicate, and one that is marked as skipped.

A listing shows only a skip that is known when the files load. A skip inside the test, for example one that depends on a variable or a browser, is listed as if it would run. So search the smoke tests for conditions of that kind, note the environment of the listing, and take the real skips from the report of a run.

## Four sets

Keep these apart, and say for each where it comes from:

1. **Expected**: written down from the readers.
2. **Selected**: what the selector prints.
3. **Listed**: what the runner finds for the selected suites.
4. **Executed**: what the report of the run shows as passed or failed. Skipped tests are not in it. A suite with only skipped tests did not run, even when the command ends with 0.

Expected against selected shows a wrong rule. Selected against listed shows a wrong name or an empty suite. Listed against executed shows skips and early ends.

## What to report

Prove a finding on a copy: plant one fault, see the comparison name it, take it out, and see it clean. Give the revision, the command, the expected and the observed set, and what you could not run with the step that would check it. A planted fault shows that the comparison works. Only the project's own files show whether the project has the fault.
