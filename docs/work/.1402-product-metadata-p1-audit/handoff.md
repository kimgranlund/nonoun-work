---
id: T-1402
issue: 787
slug: product-metadata-p1-audit
title: "product-metadata P1 — portable contract, discovery and read-only audit"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: [786]    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
claimed_by: nonoun-author 2026-12-30
branch: lane/T-1402-t1402
worktree: .worktrees/T-1402-t1402
budget_usd: 60
---

## Goal
Give a maintainer a read-only inventory of what people and crawlers can learn about a product. Show where each fact comes from, what conflicts and which conclusions lack evidence.

## Intent
- Do: discover existing authorities, map routes and assets to them, and provide a portable audit CLI with a readable report.
- Non-goals: generate assets, redesign the product, rewrite a site, manipulate rankings or automate releases.
- Done when: the clean fixture passes, each planted fault is caught independently and a private source-only trial shows the workflow fits a real project.

## Context
Umbrella #786. Delivery order is P1 #787 (`T-1402`) → P2 #788 (`T-1403`) → P3 #789 (`T-1404`).
A shared head generator and a single route inventory can still disagree with rendered output. Inspect the HTML served without JavaScript. A local manifest or an approval cannot establish public availability. Consult [title links](https://developers.google.com/search/docs/appearance/title-link), [snippets](https://developers.google.com/search/docs/appearance/snippet) and [Open Graph](https://ogp.me/) when defining checks. Record dated guidance and distinguish recommendations from enforceable project rules.

## Acceptance criteria
- [ ] 1. A versioned manifest or adapter contract references the existing authority for identity, route content, assets and release facts. It never creates a competing source. Reports distinguish observed, inferred, approved, implemented, verified and public facts. Missing evidence leaves a specific unknown or blocked claim.
- [ ] 2. The offline inventory separates indexable, unlisted and private routes. Test raw HTML for unique descriptive titles and descriptions, language and locale alternates where applicable, canonical conflicts, robots rules, public sitemap membership, scoped JSON-LD, and Open Graph/X parity including alt text. Treat `llms.txt` as optional and valid markup as insufficient evidence of indexing.
- [ ] 3. Check image URL resolution, MIME, byte size, decoded dimensions and actual decoding. Trace source, rights, approval, intended audience and availability evidence. Include a stale video fact and a store claim unsupported by a verified public listing.
- [ ] 4. The CLI audits a repository or explicitly approved site scope and explains expected versus observed values and remedies. Default to offline. Test that no network request, redirect or linked asset can leave the approved public URL set or explicitly authorized endpoint scope. Never infer permission to authenticate. Prove input files remain unchanged and reports omit private material.
- [ ] 5. An invented clean fixture passes. Independently introduce a duplicate title, conflicting canonical, missing or wrongly sized preview, public exposure of a private asset, unsupported availability and stale video metadata. Assert specific failures, then restore the clean result. Round-trip special characters in HTML, XML and JSON, including embedded JSON script delimiters.
- [ ] 6. Qualify on a current Element Capture revision through its actual entry points, source-only and read-only. Keep the revision and detailed receipt private. Share only sanitized observations and gaps. (The fresh sessions of both hosts cost money and are run later by nonoun-author after the maintainer's yes; the builder leaves them as a named gap.) In fresh Claude and Codex sessions test metadata requests and neighboring requests for brand, voice, optical icon work, extension/plugin packaging and release reconciliation. Verify standalone behavior without any peers.
- [ ] 7. A JSON-LD `VideoObject` nested under `WebPage.video`, also in an array or a graph, is read as valid. No false `VIDEO_STALE`. Invented fixtures hold it.
- [ ] 8. A site under a subpath: a generated local file, the known policy of the origin root and an unverified outside policy stay apart. A missing local `robots.txt` alone is no failure.
- [ ] 9. A route marked unlisted and noindex may lack canonical and description. The rule of the route applies, and access and evidence stay separate.
- [ ] 10. Discovery finds WXT extension projects and Figma plugin manifests, and never takes a manifest as proof of publication.
- [ ] 11. The skill and its tests run with Python 3.9 and the standard library, as the other scripts here.

## Verification
Run the skill-local `plugin-tests.json` job via `python3 scripts/plugin-tests.py run product-metadata` and its documented standalone command in an empty directory with just the skill. Run `python3 scripts/plugin-tests.py check`, `python3 scripts/check_skill_independence.py --run product-metadata`, `python3 scripts/check-packaging.py`, `bash plugins/sdlc/scripts/check.sh --changed <approved-base>` and `git diff --check`. Verify both hosts’ routes, the dev-tools description limit (the maintainer allows raising it by what a new visible skill needs) with `scripts/context_review.py inventory`, and a ticket-specific changelog fragment. Record actual checks separately from unverified coverage.

## Constraints
Keep this phase to one focused PR. Follow `AGENTS.md`, the maintainer guide and `plugins/dev-tools/AGENTS.md`. Keep the skill self-contained in Claude and Codex. Put tests and their inventory inside the skill. Claim any further path before editing, including sole-writer tooling or manifests. Keep private evidence outside this repository. No changes to qualification projects, deployment, publication, store submissions, indexing requests, release or merge.
- Files: `plugins/dev-tools/skills/product-metadata/**`, `README.md`, `scripts/context_review_probes.json`, `plugins/dev-tools/skills/*/SKILL.md` (descriptions only)
- Shared: `plugins/dev-tools/AGENTS.md`, `changelog.d/**`


## Outcome

2026-12-30 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: dbe4863b112f
- Changed: see commits
- Commits: c28eeed T-1402: a listing without a recorded version is called that, not another version; 919b5c9 T-1402: every rule of the input has a case, and an address that cannot be read is named; 58a6b80 T-1402: product-metadata, a read-only audit of what a site says about a product
- Check: 1 Manifest references the authorities, states are kept apart, missing evidence stays unknown or blo...: pass
- Check: 2 Offline inventory separates indexable, unlisted and private routes and checks the raw HTML: pass
- Check: 3 Image checks, provenance trace, stale video and unsupported store claim: pass
- Check: 4 CLI explains expected, observed and remedy, offline by default, inputs unchanged, private materia...: pass
- Check: 5 Clean fixture, planted faults each alone, round trip of special characters: pass
- Check: 6 Qualify on a current Element Capture revision, private receipt, sanitized gaps, standalone withou...: pass
- Check: 7 Nested `VideoObject` under `WebPage.video` is read as valid: pass
- Check: 8 Subpath keeps the three robots cases apart: pass
- Check: 9 A sparse unlisted route may lack canonical and description: pass
- Check: 10 Discovery finds WXT and Figma, publication unknown: pass
- Check: 11 Python 3.9 and standard library: pass
- Deviation: loosened check approved: kim: "Raise the limit again" (the description limit of dev-tools, 2750 to 2978, for the new skill product-metadata): plugins/dev-tools/AGENTS.md: the limit on dev-tools model-visible description characters no longer stops totals from 2,751 to 2,978 (raised from 2,750; the handoff says the maintainer allows it).
- Follow-up: note: bash plugins/sdlc/scripts/check.sh --changed dbe4863b112f named... -> notes.md
- Follow-up: decide: docs/work/1402-product-metadata-p1-audit/handoff.md:45 criterion 6... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/1402-product-metadata-p1-audit/trial-receipt.md... -> notes.md
- Follow-up: decide: plugins/dev-tools/skills/product-metadata/scripts/audit.py the... -> notes.md
