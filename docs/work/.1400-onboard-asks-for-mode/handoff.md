---
id: T-1400
issue: 783
title: "sdlc: onboard asks how you want to work and switches the mode with one command"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-29
branch: lane/T-1400-t1400
worktree: .worktrees/T-1400-t1400
---

## Goal
A person sets up a repository as Live, Hybrid or Factory by answering one question. A script does everything else.

## Intent
- Do: one question, a short preview, one yes, one script run, a clear ending, and one command that switches the mode later.
- Non-goals: a suggested mode and a lighter Live setup (T-1401); changing what the three session agents do; new settings.
- Done when: the criteria below hold.

## Context
The maintainer asked on 2026-12-27 how to improve this experience, approved this ticket, and added: the setup scripts do all the work behind the scenes. Build it after the release 1.0.96.
Tried on 2026-12-27 in empty throwaway repositories:
- `setup --init` without `--mode` declares `sdlc:factory` and nobody is asked.
- The preview (`setup --dry-run --init`) is 284 to 289 lines long.
- In a repository that names `sdlc:hybrid`, `setup --init --mode factory` prints `--mode factory did not apply` and exits 0. To switch, a person edits the settings file, runs setup again and starts a new session. Until then `check` reports the block in `AGENTS.md` as stale.
- The output never says that a new session is needed.
- The root `README.md` names none of the three modes.

## Acceptance criteria
- [ ] 1. `/sdlc:onboard` in a repository without a session agent asks one question with the three modes, each explained in one everyday sentence. A mode given as argument skips the question. No mode is chosen without saying so.
- [ ] 2. The answer and one yes are all a person gives. One script call then does the rest: files, settings block, session agent, the matching text in `AGENTS.md`, and the final check. The skill text names that one call and holds no step that the agent does by hand.
- [ ] 3. The preview fits on one screen: how many files are new and changed, which existing files get an added part, and that existing text stays. `--dry-run` still prints the full text.
- [ ] 4. `/sdlc:onboard mode <live|hybrid|factory>` switches with one script call. It changes the setting and the matching text together, or neither. A test breaks it in the middle and finds the old state. With open tickets or lanes it names them and says what happens to them.
- [ ] 5. A mode that could not be applied is a failure with an exit code other than 0 and the command that helps. A session agent that is not from sdlc is never replaced without a yes.
- [ ] 6. The same works in a terminal without an agent: one small shell script asks the question and calls `onboard.py`. It holds no rules of its own, and a test runs it from start to end.
- [ ] 7. The ending says what was set, where, that a new session is needed, and how to switch later. The first reply of a new session names its mode in one line, once.
- [ ] 8. Under Codex, which has no setting for a session agent, the script says so and what to do instead.
- [ ] 9. The root `README.md` explains the three modes in at most ten lines, with the one command.
- [ ] 10. Tried once in an empty repository, one with its own `AGENTS.md`, and one that already uses another mode. The report shows what a person sees in each.

## Constraints
- `onboard.py` stays the only writer of these files. A repository already set up changes only when a person asks.
- The present commands and flags keep working, `setup --init --mode` included.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/skills/onboard/**`, `plugins/sdlc/scripts/onboard.py`, `plugins/sdlc/scripts/settings_check.py`, `docs/specs/repo-onboarding/design.md`, `plugins/sdlc/scripts/onboard.sh`, `plugins/sdlc/agents/live.md`, `plugins/sdlc/agents/hybrid.md`, `plugins/sdlc/agents/factory.md`, `README.md`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`

## Answers
- answer: 2026-12-29, asked "May I start three short real sessions to check T-1400 (setup asks how you want to work)?", said "Yes, three sessions (Recommended)", for `c8c71b5c7`

## Observed for criterion 7
The factory ran one real session per mode on 2026-12-29, two messages each, with the plugin of lane commit `c8c71b5c7`. The first reply began with `Mode: live. We do the work here together.`, `Mode: hybrid. Small things we do here; big ones run in the background.` and `Mode: factory. Every change gets a ticket; other agents build and check it.`. No second reply repeated it. The output is in `live-sessions.txt` of the artifacts dir. As long as the three lines in `plugins/sdlc/agents/` stay as in that commit, this counts as the evidence; no checker starts a session again.

## Outcome

2026-12-29 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: a0b7554e6106
- Changed: see commits
- Commits: 1f28a20 T-1400: ask again after a mistyped answer, tests set their own host; 391b713 T-1400: onboard asks how you want to work and switches the mode with one command
- Check: 1 one question with three modes, argument skips it, no silent mode: pass
- Check: 2 one answer and one yes, one call does the rest: pass
- Check: 3 short preview, `--dry-run` full text: pass
- Check: 4 one call switches, both or neither, broken in the middle, names open work: pass
- Check: 5 unapplied mode is a failure with the helping command, foreign agent kept: pass
- Check: 6 shell script, no rules of its own, tested end to end: pass
- Check: 7 ending says what, where, new session, how to switch; first reply names its mode once: pass
- Check: 8 Codex says so and what to do: pass
- Check: 9 README explains three modes in at most ten lines with the one command: pass
- Check: 10 tried in three repositories, report shows what a person sees: pass
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: the checks as main has them refuse in 1 of 135 jobs, check.py, with six P-2 lines, because the onboard.py of main cannot know the three names this ticket adds (ask, --preview, --git-init); the same check is green with the file of the lane; settings_check.py changes one line of its selftest environment; onboard.py goes from 451 to 559 cases and loosened.py gives no sign: gate files: plugins/sdlc/scripts/onboard.py, plugins/sdlc/scripts/settings_check.py: main's own checks refused the change
- Follow-up: note: the builder's whole-gate run is red run-selftest, 153 of 154 jobs... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/onboard.py:7241 the full onboard.py selftest... -> notes.md
- Follow-up: note: README.md:35 names the folder of onboard.sh for Claude Code and a... -> notes.md
- Follow-up: note: redck.py deviations printed no process deviation; git diff --check... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/onboard.sh:14 the limit of three answers lives... -> notes.md
