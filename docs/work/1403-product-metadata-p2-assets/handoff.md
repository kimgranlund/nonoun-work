---
id: T-1403
issue: 788
slug: product-metadata-p2-assets
title: "product-metadata P2 — destination assets and Presence Proof Sheet"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1402]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: [786]    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
claimed_by: nonoun-author 2026-12-30
branch: lane/T-1403-t1403
worktree: .worktrees/T-1403-t1403
budget_usd: 60
---

## Goal
Help a maintainer select an approved asset for each destination and inspect what survives at real display size before anyone publishes it.

## Intent
- Do: turn authorized masters and product-native imagery into repeatable local exports with traceable provenance and a Presence Proof Sheet.
- Non-goals: identity redesign, optical drawing, automatic approval or publishing.
- Done when: every output maps to a source and a dated destination rule, and the proof exposes the planted defects below.

## Context
Umbrella #786. Delivery order is P1 #787 (`T-1402`) → P2 #788 (`T-1403`) → P3 #789 (`T-1404`).
P1 is on main and is the base: change its files only where this part needs it, and keep its tests unchanged and green. Use its authority and evidence contract. A high-density small icon and a larger logical master can have identical pixel dimensions. Consult [search favicon guidance](https://developers.google.com/search/docs/appearance/favicon-in-search), the [Web App Manifest](https://www.w3.org/TR/appmanifest/) and dated platform-owner guidance for each supported destination.

## Acceptance criteria
- [ ] 1. An explicit destination profile records source URL, date checked, logical size, pixel density, bitmap dimensions, format, safe area and purpose. A fixture with two masters at the same bitmap size rejects the wrong optical master.
- [ ] 2. An offline export produces stable, independently fetchable PNG/ICO favicon fallbacks and a browser SVG where appropriate. Check references, declared type, MIME, decoding and dimensions through a local fixture. Include touch, PWA any/maskable and profile-specific app/store variants.
- [ ] 3. Generate social cards and video posters from authorized product-native sources with alt text, safe crops and text bounds. Exercise more than one crop. Treat 1200×630 as a common starting point only.
- [ ] 4. The local Presence Proof Sheet shows actual-size tab, bookmark and home-screen views, light and dark backgrounds, store views and simulated search, social and chat crops. Label each simulation. Record native rendering checks and independent human recognition and approval separately, leaving absent evidence unverified.
- [ ] 5. Each export records master identity and hash, tool and font versions, crop and export parameters, rights, output hash and approval state. A deterministic rerun matches. Independently test missing fonts, corrupt images, unsafe crops, stale output and missing rights. Restricted sources cannot enter a public export.
- [ ] 6. Inspect one invented example and one authorized real example. Keep real proofs and receipts private. Document sanitized results and ship reproducible invented examples only.
- [ ] 7. Pillow is optional (maintainer decision 2026-12-30). `audit.py`, `discover.py` and their tests run as before with Python 3.9 and the standard library, and import nothing of the picture part. Without Pillow the picture command stops with a sentence that says how to get it, and its tests are reported as not run, never as passed. Both are seen in an interpreter without Pillow.
- [ ] 8. The picture part runs with Python 3.9 and Pillow 10.1 or newer. The guide says which versions must match for the same bytes, and a rerun with another version is named as that, not as a stale output.
- [ ] 9. A label that the font cannot draw is refused, not drawn as empty boxes. An invented case holds it.

## Verification
Run the skill-local `plugin-tests.json` job via `python3 scripts/plugin-tests.py run product-metadata` and its documented standalone command in an empty directory with just the skill. Run `python3 scripts/plugin-tests.py check`, `python3 scripts/check_skill_independence.py --run product-metadata`, `python3 scripts/check-packaging.py`, `bash plugins/sdlc/scripts/check.sh --changed <approved-base>` and `git diff --check`. Verify both hosts’ routes, the dev-tools description limit (stay inside the present 2,978 characters) with `scripts/context_review.py inventory`, and a ticket-specific changelog fragment. Record actual checks separately from unverified coverage.

## Constraints
Keep this phase to one focused PR. Follow `AGENTS.md`, the maintainer guide and `plugins/dev-tools/AGENTS.md`. Keep the skill self-contained in Claude and Codex. Put tests and their inventory inside the skill. Claim any further path before editing, including sole-writer tooling or manifests. Keep private evidence outside this repository. No changes to qualification projects, deployment, publication, store submissions, indexing requests, release or merge.
- Files: `plugins/dev-tools/skills/product-metadata/**`, `README.md`, `scripts/context_review_probes.json`
- Shared: `plugins/dev-tools/AGENTS.md`, `changelog.d/**`

