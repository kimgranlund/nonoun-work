---
id: T-1225
issue: 560
title: "brand-design: B3 Protect brand corpus inputs and publish only intended documents"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1224]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1225-t1225
worktree: ../nonoun-work.worktrees/T-1225-t1225
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Preserve handwritten files, project configuration and prior packages while producing complete, public-only reader and plugin outputs.

## Context
Sources: #446, #447, #448, #449, #452, #455

The filing workflow can skip input files, write unrecognized layers and accept outputs without checking who owns the destination or which documents it contains. Both reader builders bypass the retrieval privacy rule. Build after B2 because both plans extend the same selftest functions in `brand_lint.py` and `guidelines_ledger.py`. Keep B2’s checks intact.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #446 Follow #446 Steps to reproduce in a temporary corpus. Mark the three private headings, summaries and bodies Secret1, Secret2 and Secret3. Inspect the root redirect as well.
- #447 Use #447 Steps to reproduce. Repeat with absent .mcp.json, malformed JSON (a lone opening brace) and an existing brand-corpus entry running example.
- #448 Run #448 Steps to reproduce. Compare corpus/INDEX.md, files on disk and PROVENANCE.json after each stamp.
- #449 Use #449 Steps to reproduce with a dry run before --apply. Repeat with --flat, 00-sources--guidelines-elicitation.json and 04-expression--color{,.elicited}.md.
- #452 Run #452 Steps to reproduce for the alternate and canonical trees. On the canonical copy also apply --to flat then --to folder with --apply.
- #455 Follow #455 Steps to reproduce. Also pass missing.md alongside a clean file containing “We sell lamps.” and then alongside Brand Values.md.

## Expected
- #446 Read only public paths in both readers. Serve or archive only a clean handoff.
- #447 Merge only the owned server and reject conflicts before any writes.
- #448 Require a fresh package destination. Verify bundled files against the declared inventory and forbid a linked payload.
- #449 Check the final target before writing and report the same conflict in preview and apply.
- #452 Store documents by canonical layer and explain how to map older export folders without guessing from display names.
- #455 Keep paths intact and distinguish incomplete input from style findings and clean reviews.

## Actual
- #446 Both commands exited 0 with five pages. Secret3Heading became the site and redirect title. All private summaries reached the sitemap and all three bodies reached reader.html. The recommended archive includes the originals.
- #447 All four stamps and verifications exited 0 with identical brand-only wiring. emit_project replaces the entire object after writing .claude files.
- #448 The second index listed root.md alone, but old.md remained. Both files survived --linked and both verifications passed. A fresh linked output had no corpus.
- #449 Both layouts planned and overwrote the handwritten sibling with exit 0. The canonical bytes survived because only that path got an ownership check.
- #452 Both manifests passed. The recommended folders produced EMPTY, zero moves and zero warnings. Canonical paths yielded two moves each way and one missing-contributors warning on position.md in both conventions.
- #455 Plain xargs split the name and returned 0 after two read errors. NUL separation surfaced VALUES-WITHOUT-TRADEOFFS. Missing alone or with clean returned 0, with the finding returned 1.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #446 `python3 -I plugins/brand-design/scripts/build_sitemap.py selftest` exits 0. Run --init and --bake on the five documents and add mixed-case private and name-map variants. Only `01-foundation/position.md` and `05-notes-review/public.md` count. Assert no private opens, no private markers in metadata, navigation, stats, redirect or HTML, and none anywhere in the staged handoff. A private-only tree fails.
- [ ] #447 `python3 -I plugins/brand-design/scripts/brand_stamp.py selftest` exits 0. Stamp twice with docs and an unknown top-level key. Both survive and verify passes. Invalid JSON, non-object mcpServers and a foreign brand-corpus each fail with the entire project tree unchanged. Removing the generated server fails verify.
- [ ] #448 `python3 -I plugins/brand-design/scripts/brand_stamp.py selftest` exits 0. Refuse both same-root retries with the first package and unrelated files byte-identical. Fresh bundled and linked outputs pass with only root.md plus INDEX.md and no corpus respectively. Plant old.md in either or remove root.md from the bundle and verify must fail.
- [ ] #449 `python3 -I plugins/brand-design/scripts/guidelines_ledger.py selftest` exits 0. With both files handwritten, preview and apply return 1 and name the sibling in both layouts. Compare bytes before and after. With the sibling absent, two applies succeed with identical generated output and the original canonical file intact.
- [ ] #452 `python3 -I plugins/brand-design/scripts/corpus_migrate.py selftest` exits 0. Read the documented export example, build its README, position and logo in a temporary tree and run corpus-init, --corpus, --init and provenance. Require a three-page reader, two migrated documents each way, valid manifests, original bytes and the foundation warning. The old example must be identified as legacy and mapped before migration.
- [ ] #455 `python3 -I plugins/brand-design/scripts/brand_lint.py selftest` exits 0. Test the documented directory invocation on Brand Values.md (1 and the finding), clean prose (0), and no Markdown (2 without reading stdin). Missing alone, with clean, or with a finding returns 2 and names the failed path while retaining readable findings. Hook behavior stays advisory.

## Implementation plan

### Step 1: Review every input and use canonical storage
level: L2

#### Do
Under `plugins/brand-design/`, add explicit directory discovery to `scripts/brand_lint.py` via `--tree DIR`. Track empty selection, walk and file errors separately from findings. Replace the selftest expecting 0 for missing input with #455 temporary cases. Update `skills/{file-brand,file-brand-corpus,make-brand}/SKILL.md` to quote paths and distinguish 0, 1 and 2. In file-brand-corpus lint after writing, before export. Use canonical layers for storage and reader config. Show `README.md`, `01-foundation/position.md` and `03-identity/logo.md` as a worked example. Map all five old folders by content, separating strategy from foundation and identity from expression. Add #452 to `scripts/corpus_migrate.py` selftest using local subprocesses on the documented example.

#### Verification
`python3 -I plugins/brand-design/scripts/brand_lint.py selftest` and `python3 -I plugins/brand-design/scripts/corpus_migrate.py selftest` pass. Check `rg -n "xargs|--tree|00-strategy|01-foundation|03-identity" plugins/brand-design/skills/{file-brand,file-brand-corpus,make-brand}/SKILL.md` for safe commands and legacy-only alternate paths. Empty input must never pass as clean.

### Step 2: Filter both reader builders and isolate handoffs
level: L2

#### Do
In `plugins/brand-design/scripts/build_sitemap.py` and `plugins/brand-design/skills/file-brand-corpus/assets/corpus-reader/build-sitemap.py` apply the retrieval rule from `plugins/brand-design/scripts/brand_corpus_mcp.py::_is_private` before descent, file opens and theme reads. Resolve by file path under isolated Python and carry the rule into the copied site builder used by --init. Replace mixed-root serving advice in CLI output and file-brand-corpus with a stop and a recipe to copy only approved public pages and assets to a fresh external directory and rebuild there. Extend build_sitemap selftest with #446, an open guard and recursive marker checks on that directory.

#### Verification
`python3 -I plugins/brand-design/scripts/build_sitemap.py selftest` passes. Exercise the copied builder as well as the baked path. Require two public pages and a warning against sharing mixed roots. A case variant cannot restore a private page.

### Step 3: Preflight ownership and verify package contents
level: L2

#### Do
In `plugins/brand-design/scripts/brand_stamp.py` preflight JSON and server ownership before creating .claude. Merge only absent or recognized generated wiring, retaining unknown keys, and verify that entry (#447). For #448 reserve a new plugin root exclusively after input checks. Compare actual corpus paths with INDEX.md including token files and reconcile linked provenance with MCP wiring. Update the include re-stamp test to use a fresh -o and document superseding in file-brand. In `plugins/brand-design/scripts/guidelines_ledger.py` resolve all targets and check redirected ownership before any apply writes (#449). Extend both selftests with temporary before/after byte comparisons and the mutation cases above.

#### Verification
`python3 -I plugins/brand-design/scripts/brand_stamp.py selftest` and `python3 -I plugins/brand-design/scripts/guidelines_ledger.py selftest` pass. Repeat an owned project stamp and a generated sibling successfully. Reject foreign wiring, reused plugin roots, missing or surplus payloads and handwritten sibling conflicts.

## Constraints
Use disposable local corpora and inspect generated files offline. Keep the retrieval rule authoritative, manifest validation distinct from layout migration, explicit --force behavior intact and style findings advisory. Record changes under Differs from source in `plugins/brand-design/AGENTS.md`.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 250f7cb813b9
- Changed: see commits
- Commits: 33e2b0c T-1225: Protect brand corpus inputs and publish only intended documents; 2656add T-1225: record lane T-1225-t1225
- Check: 1 #446 build_sitemap selftest exits 0 and both builders, the copied site builder and the baked path...: pass
- Check: 2 #447 brand_stamp selftest exits 0 and a project stamp merges only its own server: pass
- Check: 3 #448 brand_stamp selftest exits 0 and a package folder is written once and verified against its i...: pass
- Check: 4 #449 guidelines_ledger selftest exits 0 and a hand-written sibling blocks both preview and apply: pass
- Check: 5 #452 corpus_migrate selftest exits 0 and the documented export example is parsed and run through ...: pass
- Check: 6 #455 brand_lint selftest exits 0 and incomplete input is told apart from findings and clean reviews: pass
- Check: 7 Step 1 verification: `rg -n "xargs|--tree|00-strategy|01-foundation|03-identity"` over the three ...: pass
- Follow-up: note: CHANGELOG.md:7-9 adds an Unreleased ### Fixed entry although the... -> notes.md
- Follow-up: note: redck.py deviations printed no process deviation lines for this... -> notes.md
- Follow-up: note: the builder's stated gap stays open not a criterion: project still... -> notes.md
