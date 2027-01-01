# Testing review: <project>, <date>

Commit: <sha>. Read: <folders, CI files, run records>. Commands run: <each with its result, or "none">. Not read: <what, and why>.

## Summary

<Three sentences at most: the largest saving, the largest gap, and what is not proven yet.>

## 1. Why it was red

Source: <where the runs come from>, <first date> to <last date>, <m> runs. Give each count from the history or write "Unknown".

| Outcome | Count | Run and evidence |
|---|---|---|
| waiting | | |
| overtaken | | |
| failed | | |
| passed | | |
| Unknown or other | | |

Causes of the <n> failed runs examined

| Cause | Runs | Example with source |
|---|---|---|
| Defect | | |
| Process | | |
| Flaky | | |
| Environment | | |
| Unknown | | |

## 2. The checks and their cost

One row per check. "Unknown" is a valid value. A guess is not. Say for each time whether it is the wait from start to end or the sum of jobs that ran side by side.

| Check and command | Protects against | Files it really looks at, and how you know | Time, date, machine load | Runs per change | Also run by | Last real finding, with source |
|---|---|---|---|---|---|---|
| | | | | | | |

## 3. Repeated work

| What repeats | Setup or check | Evidence | Option |
|---|---|---|---|
| | | | |

Selection by change, if the project has one (sets of suites, "Unknown" where a step did not run):

| Input and case | Expected, and who reads it | Selected | Listed | Executed | Missed | Extra |
|---|---|---|---|---|---|---|
| | | | | | | |

Test files in no suite, in too many or in the wrong one: <list, or "none">. Smoke tests against the project's rule: <result, or "no written rule">.

## 4. What no check looks at

| Mistake that got through, with source | Why no check saw it | Cheapest place that would |
|---|---|---|
| | | |

| Test | Product call and assertion | Planted fault or unanswered question | Which tests failed and why | Restored result |
|---|---|---|---|---|
| | | | | |

For each check and self-test, include the evidence or write "Unknown".

| Check | Required outside the repository | Which check fails without it, and how you know |
|---|---|---|
| | | |

| Self-test | What it starts and verifies | Input source | Real records, expected and actual result |
|---|---|---|---|
| | | | |

Tests that no command starts: <number, how long they take, green or red, or "none">.

## 5. Recommendations, by value

### 1. <what to do>

- Option: <run on input changes, merge, share setup, shorten a wait, move, add or remove>
- Failure: <what goes wrong for a user or the project>
- Check that stays: <command>
- Saves or closes: <number with its source, or "Unknown">
- Work and risk: <in one sentence>
- Needs first: <another entry, or "nothing">
- Proof in a copy: <proposal tried, baseline, planted mistake, command, result and restored result>
- Proof, everyday change: <change, command, result>
- State: <proven on <date>, or not proven yet>

## 6. What must stay

| Check | Why it looks superfluous | The failure only it catches |
|---|---|---|
| | | |

## Not known

- <each open question, and who or what could answer it>
