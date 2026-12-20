# Visual anchors

The example table for the closed emoji set ships with the sdlc plugin: [`plugins/sdlc/references/visual-anchors.md`](../../plugins/sdlc/references/visual-anchors.md). Sessions in any repository reach it as `${CLAUDE_PLUGIN_ROOT}/references/visual-anchors.md`. The set itself is defined by the talk block of [`plugins/sdlc/output-styles/sdlc-feed.md`](../../plugins/sdlc/output-styles/sdlc-feed.md), and `plugins/sdlc/scripts/check.py` item 63 fails when the table and the block differ. The rule's history is `docs/planning/author-output-block-draft.md`.
