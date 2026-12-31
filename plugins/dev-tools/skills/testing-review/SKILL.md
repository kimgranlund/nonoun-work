---
name: testing-review
description: "Review which types, lint and tests earn their cost. Use for \"excessive testing\", \"our tests take too long\". NOT for flaky tests (flaky-gates), one weak check (sdlc:checks-that-bite)."
---

# testing-review

Read all checks of a project together (types, compiler options, lint, tests, build and release checks) and report how feedback gets faster without losing protection. The result is one report with proven or clearly unproven advice, not a list of tests to delete.

The request this skill was made for: "Review our codebase from a Typescript, Linters, Unit Testing perspective. Where could we improve so we don't need so much testing and verification, and where do we have excessive unit testing workflows that can be reconciled and simplified?"

## Rules

- **The review only reads.** It changes no code, test, setting or CI file. The report is the only file you write, at the place the user names or outside the repository. Plant mistakes only in a copy outside the repository. Carry out advice only when the user asks for it afterwards.
- **Run a check only when the run changes nothing.** First read what the command does. Ask before a run that rewrites files (auto-fix, snapshot update, code generation, install), needs a service, a network write or a paid call, or keeps the machine busy for long. A run that is known to rewrite only files inside its own folder may run unasked in a copy outside the repository. If you cannot tell, ask.
- **Write "Unknown" where you have no source.** A guess in the table looks like a measurement.
- **A number from another project is an example.** The ones here say "one project" and promise nothing for this one.

## The six steps

Keep this order. The first two often change what the others are about. Fill in the [report form](templates/report.md) as you go.

### 1. Why is it red?

Did the check fail? In one project 22 of 51 runs looked red while waiting for someone or after a newer push took over. Check CI and landing records, including pending and cancelled runs. Count each run once by its latest evidence. A gate awaiting a person is waiting. A run replaced by a newer push is overtaken. A cancellation alone proves neither. Count only actual failures as failed.

Give the counts for the period you read. Sort the last 20 failed runs, or all if fewer, by cause:

| Cause | Example | What helps |
|---|---|---|
| Defect | the change was wrong | the check did its work; note it as the check's last finding |
| Process | a missing approval, label or changelog entry | fix the process; no test change makes this faster |
| Flaky | red, then green on the same commit | the skill `flaky-gates` if it is installed; without it, list the test and leave its cause open |
| Environment | other tool version, missing file, full disk | make the local and the CI run alike |

In one project at least 65 of 72 failed runs lacked an approval label. Faster tests would have changed nothing there.

If only green runs are recorded, say so. Then the causes of red are not known, and that is a finding of its own.

### 2. List the checks with their cost

One row per check in the form. A check is a command that somebody or something starts. When one command starts many jobs, give each job that takes a large part of the time its own row, put the rest in one row, and say how many it holds. Start from the commands that really run: CI files, package scripts, hooks, and the release and landing steps. Follow each command down to what it starts, because that shows which checks run inside others.

- "Files it looks at" comes from the tool's own output or its file list, not from its name or its setting.
- A time needs its date and the machine load. A time taken on a busy machine is not comparable with a quiet one. A saved record often has neither: use the file's date, say so, and write "Unknown" for the load. When jobs run side by side, the sum of their times is the work and the time from start to end is the wait. Name which one you give.
- "Last real finding" is a mistake in the product that the check stopped, with a commit, issue or run as source. A check without one is not useless. It is a question for step 5.

### 3. Find repeated work

Read [repeated work](references/repeated-work.md). Look for four things: setup that many tests repeat, a suite that could run only when its inputs change, a snapshot that records the wrong thing, and a failure that forces a larger rerun than needed.

If the project already picks suites by change, read [the selection](references/selection.md) and compare the exact set of suites it should pick with the one it picks. One right suite in the answer does not show that none is missing.

Repeated setup is not the same as repeated checks. Sharing setup keeps every check. Calling two tests the same needs evidence for their entry point, input and failure.

### 4. Find what no check looks at

Read [gaps](references/gaps.md). Start from mistakes that got through. Even with none on record, trace outside dependencies and what self-tests run. Types, compiler options and lint are one answer among others.

### 5. Recommend by value

Read [recommendations and proof](references/proof.md). Order the entries by what they are worth: time saved per change times how often it runs, or the harm of the gap they close, against the work and the risk. Each entry names the failure, the check that stays, and a proof both ways. Advice without its proof is marked "not proven yet".

### 6. Say what must stay, and why

Name the checks that look expensive or doubled and should stay, each with the failure only it catches. Always look for these:

- tests that plant a mistake to see whether a check notices it;
- a second run in another environment, such as CI on a clean machine;
- the full run before a release, when faster runs leave checks out;
- a review by somebody who did not write the change. In one project a fresh reviewer found a blocker in each of three changes that passed their own tests.

## Finish

Read the report once as somebody who wants to refute it: does every number have a source, does every entry have its three parts, is every unproven one marked? Then give the user the path, the first recommendation, and the most important "Unknown".

Leave to others: a test that fails now and then (`flaky-gates`), and making one single check able to fail (`sdlc:checks-that-bite`). If they are not installed, name the test or the check in the report and stop there.
