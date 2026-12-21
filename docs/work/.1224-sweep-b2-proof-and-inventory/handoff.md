---
id: T-1224
issue: 559
title: "brand-design: B2 Catch false passes and missed evidence in local brand checks"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1224-t1224
worktree: ../nonoun-work.worktrees/T-1224-t1224
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Report verified brand decisions and solid marks only when their evidence supports them. Surface missing source traces, available design tokens and equivalent Markdown warnings.

## Context
Sources: #450, #451, #453, #454, #456

The local checks can report success after coercing invalid values, flattening SVG groups or skipping parts of a document. The same review can miss tokens outside a short lookup list. Each change fits an existing standard-library script and its selftest.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #450 From `plugins/brand-design`, follow #450 Steps to reproduce. Run `python3 scripts/guidelines_ledger.py validate ledger.json` and repeat with `coverage`. Also isolate a null proof artifact and text with a valid evidence link.
- #451 From `plugins/brand-design`, run #451 Steps to reproduce with each SVG and a third copy without group attributes. Decode each as an image on a clear 100×100 canvas and read alpha at (50,50).
- #453 From `plugins/brand-design`, use the three #453 Steps to reproduce fixtures with `python3 scripts/corpus_provenance.py DIR`. Set `BRAND_CORPUS_DIR` to each temporary corpus for the local MCP `list_brand_documents` call. Repeat with a block list.
- #454 Use #454 Steps to reproduce with `BRAND_CORPUS_DIR` pointed at temporary folders and local `scripts/brand_corpus_mcp.py` under `plugins/brand-design`. Repeat with `04-expression--tokens.css`, no tokens and `private/tokens.css` only.
- #456 Pipe each of the four #456 Steps to reproduce inputs to `python3 plugins/brand-design/scripts/brand_lint.py -`. Repeat with `innovation, chosen over speed` as the last bullet and `### Mission` among level-two headings.

## Expected
- #450 Require nonblank strings for proof and evidence text before granting verified coverage.
- #451 Honor inherited fill opacity and child overrides. Require a transparent raster proof when group compositing is unsupported.
- #453 Read the complete header and use the exact top-level `sources` field consistently for inline and block lists.
- #454 Find documented public tokens in both layouts and state the limits of a missed lookup before declaring an inventory gap.
- #456 Locate loose and compact values lists and sibling Vision, Mission and Values headings while keeping the hook advisory.

## Actual
- #450 Null links and null proof fields each passed validation and reported color verified, 7/7, verification current. A blank link exited 1. String conversion makes null look nonempty.
- #451 Both solid checks exited 0 at 1.000 and 0.990. Offline Chromium 161 measured 0 and 230 out of 255. The opaque control measured 255. The walker ignores inherited fill opacity and applies group opacity to each rectangle.
- #453 Audit exited 0, 1, 0 respectively. The listing attributed input.md, missing.md, then no source. Both parsers match the suffix of `resources` and stop after 8,000 characters.
- #454 The listing showed only prose. Lookup missed both expression paths while direct fetch returned `--control-size: 48px` from each. Root lookup worked. Missing and private-only cases returned the same miss.
- #456 Compact examples exited 1 with the expected warnings. Blank-separated bullets and sibling headings exited 0 clean. Blank lines split lists and the template matcher checks only individual lines.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #450 `python3 -I plugins/brand-design/scripts/guidelines_ledger.py selftest` exits 0. Mutate each required text field in #450 independently to null, false, a number, list, object or whitespace. Both CLI modes must exit 1 without verified output. A complete local Toolbar reference verifies until a covered choice changes or a live choice is added.
- [ ] #451 `python3 -I plugins/brand-design/scripts/mark_alpha.py selftest` exits 0. At the #451 sample points, zero inherited fill fails solid with exit 1. Group opacity 0.9 exits 2 with transparent PNG guidance and its 230/255 raster fails solid. Opaque and explicit child fill-opacity 1 pass. Keep knockout and standalone checks green.
- [ ] #453 `python3 -I plugins/brand-design/scripts/corpus_provenance.py selftest && python3 -I plugins/brand-design/scripts/brand_corpus_mcp.py selftest` exits 0. Each #453 fixture must fail audit with exit 1 and show `00-sources/missing.md` in the listing. Ignore nested keys and `resources`. Valid flat references to folder files and the reverse pass.
- [ ] #454 `python3 -I plugins/brand-design/scripts/brand_corpus_mcp.py selftest` exits 0. Lookup returns the #454 CSS path and content for folder, flat and root fixtures. Empty and private-only fixtures report only the scope searched and reveal no private paths or content. Review `skills/brand-corpus/references/resolution-ladder.md` under `plugins/brand-design` for the same limitation.
- [ ] #456 `python3 -I plugins/brand-design/scripts/brand_lint.py selftest` exits 0. Both list spacings yield `VALUES-WITHOUT-TRADEOFFS` and both template forms yield `VMV-TEMPLATE` at a relevant line. Mixed heading levels, unrelated sections, incidental prose and genuine trade-offs stay clean. The hook reports findings and exits 0.

## Implementation plan

### Step 1: Validate ledger evidence and mark opacity
level: L2

#### Do
In `plugins/brand-design/scripts/guidelines_ledger.py`, replace string coercion with nonblank string checks for proof artifact/text, verification who/date and evidence application/link. Guard direct coverage as well as CLI validation. Extend selftest from `_template()` with #450 mutations and temporary proof and Toolbar files. In `plugins/brand-design/scripts/mark_alpha.py`, inherit fill-opacity with replacement on override and refuse nontrivial container opacity via `Unsupported`. Generate #451 SVGs in selftest and use `write_png` with measured interior alphas 0, 230 and 255 and clear exteriors for independent controls.

#### Verification
`python3 -I plugins/brand-design/scripts/guidelines_ledger.py selftest && python3 -I plugins/brand-design/scripts/mark_alpha.py selftest` exits 0. Reject malformed evidence and both false solid passes. Retain current and stale verification, opaque marks and knockout complements.

### Step 2: Align provenance and token retrieval
level: L2

#### Do
Keep the shared frontmatter reader in `plugins/brand-design/scripts/brand_corpus_mcp.py` so the stamped server stays standalone. Stream to the closing delimiter and parse exact top-level source lists. Load it by sibling path in `plugins/brand-design/scripts/corpus_provenance.py` as in `corpus_upgrade.py`. Add temporary #453 corpora to both selftests. For #454 extend `get_brand_tokens` through `_readable` with `tokens.css`, `tokens.json` and `design-tokens.json` under `04-expression/` and `04-expression--`. Preserve existing candidates. Test each layout and scoped misses in the MCP selftest. Correct the total-visibility claim in `plugins/brand-design/skills/brand-corpus/references/resolution-ladder.md` and direct orientation to query tokens separately in `plugins/brand-design/skills/check-brand-orientation/SKILL.md`.

#### Verification
`python3 -I plugins/brand-design/scripts/corpus_provenance.py selftest && python3 -I plugins/brand-design/scripts/brand_corpus_mcp.py selftest` exits 0. Broken traces surface in both consumers, valid references resolve and public tokens appear. Private-only and empty results remain indistinguishable. Inspect both guidance edits with `git diff -- plugins/brand-design/skills`.

### Step 3: Recognize equivalent Markdown structures
level: L2

#### Do
In `plugins/brand-design/scripts/brand_lint.py` track sibling bullets across blank lines and consecutive same-level headings within one parent section. Stop at unrelated blocks. Preserve existing phrase and trade-off checks and retain the first matching line. Add #456 inputs and controls to `selftest()` using `lint_text` and a synthetic hook event. Record these script and guidance changes in the Differs from source list in `plugins/brand-design/AGENTS.md`.

#### Verification
`python3 -I plugins/brand-design/scripts/brand_lint.py selftest` exits 0 with compact and loose positives, clean unrelated sections and a nonblocking hook. `git diff --check -- plugins/brand-design` exits 0.

## Constraints
Keep the Python tools standard-library only and the stamped MCP self-contained. Preserve the private-file gate, older ledgers without optional proofs, existing CLI statuses and advisory hook behavior. Use temporary local fixtures only. Leave assembly, stamping and migration logic unchanged.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: abd1808fce7e
- Changed: see commits
- Commits: 18714e7 T-1224: brand proof and inventory checks need real evidence; 540eb91 T-1224: record lane T-1224-t1224
- Check: 1 (#450) ledger selftest exits 0 and every null/false/number/list/object/whitespace mutation of the...: pass
- Check: 2 (#451) mark_alpha selftest exits 0; zero inherited fill fails solid (exit 1), group opacity 0.9 e...: pass
- Check: 3 (#453) corpus_provenance and brand_corpus_mcp selftests exit 0; each fixture fails audit with exi...: pass
- Check: 4 (#454) brand_corpus_mcp selftest exits 0; lookup returns the CSS path and content for folder, fla...: pass
- Check: 5 (#456) brand_lint selftest exits 0; both list spacings yield VALUES-WITHOUT-TRADEOFFS and both te...: pass
- Check: 6 Step verification `python3 -I plugins/brand-design/scripts/guidelines_ledger.py selftest && pytho...: pass
- Follow-up: note: plugins/brand-design/scripts/brand_lint.py headings now split... -> notes.md
- Follow-up: note: mark_alpha.py still ignores display/visibility, and the ledger... -> notes.md
- Follow-up: note: plugins/brand-design/skills/make-brand-guidelines/assets/calibratio... -> notes.md
