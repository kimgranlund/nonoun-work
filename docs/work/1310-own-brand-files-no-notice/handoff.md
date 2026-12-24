---
id: T-1310
issue: 683
title: "brand-design: a brand plugin's own files carry no outside-the-project notice"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1310-t1310
worktree: ../nonoun-work.wt/T-1310-t1310
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A stamped brand plugin that reads its own bundled brand files answers without the "outside the open project" notice.

## Context
`brand_corpus_mcp.py` adds a `Binding:` line to every answer when an override names a corpus outside the open project (T-1256). A plugin made by `brand_stamp.py plugin` bundles its brand and points the override at it, so with any other project open every answer carries the line, although the files are where they belong. The maintainer decided on 2026-12-24 that a server's own bundled files are exempt.

## Acceptance criteria
- [ ] 1. When the override names a folder inside the plugin that the running server script belongs to, no answer carries a `Binding:` line, with another project open and with the open project unknown.
- [ ] 2. The plugin is found from the server script's own real path and a plugin manifest beside it, not from a variable a caller sets. A link inside the plugin to a folder outside it is not exempt.
- [ ] 3. Every other override outside the open project, a second brand plugin included, carries the line as before.
- [ ] 4. One case runs a plugin made by `brand_stamp.py plugin` in a temporary folder, as a real process, from another project. Each rule has a selftest case that fails without it.
- [ ] 5. `mcp-wiring.md` and `resolution-ladder.md` say it in one sentence each.

## Constraints
- Out of scope: how a corpus is found, and the private layers.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/brand-design/scripts/brand_corpus_mcp.py`, `plugins/brand-design/skills/brand-corpus/references/mcp-wiring.md`, `plugins/brand-design/skills/brand-corpus/references/resolution-ladder.md`
- Shared: `changelog.d/**`
