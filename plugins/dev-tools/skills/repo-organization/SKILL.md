---
name: repo-organization
description: "Review repository organization, trace hidden consumers and plan a safe reorganization. Use for a read-only assessment or to resume explicitly approved migration phases."
disable-model-invocation: true
user-invocable: true
---

# Repository organization

Start with the change a maintainer wants to make. If the question is broad, trace one common edit and one high-risk delivery path. Use those traces to decide whether moving anything would help.

## Choose the scope

- **Review or plan** (default). Read files and metadata. Return the map and plan in the response. Do not write reports, install dependencies, build, run tests or change refs. The one file you may write is the saved list of phase 0, outside the repository.
- **Execute** only the phases the user authorized. “Proceed with phases 0 and 1” permits mapping and baseline work. Stop before moving files. When a later phase is authorized and phase 1 left no baseline, say so and ask to establish it first. Never move files without one. For a continuation, verify the last checkpoint against the current tree before resuming.

Read the root instructions and applicable nested guidance. Identify the default branch, revision under review, local differences, worktrees, open changes and concurrent owners where available. Distinguish live remote evidence from cached refs. Record unknowns. Never infer ownership from a branch name or clean status. Before writes confirm an assigned checkout and branch, recheck tips and inspect scripts for side effects. Stop conflicting work without disturbing it. Leave private artifacts, releases, deployments, external services and automation untouched. This skill grants no push, publication or merge permission.

## Phase 0: Trace what depends on what

Sketch the current tree at the level of ownership boundaries. Identify editable sources, derived copies, shared assets, applications, libraries, docs, tests, packaging and delivery surfaces. For each consequential edge show:

| Source → consumer | How it resolves | Evidence | Breakage and detection |
| --- | --- | --- | --- |
| Test fixture → public download | Build copies a literal path relative to the working directory | Cite both the copy site and the link or route | A fixture move breaks delivery. Compare the published path and bytes against the source. |

Replace the example with observed paths and symbols or lines. Trace both directions. Start at an entry point and follow it to an output, then work back from a public contract to its producer. Search beyond imports for globs, aliases, test discovery, working directories, case-sensitive paths, URLs, generated indexes and scripts that read files as data. Check indirect consumers before calling a file dead. Mark suspected edges separately.

### List the mentions of what will move

**A small repository** needs no script. If every hit fits on one screen and you work alone, run `git grep -n -F -e "guide.md" --` at the root for each basename. Check untracked files, ignore rules and agent settings too. Before moving, repeat these checks and confirm ownership.

**Otherwise** read existing move maps, indexes and link checks and note their coverage. From the skill folder with Git and Python 3.9+, substitute your checkout and paths. Use a fresh private folder outside the repository for all examples (here `~/moves`).

```sh
python3 scripts/path_mentions.py --repo ~/moves/repo --limit 0 src/legacy > ~/moves/first.txt
```

It finds literal repository paths plus imports, relative paths, shorthand and matching patterns it can resolve. References within a moved folder without a full path are counted only. Each row gives one file, first line numbers and a count of remaining hits. Each kind names what detects a break. Name the project's folders of old records with `--records 'docs/work/**'`, and files outside Git that may use the path with `--also <file or folder>`. A kind shows 40 rows, `--limit 0` shows all.

| Kind | What to do with it |
| --- | --- |
| Rule that forbids or ignores, search pattern | Nothing notices a break. Write down which files each one matches now, and compare after the move. |
| File outside Git | Repair it by hand in every checkout. No commit does it. |
| Public address | Keep it or redirect it. List which address leads to which folder before the move. |
| Text for agents and people | Repair it in the same change. Run the project's link check, if it has one. |
| Path in settings or scripts | Run the command, or open the page, once after the move. |
| Import | The build or a test notices. |
| Old record | Leave it as it is. |

By hand, because the script cannot do it:

1. Open each row marked `?` and keep or drop it. The reason stands behind it, for example a common word. A top-level name such as `docs` brings many: the same name in another folder, or in a longer word.
2. Go through `NOT READ` at the end of the output: binary files, paths that code puts together, relative paths that lead out of the moved files. Name what stays unknown in your answer.
3. Read `WHO ELSE IS THERE` and ask the owners. A folder that nobody has changed can still be in use, so never report it as unused.

Before each approved phase that moves files, preserve the first scan. Run `python3 scripts/path_mentions.py --repo ~/moves/repo --limit 0 --since ~/moves/first.txt src/legacy` with the same paths and options, without redirection. Retrace changes and ask each affected owner before proceeding.

### Judge what you found

Assess navigation and onboarding, ownership and coupling, duplication, shared versus product-specific code, build isolation and verification. Rate relevant areas healthy, friction, high risk or unknown. Tie each rating to evidence and a consequence. Check whether types, lint, unit tests and browser suites catch different failures. Look for repeated builds and suites that can silently collect zero tests.

## Phase 1: Prove a move can be checked

In review mode **propose** the following checks. In execution mode establish them before any moves.

1. Pin the agreed reference revision, toolchain, inputs and commands. Use isolated, disposable output locations in the assigned checkout. Keep the reference manifest outside regenerated directories. Never clean a shared tree or run a publishing command to obtain a baseline.
2. Compare what is delivered, not only what the checks say. Start with the project's own list or check of its output, if it has one: run it, and note what it covers. For the rest use `scripts/compare_outputs.py` as described in [before and after a move](references/before-and-after.md). Store three consecutive fresh builds before the move where feasible, two at the least, so that files which change with each build are known. A missing file fails even if the count stays constant. Investigate unexplained drift before proceeding. Record any limits on repeatability.
3. For variable output name the volatile fields and justify each exclusion. Compare stable properties such as exports, route sets or rendered links. For a project without build artifacts the same script compares the files, the links in documents and the collected tests. Add representative calls, exit codes or API contracts. Never invent a build requirement.
4. Map each material risk to the cheapest check that detects it. Identify a negative control, such as removing a path from a disposable manifest. During execution run the control on a disposable copy and confirm the check rejects the intended defect. If unsafe, report the gap. Reuse a build only when inputs match. Preserve distinct coverage and specify when the full suite is needed.
5. List the uses that no build covers, by hand or from the list of mentions, and say for each: tried, not tried or cannot try. Open moved files that people open in the program that shows them. The steps are in the same reference.

## Return a decision

Lead with the most consequential finding and the first useful action. Include the revision, evidence map, ratings, compact current and proposed trees, and what should stay put. If the simplest safe choice is to keep the tree, say why and skip speculative moves.

Rank alternatives by impact, effort and risk. Order phases after 1 by dependency, keeping each independently functional. For each give the affected paths and consumers, prerequisites, expected differences, check commands with working directory, pass criteria, rollback and checkpoint. Separate moves from behavioral changes. Distinguish commands proposed, run, skipped and failed. End a review here.

## Carry out approved moves

Change one boundary and its consumers together. Repeat all applicable phase 1 checks. Resolve links both to and from moved files relative to their new locations. Store a fresh build if the project produces one. Otherwise store the files, document links and collected tests. Compare the result with the original baseline and any explicitly accepted differences. Name the uses that were not tried in your report. Stop on unexplained drift, lost coverage or ownership changes. Keep the failing evidence. Never refresh a baseline to hide a failure. Roll back only your own scoped changes when authorized.

After each phase report the revision, paths changed, baseline location, accepted differences, checks and results, remaining risks and next authorized step. On resume repeat only checks whose evidence is missing or invalidated by changed inputs. Finish with the resulting tree and any outstanding decisions.
