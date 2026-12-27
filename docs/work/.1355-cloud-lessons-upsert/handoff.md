---
id: T-1355
issue: 734
title: "dev-tools: claude-code-projects gains six lessons from real cloud sessions"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1355-t1355
worktree: ../nonoun-work.wt/T-1355-t1355
---

## Goal
A reader who prepares a project for cloud sessions finds the six failures that were seen in real sessions on 13 and 14 December 2026, each with its cause and fix.

## Intent
- Do: add the six entries to `references/gotchas.md`, and one line each in `SKILL.md` where a check before the first session belongs.
- Non-goals: a new script; changes to the templates; the older text of the maintainer's own copy, which is behind ours in every other place.
- Done when: the criteria below hold.

## Context
The maintainer's own copy of this skill was compared with ours on 2026-12-27, line by line. Only these entries never reached this repository. All six are marked as observed there:

1. Time limits tuned on a fast laptop fail on 4 cores. A browser suite with a limit of 300 s timed out in every engine. Fix: limit the time without progress, for example max(20 s, 5 times the longest gap), scaled by `os.availableParallelism()`, which sees a container's share while `os.cpus()` reports the host. Prove it in Docker with `--cpus=4` and the pinned browser image.
2. Browser tests that assume macOS. About eleven failed on Linux: font sizes and line breaks, scrollbars that lie over the content, Control and click as a context menu, resizing and Undo in a text area, locale data. Fix: measure instead of fixed widths, branch on the platform only where its behaviour is the point, and name every remaining skip with its cause.
3. A gate that refuses every line with a skip. A stated skip on Linux then blocks every batch, and the counts per engine drift apart. Fix: accept a skip that names its decision, and count skips when engines are compared.
4. Test fixtures inherit the environment of the session. A fixture started with `process.env` carried `CLAUDE_CODE_REMOTE=true`, so a test of local behaviour ran the cloud branch. Fix: remove that variable and similar ones from the environment of fixtures.
5. A `deny` rule on `git push` in the project also stops the session from pushing its own `claude/...` branch, because `deny` rules hold in cloud sessions and `allow` rules do not. Fix: deny only what stays with the user (tags, force, `--no-verify`, `npm publish`), and check that the stated rules match the file.
6. The proxy refuses to push a tag. Fix: the session commits a record that names the commit, and a GitHub workflow on a push to main sets the tag and refuses it on any other commit.

## Acceptance criteria
- [ ] 1. `references/gotchas.md` holds all six, in the form of its other entries (symptom, cause, fix, how it is known with the date), 1 to 4 under "Running work" and 5 and 6 under "Landing work".
- [ ] 2. An entry that is in the file already is joined with the new one, not repeated. Every entry that was there before is still there.
- [ ] 3. The advice does not contradict `SKILL.md` or the templates: `templates/settings.json` and the section for `AGENTS.md` do not deny every `git push`. If one does, it is changed, and the report says so.
- [ ] 4. `SKILL.md` names the two checks before the first session: the full check has run on Linux with 4 cores, and the `deny` rules leave the session's own branch free. It stays below its size limit.
- [ ] 5. `python3 plugins/dev-tools/skills/claude-code-projects/scripts/test_templates.py`, `python3 scripts/check-packaging.py` and `python3 plugins/sdlc/scripts/docs_check.py` pass.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/dev-tools/skills/claude-code-projects/**`
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`

## Outcome

2026-12-27 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L2 (opus) · base: 0e9d489776db
- Changed: see commits
- Commits: bec860e T-1355: claude-code-projects gains six lessons from real cloud sessions; d11b3e6 T-1355: record lane T-1355-t1355
- Check: 1 `references/gotchas.md` holds all six, in the form of its other entries, 1 to 4 under "Running wo...: pass
- Check: 2 An entry already in the file is joined, not repeated, and every earlier entry is still there: pass
- Check: 3 The advice does not contradict `SKILL.md` or the templates, and neither template denies every `gi...: pass
- Check: 4 `SKILL.md` names the two checks before the first session and stays below its size limit: pass
- Check: 5 `test_templates.py`, `check-packaging.py` and `docs_check.py` pass: pass
- Follow-up: note: plugins/dev-tools/skills/claude-code-projects/references/gotchas.md... -> notes.md
- Follow-up: note: plugins/dev-tools/skills/claude-code-projects/SKILL.md:72 a wrong... -> notes.md
- Follow-up: note: the Docker --cpus=4 advice was not run by the builder or by this... -> notes.md
