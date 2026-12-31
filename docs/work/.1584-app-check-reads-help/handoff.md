---
id: T-1584
issue: 1163
title: "dev-tools: the check of app-as-cli tries the help of a command line"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A command line that an agent cannot learn from its own help is found by the check.

## Intent
- Do: Let `scripts/check_app.py` test `--help` of the command line, as point 2 of issue #1138 proposes.
- Non-goals: Installing packages, using the network, running any other command of the app, judging the wording of a help text.
- Done when: the criteria below hold.

## Context
In a trial the agent installed a public command line and used it from its help and its error texts alone. The check already runs without changing the app it looks at, and has to stay that way.

## Acceptance criteria
- [ ] 1. The check runs the command line once with `--help` in an empty temporary folder with a time limit, and only when the person names the command. Without it, the result says that this part did not run.
- [ ] 2. A finding is given for an exit status other than 0, an empty help, a help only on the error output, and a command of the registry that the help does not name.
- [ ] 3. A help that waits for input, never ends or writes a file is stopped or reported, and the check itself still ends with its usual status.
- [ ] 4. The check starts the named command without a shell, and an argument with a space or a semicolon stays one argument.
- [ ] 5. `references/checker.md` describes the option with one example that was run, and says that the named command is executed.
- [ ] 6. Each case is in the skill's tests and is red without its rule. The present tests are unchanged and green on Python 3.9.

## Constraints
- Files: `plugins/dev-tools/skills/app-as-cli/scripts/**`, `plugins/dev-tools/skills/app-as-cli/references/checker.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L1 · verdict: closed by reason (T-1584: Read in full. The command runs only when a person names it, without a shell, and the guide says that the folder is no sandbox. Tried on Linux and in our tests on a Mac. Commit 5ed72ceea77e4d408147e93e4473cb9e49a5a07c is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
