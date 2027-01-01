# Repository Claude layer (`.claude/`)

Section 8 of [SKILL.md](../SKILL.md). Section numbers below are sections of that file.

Project instructions govern how the work runs. The repo's Claude layer governs the code itself, and is versioned with it.
- **CLAUDE.md:** import the root rules and routes with `@AGENTS.md`. Add only Claude-specific rules. Keep shared invariants, folder ownership and links to schemas and project instructions in `AGENTS.md`.
- **Rules (`.claude/rules/`):** path-scoped, one per layer, with only the invariants that are easy to break there.
- **Skills:** repeatable procedures such as scaffolding a unit, a schema or version change, or a domain checklist. Defer any skill that depends on an open decision.
- Keep project instructions for how people work together, and the repo's CLAUDE.md and rules for how the code must be. Don't duplicate them.
- **Agents:** one per kind of work, each pinned to a model and effort level from section 7 in its frontmatter. Keep the builder and the independent reviewer (section 4) as separate agents, and give reviewers read-only tools.
- **Hooks:** call the same scripts CI runs, so the two can't disagree. Run only the check that covers the edited file, and exit with code 2 so Claude fixes the problem right away. Skip quietly when dependencies aren't installed, and unit-test which check each path triggers.
- Name deferred skills in CLAUDE.md, with the open decision they wait on, so they aren't forgotten.
- Ship the layer as one Standard PR, and grow it only when a pattern repeats.
