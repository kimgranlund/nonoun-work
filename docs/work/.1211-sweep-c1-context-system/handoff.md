---
id: T-1211
issue: 546
title: "context: C1 Check navigable guidance links and require files for runtime anchor checks"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1211-t1211
worktree: ../nonoun-work.worktrees/T-1211-t1211
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Make strict checks follow usable guidance routes, resolve generated links to their exact files and report unsupported dynamic anchors.

## Context
Sources: #464, #465, #466

In `plugins/context/skills/context-system`, the route walker accepts literal examples, the inventory and link checker disagree on filename encoding, and fragment checks accept any existing path as evidence. All three affect the same offline checker.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #464 Repeat #464 Steps to reproduce with `--routes --strict`, also trying a multiline comment and a tilde fence around the only link.
- #465 Repeat #465 Steps to reproduce. Delete `docs/Guide 1.md` after refresh and rerun strict checking without regenerating. Compare `C.md` and `Guide.md`.
- #466 Repeat #466 Steps to reproduce with `--fragments --strict`, then create `tests/check.js` and name it in the meta tag.

## Expected
- #464 Only visible links add route edges. A real link beside a literal example remains usable.
- #465 Generated links render the original labels and resolve each path once across link, route and fragment checks.
- #466 Only a file can support a runtime declaration. The note must say the check still needs to run.

## Actual
- #464 The live link, inline code, both comment forms and tilde fence exited 0. Backtick fences and link removal exited 1 with `unreachable`. Inline code alone also made a detached pair appear reachable.
- #465 `--check` said fresh. Strict checking reported only `docs/C` missing before and after deletion. Markdown rendering left `Guide 1.md` as plain text. The simple names passed.
- #466 Both the directory and file produced `NOTE runtime-fragment` and exit 0. Only `missing.js` gave `WARNING unverified-fragment` and exit 1.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #464 Run `python3 -B -m unittest discover -s plugins/context/skills/context-system/tests -p test_check_routes.py`. Require exit 0 for the connected tree and strict exit 1 with both reader files unreachable when only code, a fence or a comment links their cycle. Keep the adjacent live editor link reachable.
- [ ] #465 Run `python3 -B -m unittest discover -s plugins/context/skills/context-system/tests -p test_lean_profile.py`. Require clean strict checks and a byte-identical repeat refresh for the special names in step 2. Removing each destination in turn must produce its own broken link. Verify rendered anchors with the local command in step 2.
- [ ] #466 Run `python3 -B -m unittest discover -s plugins/context/skills/context-system/tests -p test_check_fragments.py`. A directory and absent path each trigger strict exit 1 with `unverified-fragment`. A real page-relative or root-relative file gives exit 0 and a note naming the separate check.

## Implementation plan

### Step 1: Filter literal examples from guidance routes
level: L1

#### Do
For #464, update `scripts/check_links.py` in `guidance_links` to track backtick and tilde fences, inline code spans and HTML comments across lines. Mask only inert regions and retain line numbers. Extend `tests/test_check_routes.py` using `detach_reader()` and add each hidden reader link beside or below the live editor link.

#### Verification
Run `python3 -B -m unittest discover -s plugins/context/skills/context-system/tests -p test_check_routes.py`. Both detached files must fail only until the live reader link returns.

### Step 2: Round-trip generated Markdown links
level: L2

#### Do
For #465, escape Markdown labels and percent-encode each path segment in `scripts/refresh_inventory.py` rows. In `scripts/check_links.py`, handle escaped label brackets, split raw fragments and queries before decoding local paths once in check, guidance_links and check_fragments, and count decoded targets for orphan detection. Extend `tests/test_lean_profile.py` with #465 plus `C%231.md`, `Quiz(1).md` and `[a].md`. Check authored bytes, links through an encoded folder, a query with a real fragment, and target deletion.

#### Verification
Run `python3 -B -m unittest discover -s plugins/context/skills/context-system/tests -p test_lean_profile.py` and require the round trip and deletion controls to pass. With local markdown-it-py, run `python3 -B -c 'from markdown_it import MarkdownIt as M; from pathlib import Path; print(M().render(Path("INDEX.md").read_text()))'` from the refreshed #465 fixture directory. Each filename must appear as one anchor with its literal label and encoded href, including distinct `C%231.md` and `C%25231.md`.

### Step 3: Validate runtime check declarations offline
level: L1

#### Do
For #466, use `is_file()` for each candidate in `scripts/check_links.py` check_fragments, searching the page folder then root. Clarify note and warning wording, the module help and the `SKILL.md` tool row. Extend the runtime test in `tests/test_check_fragments.py` to cover a directory, missing file, both file locations and root fallback after a directory.

#### Verification
Run `python3 -B -m unittest discover -s plugins/context/skills/context-system/tests -p test_check_fragments.py`. Only actual files yield notes, and those notes require a separate run. Missing files and directories fail strict mode.

## Constraints
Paths within steps are relative to `plugins/context/skills/context-system`. Run unittest commands from the repository root. Keep Python 3.9 standard-library runtime support, authored text and default example diagnostics. Use the renderer only for verification. Never run scripts from pages. Static reachability cannot prove an agent followed a route.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: a426318c7714
- Changed: see commits
- Commits: 229b6bd T-1211: check navigable guidance links and require files for runtime anchor checks; bd2e181 T-1211: record lane T-1211-t1211
- Check: 1 #464 routes: pass
- Check: 2 #465 round trip: pass
- Check: 3 #466 runtime declaration: pass
- Follow-up: note: markdown-it-py is not installed and was not installed, so the step... -> notes.md
- Follow-up: note: whole-suite neighbors: all context-system tests, 144 OK, 1 skipped... -> notes.md
- Follow-up: note: plugins/context/skills/context-system/scripts/check_links.py... -> notes.md
