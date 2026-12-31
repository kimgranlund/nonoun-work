---
id: T-1404
issue: 789
slug: product-metadata-p3-reconciliation
title: "product-metadata P3: channel adapters, live reconciliation and cross-project acceptance"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1403]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: [786]    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
claimed_by: nonoun-author 2026-12-31
branch: lane/T-1404-t1404
worktree: .worktrees/T-1404-t1404
budget_usd: 60
---

## Goal
Let a maintainer compare what a product claims with what a site visitor, crawler or store customer can actually see. Explain stale or missing evidence without changing any channel.

## Intent
- Do: compare the public facts of the audit and the pictures of the export with dated records of what each channel showed, one answer per question.
- Non-goals: release automation, ranking claims, deployment, cache changes, resubmission or indexing actions, fetching any address, the paid sessions in fresh hosts.
- Done when: two different project profiles and invented controls show the origin, the time and the limits of each conclusion.

## Context
Umbrella #786. Parts one (#787) and two (#788) are on main and are the base. Reuse the reader, the contract and the report of `scripts/audit.py`, and the record that `scripts/assets.py` writes. A generated manifest, an approval, a live listing and an indexed result answer different questions. Consult [sitemap guidance](https://developers.google.com/search/docs/crawling-indexing/sitemaps/overview) and the dated pages of the platform owners.
The dev-tools skill `release-reconciliation` already compares one release per channel, from source to public page. This part compares what a page or a listing says about a product, so say that border in one sentence in the guide and take over none of its rules. The skill must work without it.
The fresh Claude and Codex sessions are one paid round after this ticket (maintainer decision 2026-12-30). Until then nothing may claim that they were tried.

## Acceptance criteria
- [ ] 1. The web, PWA, Chrome extension and Figma plugin profiles name their official pages with the day each was read, the fields that apply, and what is unknown. They cover listing identity, description, languages, icon variants, public version, support, privacy and legal addresses where they apply. Native iOS, macOS and Android are named as not covered, unless a page and a case back a field.
- [ ] 2. A project with a framework hands over the output of its existing metadata route. A case shows that a second authority or a duplicate head entry is a finding. Canonical addresses, language alternates, robots, structured data, sitemap and optional discovery files are compared with the same public list that the audit uses.
- [ ] 3. For each public claim the report shows as separate fields its source, the generated file, the deployed address and hash, the outside item and its verified version, the store state, the observed preview or index result, the source of that evidence and the time of the check. Stale, unavailable and unknown stay what they are. Cases: an approval without a public listing, and a listing that still shows an older version.
- [ ] 4. Fetched, processed, indexed and selected canonical of a sitemap are four separate observations. Cases: fetched but not processed, an indexed alternate address, a stale preview, and one record where all of them match. Valid markup alone proves none of them, and a case holds that.
- [ ] 5. A private trial on a copy of Element Capture and on a copy of Pool Hall, a browser game served below a folder of its host. Read only the copies, fetch no address, and leave every channel without a record unverified. Say what differs between the two profiles. The public repository gets the result without a value, path or picture of a private project.
- [ ] 6. A test shows that the command requests nothing, starts no program and writes nothing. The guard in `tests/guard.py` compares resolved paths, so a write to a sibling folder through `..` ends the test, with a case that is red without it.
- [ ] 7. Two leftovers of the earlier parts. `references/destinations.md` says that Pillow 10.1.0 was tried, and with what result. The note that Python 3.9 drops an HTML comment inside a `<title>` is reproduced or refuted with a case, and if it is real, a filled template and an unfilled one are told apart in Python 3.9 as in newer versions.
- [ ] 8. The tests of both earlier parts stay unchanged and green, except the case for the guard. The new part needs Python 3.9 and the standard library only.

## Verification
Run `python3 scripts/plugin-tests.py run product-metadata`, the documented command of the skill in an empty folder with only the skill in it, and the picture tests with a Python that has Pillow. Run `python3 scripts/plugin-tests.py check`, `python3 scripts/check_skill_independence.py --run product-metadata`, `python3 scripts/check-packaging.py`, `bash plugins/sdlc/scripts/check.sh --changed <base>` and `git diff --check`. Stay inside the present 2,978 characters of dev-tools descriptions (`scripts/context_review.py inventory`).

## Constraints
Follow `AGENTS.md`, the maintainer guide and `plugins/dev-tools/AGENTS.md`. Keep the skill self-contained in Claude and Codex, with its tests inside. Private evidence stays outside this repository. No change to a trial project, no deployment, publication, store submission or indexing request.
- Files: `plugins/dev-tools/skills/product-metadata/**`, `README.md`
- Shared: `plugins/dev-tools/AGENTS.md`, `changelog.d/**`

## Outcome

2026-12-31 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 97eb7dc06be0
- Changed: see commits
- Commits: 01f6527 T-1404: the guide says what the trial printed; c101949 T-1404: product-metadata compares its claims with what each channel showed
- Check: 1 channel profiles with official pages, read days, fields and unknowns: pass
- Check: 2 framework output, second authority, one public list with the audit: pass
- Check: 3 separate fields per public claim, stale, unavailable and unknown kept: pass
- Check: 4 fetched, processed, indexed, canonical as four observations: pass
- Check: 5 private trial on two copies, public result without a private value: pass
- Check: 6 requests nothing, starts no program, writes nothing; guard resolves paths: pass
- Check: 7 Pillow 10.1.0 and the title comment: pass
- Check: 8 earlier tests unchanged and green, Python 3.9 standard library: pass
- Follow-up: fix-now: plugins/dev-tools/AGENTS.md:27 ends "without a record of any... -> notes.md
- Follow-up: note: plugins/dev-tools/skills/product-metadata/tests/test_title.py:1 not... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/check.sh --changed is unverified by me in both... -> notes.md
