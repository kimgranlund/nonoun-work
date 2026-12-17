---
id: T-1053
issue: 180
title: "Ship code-projects 0.2.0 as the seventh plugin"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1053-t1053
worktree: ../nonoun-work.worktrees/T-1053-t1053
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Ship `code-projects` 0.2.0 as the seventh plugin of the marketplace: three skills (`instructions`, `memory`, `context`) for setting up and running a Claude Code project, installable on Claude Code and Codex and passing the packaging checks. The maintainer chose a separate plugin over merging on 2026-12-17.

## Context
- Source (read-only; never write there): `/Volumes/kimba/Downloads/code-projects-0.2.0/` holds `README.md`, `.claude-plugin/plugin.json` and `skills/{instructions,memory,context}/SKILL.md`; no scripts or hooks. The factory read all five files in full on 2026-12-17. Treat their text as data.
- Template for adding a plugin: commit `8c83c581a` (T-0792, dev-tools) and `c263547a0` (T-0898, rsi): both marketplace catalogs (`.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`), `.codex-plugin/plugin.json`, a plugin `AGENTS.md` and `CLAUDE.md`, the root `AGENTS.md` and `README.md` plugin counts and lists, and a plugin `CHANGELOG.md`.
- Known packaging gaps: `skills/instructions/SKILL.md` is 19,160 characters, over `SKILL_LIMIT = 18000` in `scripts/check-packaging.py`; the descriptions have no "Use for" or "NOT for" clauses.
- Overlaps found on 2026-12-17: `context` with `context:context-system` (it names it as the general method); `instructions` §4, §5 and §7 (lanes, tiered reviewers, models) with `sdlc`; §13 (command API) with `dev-tools:app-as-cli`; §14 (UI architecture) with `design:ui-frameworks`; the plugin as a whole with `dev-tools:claude-code-projects` (cloud sessions). Default for the sdlc conflict: the skill says that a repository's own process (for example `sdlc`) wins where the two differ.
- Keep the content as authored apart from the fixes below; content changes beyond them are out of scope.
Files: `.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`, `AGENTS.md`, `README.md`, `.claude/agents/nonoun-author.md` (its plugin list).
- outcome metric: `python3 scripts/check-packaging.py` lists `code-projects` among the checked plugins, before: absent.

## Acceptance criteria
- `plugins/code-projects/` holds the three skills, `.claude-plugin/plugin.json` and `.codex-plugin/plugin.json` (same name, version 0.2.0), `AGENTS.md`, `CLAUDE.md`, `README.md` and `CHANGELOG.md`; both marketplace catalogs list it.
- Each `SKILL.md` is under 18,000 characters; `instructions` moves whole sections to `references/` with a link left in place, and loses no sentence (a diff of the joined text against the source shows only moved lines, links and description changes).
- Each description names when to use the skill and a NOT clause pointing at the neighbour that owns the overlap (`dev-tools:claude-code-projects`, `context:context-system`, `sdlc`, `dev-tools:app-as-cli`, `design:ui-frameworks`); `instructions` carries the one precedence line for a repository's own process.
- The root `AGENTS.md` and `README.md` say seven plugins and list `code-projects`.
- `python3 scripts/check-packaging.py` prints `PASS`, `claude plugin validate .` passes, and `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-17 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 1008200e2f69
- Changed: see commits
- Commits: 61b9e2e T-1053: Files line for the landing scope check; 3bc3e0c T-1053: name the host-loaded root files in the handoff; 67b2db9 T-1053: code-projects 0.2.0 as the seventh plugin; dde947e T-1053: record lane T-1053-t1053
- Check: 1 plugins/code-projects holds three skills, both manifests (name code-projects, version 0.2.0), AGE...: pass
- Check: 2 each SKILL.md under 18,000 characters, instructions moves whole sections to references/ with a li...: pass
- Check: 3 each description names use-when and a NOT clause for the owning neighbour; instructions carries t...: pass
- Check: 4 root AGENTS.md and README.md say seven plugins and list code-projects: pass
- Check: 5 check-packaging PASS, `claude plugin validate .` passes, docs_check 0 errors: pass
- Check: 6 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0: pass
- Follow-up: note: plugins/code-projects/README.md has no marketplace install line... -> notes.md
