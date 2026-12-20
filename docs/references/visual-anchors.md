# Visual anchors

The example table for the closed emoji set ships with the sdlc plugin: [`plugins/sdlc/references/visual-anchors.md`](../../plugins/sdlc/references/visual-anchors.md). Sessions reach it by one of two routes:

- The session agents `factory`, `hybrid` and `live` read it directly at `${CLAUDE_PLUGIN_ROOT}/references/visual-anchors.md`, which Claude Code expands in agent and skill bodies.
- The `sdlc-feed` output style cannot use that path, because Claude Code leaves the variable literal in an output style (#366). It names the `sdlc:anchors` skill instead, and the skill reads the same file by the direct path.

Either route still needs a Read of the file. In a headless session that Read must be allowed, as observed in #366. When the file cannot be read, the skill returns an explicit unavailable result rather than guessed examples or a copy from another installation.

The set itself is defined by the talk block of [`plugins/sdlc/output-styles/sdlc-feed.md`](../../plugins/sdlc/output-styles/sdlc-feed.md), and `plugins/sdlc/scripts/check.py` item 63 fails when the table and the block differ, or when either route breaks (a missing or renamed skill, model invocation disabled, a direct path in the style, or a broken agent path). The rule's history is `docs/planning/author-output-block-draft.md`.
