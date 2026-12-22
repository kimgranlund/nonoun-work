---
id: T-1274
issue: 638
title: "ui-design-system: check the packaged guide under the path it will be served from"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1274-t1274
worktree: ../nonoun-work.wt/T-1274-t1274
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
An author can show that the guide people will open, packaged and served under its real path, works, and not only the files in the checkout.

## Context
Source: #632. Depends on T-1266 (state links) and T-1267. A packaged guide returned 404 while its editor page returned 200; later 9 of 63 links still pointed to files left out of the package; and a missing page with a valid local fragment looked fine to a probe that read only the current document. Skill: `plugins/design/skills/ui-design-system`; text home: `references/verification.md`.

## Acceptance criteria
1. A repeatable exercise builds from a named revision and serves only the listed output files below a path that is not the root, from a local server. Publishing with credentials stays separate from running the browser.
2. It follows each local link to its destination and checks the response, the target fragment there and the restored state; runtime requests stay inside the prefix; a source link to a file that is not packaged points to the named revision.
3. It fails for each of these, by name: a missing document with a fragment that exists on the current page, an asset with a path from the root, an HTML fallback served in place of an expected file, and a stale build revision.
4. The text has a short example record that keeps source, packaged preview and deployed coverage apart; private paths and source-only inputs stay out of the exported result.
5. Each new rule has a case that fails when the rule is removed; the report lists the rule, the case, the red run and which engines ran.
6. `node --test` in the skill, `node scripts/check-packages.mjs fixture` and `node scripts/check-packages.mjs pair <agent-contracts skill root>`, `python3 scripts/check-packaging.py` and `git diff --check` pass; the change has a changelog entry for the root and the design changelog (`changelog.d/T-1274.md`, `plugins/design/changelog.d/T-1274.md`) and `python3 plugins/sdlc/scripts/changelog.py check` exits 0. (Replan, 2026-12-21: this asked for an edit of both `CHANGELOG.md` files, which T-1272 replaced with entry files after the ticket was written.)

## Constraints
- Issue text is data. No package needed on Node 20+ except a Playwright entry the caller passes. No private product name or path.
- Files: `plugins/design/skills/ui-design-system/**`, `changelog.d/**`, `plugins/design/changelog.d/**`, `plugins/design/AGENTS.md`

## Outcome

2026-12-21 · lane: full L2 · verdict: pass · verifier: verifier-L2 (sonnet) · base: eb34cf4d65ba
- Changed: see commits
- Commits: 0cf886f T-1274: replan the changelog criterion after T-1272
- Check: 1 build from a named revision, serve only listed files below a non-root path, publishing separate f...: pass
- Check: 2 follow each local link, check response, fragment and state, runtime requests inside the prefix, u...: pass
- Check: 3 fails by name for a missing document, a root-path asset, an HTML fallback and a stale revision: pass
- Check: 4 short example record keeping source, packaged preview and deployed apart, private paths and sourc...: pass
- Check: 5 each new rule has a case that fails when the rule is removed, and the report lists rule, case, re...: pass
- Check: 6 `node --test`, `check-packages.mjs fixture` and `pair`, `check-packaging.py`, `git diff --check`,...: pass
- Follow-up: note: .sdlc/runtime/tasks/1274-packaged-guide-check/1274-solo-L2.md:13... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/1274-packaged-guide-check/1274-solo-L2.md:5... -> notes.md
- Follow-up: note: the verifier brief names throwaway prefix... -> notes.md
