---
name: anchors
description: "Example line for each emoji anchor of the sdlc talk rules' closed set. Use when unsure which status emoji fits a line. Reference, not a command."
disable-model-invocation: false
user-invocable: false
---

**Codex host:** Before following this workflow, read the Codex adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` and apply its tool, argument, path, and process translations. Claude Code follows the workflow below directly.


# anchors

Use this skill when you are unsure which emoji anchor of the closed set fits a line.

Read `${CLAUDE_PLUGIN_ROOT}/references/visual-anchors.md`. Its table gives the group, meaning and an example line for each of the 20 anchors. Pick the anchor whose meaning matches the line, and follow its example's shape.

If the file cannot be read (missing, unreadable, or the Read is denied), say in one line that the anchor table is unavailable, with the path and the reason. Do not guess example lines and do not search other installations or caches for another copy; pick the anchor from the closed set's meanings in the talk rules alone.

The table lives only in that file. The talk block of the `sdlc-feed` output style defines the set; the table never adds to it.
