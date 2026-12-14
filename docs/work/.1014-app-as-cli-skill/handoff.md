---
id: T-1014
issue: 130
title: "dev-tools ships the app-as-cli skill"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1014-t1014
worktree: ../nonoun-work.worktrees/T-1014-t1014
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`dev-tools` ships the `app-as-cli` skill (design, retrofit or audit an app so every action is a named command applied as data through one kernel, with GUI, agent, shell, MCP and CI as thin clients), reviewed and adapted so it routes right as a plugin skill.

## Context
- Scope: `plugins/dev-tools/`, `.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`, `README.md`.
- Source: `/Volumes/kimba/.claude/skills/app-as-cli/SKILL.md`, one file, 195 lines, no references or scripts. The source volume is read-only: copy from it, never write to it.
- Maintainer decision 2026-12-14: it ships in `dev-tools`, as `claude-code-projects` did (T-1010).
- Review findings 2026-12-14: the content holds (17 parts in 5 groups, each with a check and a negative control; no em dashes; no personal data). The frontmatter description has no "Use when" triggers and no "NOT for" boundary, and its values are quoted YAML while sibling skills are not. Boundaries to name by skill name: `context:generative-systems` (typed intermediates, registries, generation pipelines in general), `dev-tools:author-cross-harness-plugins` (plugins for Claude Code and Codex), and a one-off script or an API with no interactive surface (already in its "When to use it").
- `plugins/dev-tools/AGENTS.md`: add a Source table row; links to another plugin's skill go by name; SKILL.md under the `scripts/check-packaging.py` size and description limits. Update the dev-tools plugin.json, `.claude-plugin/marketplace.json`, the Codex manifest and README skill lists wherever T-1010 listed `claude-code-projects`.

## Acceptance criteria
- `plugins/dev-tools/skills/app-as-cli/SKILL.md` holds the source body unchanged except the frontmatter and any line the report names with its reason; `diff <(sed '1,/^---$/d' /Volumes/kimba/.claude/skills/app-as-cli/SKILL.md) <(sed '1,/^---$/d' plugins/dev-tools/skills/app-as-cli/SKILL.md)` prints only those lines.
- The description says when to use the skill (design, retrofit, audit, adding an agent, CLI or MCP door to an app) and what it is NOT for, naming `context:generative-systems` and `dev-tools:author-cross-harness-plugins` by name.
- `plugins/dev-tools/AGENTS.md` has the Source row, and every skill list that names `claude-code-projects` also names `app-as-cli`.
- `python3 scripts/check-packaging.py` passes, `claude plugin validate .` passes, and `git diff --check` is clean.

## Outcome

2026-12-14 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 8c1b7d25d46d
- Changed: see commits
- Commits: b244da3 T-1014: dev-tools ships app-as-cli; 204c150 T-1014: record lane T-1014-t1014
- Check: 1 SKILL.md body matches the source except frontmatter and named lines: pass
- Check: 2 Description gives triggers and NOT-for naming both skills: pass
- Check: 3 AGENTS.md Source row, and every skill list naming `claude-code-projects` also names `app-as-cli`: pass
- Check: 4 check-packaging, `claude plugin validate .`, `git diff --check`: pass
- Follow-up: note: plugins/dev-tools/skills/app-as-cli/SKILL.md:110 pointer sentence... -> notes.md
