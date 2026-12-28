# Repeated work

For step 3. Contents: [Setup or check](#setup-or-check) · [Are two tests the same](#are-two-tests-the-same) · [Run only when its inputs change](#run-only-when-its-inputs-change) · [Snapshots](#snapshots) · [Smallest safe rerun](#smallest-safe-rerun)

## Setup or check

Ask what is repeated:

- **Setup**: every test starts a browser, builds the project, makes a repository or fills a store. Share it, and every check stays. Look here first, because the risk is small. In one project nine export calls became one. In another, shared browser processes brought a stage from 386 s to between 173 and 197 s.
- **Checks**: two tests judge the same thing. Go to the next section before you say so.

Shared setup has one risk: a test that changes what it shares makes the next one pass or fail for the wrong reason. Name what is shared, who may write to it, and how it is reset. As proof, run the tests in another order and one of them alone.

The same suite in several places (on the machine, before the merge, on the main branch) is a question, not a fault. Ask what each run sees that the others do not. One project keeps three runs: each is short, and the last uses the main branch's own copy.

## Are two tests the same

Similar names, similar code or the same covered lines do not show it. Write down for each test:

| | Test A | Test B |
|---|---|---|
| Entry point: what the user or caller starts | | |
| Input, with its edge | | |
| Failure: what is broken when it is red | | |

A difference in one row means they protect different things. In the projects that answered our questions, tests that looked alike covered another entry point, another input or a wrong download target.

If all three rows match, plant two separate mistakes in a copy, each aimed at one of the tests, and write down which test turns red for which:

| | Test A | Test B |
|---|---|---|
| Mistake 1, aimed at A | red | ? |
| Mistake 2, aimed at B | ? | red |

Only a test that is red for every mistake the other one catches can replace it. One mistake is not enough: it shows that both notice something, not that they notice the same things.

## Run only when its inputs change

This is an option beside remove, merge, move and add, and often the cheapest: the check stays as it is. In one project the normal run went from about 19 to 4 s this way.

1. **List the inputs**: the code under test, the tests, their data, shared helpers, settings, the lock file, the tool version, and the script that holds the condition. A suite that also depends on the date or a network service needs a scheduled run as well.
2. **Compare commits, not files on disk.** An earlier step can rewrite a file, such as a date in a build output. In one project that made the condition true almost always. Compare with the last commit on which the suite passed or with the merge base, not with the previous commit.
3. **Run when it cannot tell**: no base, a shallow clone, a changed file that no suite claims, an error in the condition.
4. **Both sides of a move count.** A file that leaves the inputs changes them as much as one that arrives. A condition that reads a list of changed names needs `git diff --name-only --no-renames`; without the last flag git may show only the new name.
5. **Prove the condition twice**: a change that must start the suite, and one that must not. Do it once per input path, because a misspelt path never starts anything.
6. **Ask a selector that already exists.** Give it one path of every kind the project has, also settings, lists and catalogs at the top. "Nothing to run" is right only when no check reads that path, and one right suite does not show that none is missing: compare with the [exact set](selection.md#expected-suites-first).
7. **Keep a full run**, for example before a release, that ignores the condition.

A condition in shell for one suite. It compares commits, runs on an error and sees both sides of a move. It does not notice a misspelt path or a file that no suite claims:

```sh
needs_run() { # needs_run <base> <head> <path>...   0: run the suite, 1: leave it out
  base=$1 head=$2; shift 2
  git diff --quiet "$base" "$head" -- "$@"
  [ $? -ne 0 ] # 1 is a change, more than 1 is an error: run in both cases
}
```

## Snapshots

A snapshot should change when something is wrong and stay the same otherwise. Count how often it was updated and how often such an update was a real mistake. In one project a snapshot recorded counts where it needed patterns. It changed seven times in a week, and nearly half of its checker worked around the counting. Recommend to record the rule ("every page has a title"), not the state ("41 pages").

## Smallest safe rerun

After a failure, what is the smallest run that shows the fix? Look for a way to run one test, one file, or only what failed. It is safe when the full run still happens once at the end, on the final state of the code.
