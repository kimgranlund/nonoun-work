---
id: T-1101
issue: 276
title: "context-system: validate local Markdown and HTML fragments"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1100]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1101-t1101
worktree: ../nonoun-work.worktrees/T-1101-t1101
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`check_links.py` can validate fragments in local Markdown and HTML links offline, so a renamed section id fails instead of passing (#267).

## Context
- Source: issue #267 (P1). `references/routing/evaluation.md` already describes complete fragment checks.
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/context/AGENTS.md` before editing. `context-system` is synced from a MacBook source: name each local change in its row there ("keep on the next sync"), as T-0954 and T-0996 did.
- Examples and fixtures are synthetic. Name no real product, person or private project.
- Target: `plugins/context/skills/context-system/scripts/check_links.py` and its tests. Runs after T-1100, which changes the same script.

## Do
- Add optional fragment validation: same-page links, relative paths with queries, percent-encoded fragments, explicit HTML ids, Markdown headings with duplicate text (document the slug rules used). Flag duplicate HTML ids. Report the referring file, line, target path and fragment.
- Mark dynamic or unsupported targets apart from verified static ones, with a way to point to a runtime check; never run page scripts. Keep literal examples inert.

## Acceptance criteria
- A test fails a renamed static id by changing only the target id, flags a duplicate HTML id, and keeps valid links and literal examples green.
- `(cd plugins/context/skills/context-system && python3 -B -m unittest discover -s tests)` passes.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 93015e05a2ac
- Changed: see commits
- Commits: 462cc95 T-1101: context-system validates local Markdown and HTML fragments; cb6c572 T-1101: record lane T-1101-t1101
- Check: 1 A test fails a renamed static id by changing only the target id, flags a duplicate HTML id, keeps...: pass
- Check: 2 `(cd plugins/context/skills/context-system && python3 -B -m unittest discover -s tests)` passes: pass
- Check: 3 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: note: redck.py deviations printed no process deviation: lines, so no... -> notes.md
