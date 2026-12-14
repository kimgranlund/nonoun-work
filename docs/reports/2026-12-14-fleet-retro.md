# Fleet retro 2026-12-14

The detect rules found nothing in this repo's last two days: 28 runs, $43.43, no interruption and no limit hit. One interview finding is actionable: `steps.py lane` run in the main checkout before a lane opens leaves an untracked `skips.md` there after close (row 4, 7 of 10).

Repos, this Mac (20 cores, load 2.78): nonoun-work: runs: 28 deduped, $43.43, 0 interrupted, 0 limit markers, interview: answered by this repo's factory session, which also runs the retro. Plugin: 1.6.11 at `plugins/sdlc` in this checkout (installed 1.6.4), Claude Code 2.1.339. Window: 2026-12-13, open. Work folder: `.sdlc/runtime/tasks/fleet-retro-2026-12-14/` (`nonoun-work.json`, `findings.jsonl` with 0 lines, `nonoun-work-interview.md`).

## Cross-repo table
| Repo | Runs | Spend | Plan-review share | Interrupted + limit | Findings |
|---|---|---|---|---|---|
| nonoun-work | 28 (11 solo, 13 verifier, 2 builder, 1 planner, 1 plan-reviewer) | $43.43 (verifier $14.88, solo $13.14, builder $7.11, plan-reviewer $5.14, planner $3.16) | 0.19 | 0 + 0 | 0 detect, 6 interview |

## Findings
| # | Repo | Symptom | Evidence | Mechanism | Cost | [V] or [U] | Check | Prevention |
|---|---|---|---|---|---|---|---|---|
| 1 | nonoun-work | Docs claimed cloud threads can write issue-store tickets from 1.0.40 to 1.0.44 | `gh issue view 129`; `python3 plugins/sdlc/scripts/ticket_issues.py selftest` (case cloud-refuse) | the fake gh in `plugins/sdlc/scripts/ticket_issues.py` modeled the cloud proxy as GraphQL-only; no live cloud run before the docs said "works in a cloud thread" | $2.37 (T-1013 solo, dispatch record) | [V] | not actionable: G2 (fixed by T-1013, c434c342f) (sampled, holds) | fixed by T-1013; keep |
| 2 | nonoun-work | 3 of 13 verifier attempts ran past the 10-minute L1 budget | `nonoun-work.json :: attempts.over_budget.count` | the L1 verifier budget does not count a criterion's own `check.sh --changed` run (384 s in the T-1013 verifier result); the other two attempts' check time is unchecked | 11.0 min over budget (11.4, 18.8, 10.8 against 10 each) | [U] | not actionable: score 6 | the budget per level adds the runtime of the checks the criteria name (from `.sdlc/runtime/check-last.json`), so `attempts.over_budget.count` reads 0 for these three |
| 3 | nonoun-work | `lanes.py finish` stopped T-1012 at land on the scope gate | `git show --stat 00abffa18` | the handoff named the root `AGENTS.md` with no `- Scope:` line; `plugins/sdlc/scripts/steps.py lint` and `tickets.py push` do not warn at filing, only `lanes.py finish` checks | one finish rerun, unmeasured | [V] | not actionable: score 5 | `steps.py lint` warns when a handoff names a host root file (AGENTS.md, README.md, a marketplace file) and has no `- Scope:` line; a selftest case |
| 4 | nonoun-work | An untracked `skips.md` stayed in the main checkout after T-1013 and T-1014 closed | `plugins/sdlc/scripts/steps.py:288` (`lane` appends to `<task dir>/skips.md`, the lane twin only once a lane owns it, T-0787); `git ls-files docs/work/.1014-app-as-cli-skill` lists only `handoff.md` | the factory runs `steps.py lane <task dir>` in main before the lane opens; close renames the tracked folder to `.1014-...` and leaves the untracked copy behind | 2 manual cleanups, unmeasured | [V] | pass, 7 of 10 | `lanes.py open` moves an untracked main-checkout `skips.md` into the lane it opens; a selftest case asserts a clean main tree after finish |
| 5 | nonoun-work | T-1012's first build stripped the root rules and used the one replan | `git show --stat 1ac919468` | the handoff set a 60-line target reachable only by moving the shared invariants: task text | one replan, unmeasured | [V] | not actionable: G4 (task text) | none (task text) |
| 6 | nonoun-work | The issue store ran 9 tickets end to end with no hand edit of an issue | `nonoun-work.json :: ci.runs` (7 release runs, 0 failed); issues #122 to #130 closed by `lanes.py finish` | `plugins/sdlc/scripts/ticket_issues.py` create, claim and close through REST | unmeasured | [V] | not actionable: G5 (keep row) | keep |

## Not actionable
- Row 1: G2, fixed by T-1013 (c434c342f) inside the window.
- Row 2: score 6 (11 minutes over budget is under the cost bar; the mechanism is [U] for two of three attempts).
- Row 3: score 5 (one occurrence, cost unmeasured).
- Row 5: G4, task text.
- Row 6: G5, a keep row with no failing check.

## Verification
One L1 verifier (`.sdlc/runtime/tasks/fleet-retro-2026-12-14/verify/verifier-L1.md`): sampled row 1 holds (`case cloud-refuse ok`); the planted control (`attempts.over_budget.count` claimed as 5) failed as intended, reading 3. Of 6 rows (5 [V], 1 [U]), 1 sampled, 0 downgraded, 1 passed the rubric.
