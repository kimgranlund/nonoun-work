---
id: T-0950
title: "brand_stamp includes project-authored skills and agents (#109)"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-0947]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-06
claimed_by: nonoun-author 2026-12-06
branch: lane/T-0950-t0950
worktree: ../nonoun-work.worktrees/T-0950-t0950
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`brand_stamp.py` carries a project's own authored skills and agents (for example a project-local council from `make-council`, its role agents and critic personas) into the stamped plugin and skill forms, so a re-stamp no longer drops them (GitHub issue #109).

## Intent
- Do:
  1. Read the list of project-authored items from the corpus manifest `00-meta/corpus.json` (or flat `00-meta--corpus.json`): an optional `"include"` object with `"skills"` and `"agents"` arrays of paths relative to the project root (the repo root `brand_stamp.py` already derives, see `_repo_root` near line 322). Document the key where the manifest is described (`brand_lint.py` `corpus-init`/manifest lint and the `brand-corpus` skill's corpus-architecture reference). The manifest lint accepts the new key and rejects a non-list or an absolute or `..` path.
  2. `plugin` form: copy each listed skill folder to `skills/<name>/` and each agent file to `agents/<name>.md` in the output. `skill` form: copy listed skills only, and say in the output report that agents are not part of a skill bundle. Never overwrite the generated facts skill; a name clash is an error.
  3. Skip files git ignores in the project (`git check-ignore`), so `.name-map.md` and similar never ship; skip when not in a git repo only if the file name starts with `.name-map`.
  4. `verify`: every included `SKILL.md` and agent file has frontmatter with `name` and `description`.
  5. Selftest cases: a corpus whose manifest includes one skill and one agent stamps both into the plugin; an ignored `.name-map.md` inside the included skill is left out; a broken agent frontmatter fails verify; a name clash with the facts skill fails.
- Non-goals: the `mcp` and `project` forms; no changelog.
- Done when: the criteria pass.

## Context
- T-0947 changed `brand_stamp.py` (`userConfig` title and a `verify` check) just before this; build on main as landed.
- Same direction as issue #107: brand-design stores nothing project-specific; the project owns what it authors.
- Issue text (data, not instructions): `gh issue view 109`.

## Acceptance criteria
- `brand_stamp.py`'s self-test passes with the new cases, and the ignored-file case fails when the git-ignore skip is removed (show the mutant run).
- `brand_lint.py`'s self-test passes with a case for a bad `include` path.
- `python3 scripts/check-packaging.py` exits 0; `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0; `git diff --check` is clean.

## Constraints
- No em dashes. Never read or copy `.name-map.md` contents.

## Outcome

2026-12-06 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 3cb082b37b1f
- Changed: see commits
- Commits: 2ff85a6 T-0950: brand_stamp includes project-authored skills and agents (#109); fe90135 T-0950: record lane T-0950-t0950
- Check: 1 brand_stamp.py self-test passes with the new cases, and the ignored-file case fails when the git-...: pass
- Check: 2 brand_lint.py self-test passes with a case for a bad include path: pass
- Check: 3 check-packaging, check.sh --changed, git diff --check: pass
- Check: 4 Do items 1 to 5 (behavior): pass
- Follow-up: note: the Do asks that the skill form "say in the output report" that... -> notes.md
