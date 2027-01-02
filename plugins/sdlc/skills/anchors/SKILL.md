---
name: anchors
description: "Example line for each emoji anchor of the sdlc talk rules' closed set. Use when unsure which status emoji fits a line. Reference, not a command."
disable-model-invocation: false
user-invocable: false
---

**Codex host:** Before following this workflow, read the Codex adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` and apply its tool, argument, path, and process translations. Claude Code follows the workflow below directly.


# anchors

Use anchors for main-session chat only. Put one first on the line, followed by the item and the reason.

Read `${CLAUDE_PLUGIN_ROOT}/references/visual-anchors.md`. Its table gives the group, meaning and an example line for each of the 20 anchors. Pick the anchor whose meaning matches the line, and follow its example's shape.

If the file cannot be read (missing, unreadable, or the Read is denied), say in one line that the anchor table is unavailable, with the path and the reason. Use only the meanings in the active talk rules. If those are missing too, give the status in plain text. Never invent examples or search other installations or caches.

The table lives only in that file. The talk block of the `sdlc-feed` output style defines the set; the table never adds to it.
