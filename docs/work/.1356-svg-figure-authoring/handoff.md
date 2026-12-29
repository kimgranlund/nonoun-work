---
id: T-1356
issue: 735
title: "design: svg-figure-authoring, computed diagrams and flow charts that are checked"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1344]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-28
branch: lane/T-1356-t1356
worktree: .worktrees/T-1356-t1356
---

## Goal
An agent writes a short JSON file or a small module and gets an SVG diagram, flow chart or exact drawing whose layout is computed and checked, without installing anything.

## Intent
- Do: a new skill `svg-figure-authoring` in the `design` plugin from the maintainer's own package of 14 December 2026, with new examples; its checks in the design gate.
- Non-goals: the 32 worked figures of the package and the 88 records they cite; charts of data; a render service; other output than SVG.
- Done when: the criteria below hold.

## Context
The package has an engine in plain JavaScript for Node 22: `figure.mjs` (commands), `geom.mjs` (curves), `style.mjs` and `style.json` (drawing and one style for light and dark), `layout.mjs` (layout and routes of arrows), `check.mjs` (checks). About 1,600 lines without tests. On 2026-12-27 its own checks passed here: 32 figures without an error, 16 of 16 tests, 35 of 35 planted faults caught. The parent puts a copy into the run folder; the builder reads it there.

What stays out and why: the figures and records describe tools and formats of type design from one product's own research, and their sources are not in the package. This repository is public. The Python original of the geometry only served to compare the port.

Neighbours: `context:system-atlas` maps a whole system on a page, `ui-iconographer` draws icons, `ui-showcase-bento` shows components. None computes a single figure.

## Acceptance criteria
- [ ] 1. `render --spec <file>` turns a JSON file into an SVG file for a diagram and for a flow chart with lanes, a decision and an arrow that goes back. A module can draw an exact construction with curves. All of it runs from a copy of the skill folder alone, with Node 22 and with the newer Node, without packages, network or Python.
- [ ] 2. The skill ships at least three new small examples with neutral content: a diagram, a flow chart, a construction. Each has its source and the expected SVG, and the check fails when they differ. No name, figure, record or text of the package's subject (font editors, type design products) is left in the skill, and no path or private project name.
- [ ] 3. The checks for overlapping labels, text outside the canvas, loose arrows, arrows through boxes, overlapping boxes, contrast in light and dark, and a missing title or description each have a planted fault that they catch. A rule can be switched off for one place only with a reason, and an unused exception fails.
- [ ] 4. The values of the geometry that the Python original gave are kept as fixed expected values in a test, so that the port stays checked without Python.
- [ ] 5. A project can keep its figures and its style in its own folder through options of the command, without editing the skill. The skill never writes into its own folder during use.
- [ ] 6. Input from a JSON file cannot put markup into the SVG: labels are escaped, unknown keys and wrong values stop with a message that says what to change. The limits the package lists as open (estimated text widths, parallel arrows, a label over a nearby arrow) stand in the reference.
- [ ] 7. `SKILL.md` says when to use it and what the neighbours do. Its checks are in `scripts/check-design.sh`, its row is in `plugins/design/AGENTS.md`, its three routing prompts are in `scripts/context_review_probes.json`, and the skill is named where the plugin lists its skills. Each example was looked at in light and dark in one browser, and the report says what was seen.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- `scripts/**` is an area with one writer: open this lane only when no other lane holds it.
- Files: `plugins/design/skills/svg-figure-authoring/**`, `scripts/check-design.sh`, `scripts/context_review_probes.json`, `README.md`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`

## Outcome

2026-12-28 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: cd6a6cf9e64a
- Changed: see commits
- Commits: a5363ec T-1356: record lane T-1356-t1356
- Check: 1 `render --spec <file>` makes an SVG for a diagram and for a flow chart with lanes, a decision and...: pass
- Check: 2 At least three new small examples with neutral content (diagram, flow chart, construction), each ...: pass
- Check: 3 The checks for overlapping labels, text outside the canvas, loose arrows, arrows through boxes, o...: pass
- Check: 4 The values the Python original gave are fixed expected values in a test, so the port stays checke...: pass
- Check: 5 A project keeps its figures and style in its own folder through options of the command, without e...: pass
- Check: 6 Input from a JSON file cannot put markup into the SVG: labels are escaped, unknown keys and wrong...: pass
- Check: 7 `SKILL.md` says when to use it and what the neighbours do; its checks are in `scripts/check-desig...: pass
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: main's old prompt list and old CHECKS list cannot know the new skill svg-figure-authoring; context_review and packaging fail only on its missing 2+1 prompts; the lane adds 3 prompts and 1 CHECKS row and changes or removes none; with them both jobs pass: gate files: scripts/check-design.sh, scripts/context_review_probes.json: main's own checks refused the change
- Follow-up: fix-now: plugins/design/skills/svg-figure-authoring/scripts/figure.mjs:55... -> notes.md
- Follow-up: decide: plugins/design/.claude-plugin/plugin.json:4... -> notes.md
- Follow-up: decide: plugins/design/skills/svg-figure-authoring/scripts/rules.mjs:94 an... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/1356-svg-figure-authoring/1356-solo-L3.md names... -> notes.md
