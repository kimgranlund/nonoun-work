---
id: T-1006
issue: 122
title: "chromium_load counts the user's own browser, not only automation Chromium"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-13
claimed_by: nonoun-author 2026-12-13
branch: lane/T-1006-t1006
worktree: ../nonoun-work.worktrees/T-1006-t1006
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
The daily report's `chromium_load` rule fires on automation Chromium only (headless, remote-debugging, Playwright or Puppeteer trees), not on the user's own desktop browser.

## Context
- Issue #120 (2026-12-12, `chromium_load`, 9358 MB over 6144): on 2026-12-14 the machine held 26 Chromium processes, about 10 GB, all Google Chrome Canary, the main one up 3 days. None were test browsers.
- `plugins/sdlc/scripts/fleet_collect.py` `classify_process` (about line 840) counts any executable named chrome, chromium, Google Chrome or headless_shell; its selftest (about line 1537) pins `Google Chrome.app ... --type=renderer` as chromium.
- `plugins/sdlc/scripts/fleet_detect.py` `rule_chromium_load` (about line 180) reads `processes.chromium`.
- Maintainer decision 2026-12-14: close #120 and fix the detector.

## Acceptance criteria
- `classify_process` returns `chromium` for a headless or `--remote-debugging-port` command line, a Playwright cache path, and a renderer whose parent tree is automation only if that is decidable from one `ps` snapshot; it returns None for a plain desktop Chrome, Chrome Canary or Chromium command line and its helpers. The selftest pins both sides.
- A mutated copy that keeps the old name-only match fails the new selftest case.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.
