---
name: repo-organization
description: "Review repository organization, trace hidden consumers and plan a safe reorganization. Use for a read-only assessment or to resume explicitly approved migration phases."
disable-model-invocation: true
user-invocable: true
---

# Repository organization

Start with the change a maintainer wants to make. If the question is broad, trace one common edit and one high-risk delivery path. Use those traces to decide whether moving anything would help.

## Choose the scope

- **Review or plan** (default). Read files and metadata. Return the map and plan in the response. Do not write reports, install dependencies, build, run tests or change refs.
- **Execute** only the phases the user authorized. “Proceed with phases 0 and 1” permits mapping and baseline work. Stop before moving files. When a later phase is authorized and phase 1 left no baseline, say so and ask to establish it first. Never move files without one. For a continuation, verify the last checkpoint against the current tree before resuming.

Read the root instructions and applicable nested guidance. Identify the default branch, revision under review, local differences, worktrees, open changes and concurrent owners where available. Distinguish live remote evidence from cached refs. Record unknowns. Never infer ownership from a branch name or clean status. Before writes confirm an assigned checkout and branch, recheck tips and inspect scripts for side effects. Stop conflicting work without disturbing it. Leave private artifacts, releases, deployments, external services and automation untouched. This skill grants no push, publication or merge permission.

## Phase 0: Trace what depends on what

Sketch the current tree at the level of ownership boundaries. Identify editable sources, derived copies, shared assets, applications, libraries, docs, tests, packaging and delivery surfaces. For each consequential edge show:

| Source → consumer | How it resolves | Evidence | Breakage and detection |
| --- | --- | --- | --- |
| Test fixture → public download | Build copies a literal path relative to the working directory | Cite both the copy site and the link or route | A fixture move breaks delivery. Compare the published path and bytes against the source. |

Replace the example with observed paths and symbols or lines. Trace both directions. Start at an entry point and follow it to an output, then work back from a public contract to its producer. Search beyond imports for globs, aliases, test discovery, working directories, case-sensitive paths, URLs, generated indexes and scripts that read files as data. Check indirect consumers before calling a file dead. Mark suspected edges separately.

Assess navigation and onboarding, ownership and coupling, duplication, shared versus product-specific code, build isolation and verification. Rate relevant areas healthy, friction, high risk or unknown. Tie each rating to evidence and a consequence. Check whether types, lint, unit tests and browser suites catch different failures. Look for repeated builds and suites that can silently collect zero tests.

## Phase 1: Prove a move can be checked

In review mode **propose** the following checks. In execution mode establish them before any moves.

1. Pin the agreed reference revision, toolchain, inputs and commands. Use isolated, disposable output locations in the assigned checkout. Keep the reference manifest outside regenerated directories. Never clean a shared tree or run a publishing command to obtain a baseline.
2. For deterministic builds compare three consecutive fresh builds where feasible. Compare the union of relative paths first, then content hashes for shared paths. Report added, missing and changed files separately. A missing file fails even if the count stays constant. Investigate unexplained drift before proceeding. Record any limits on repeatability.
3. For variable output name the volatile fields and justify each exclusion. Compare stable properties such as exports, route sets or rendered links. For a project without build artifacts use representative calls, exit codes, API contracts or test collection. Never invent a build requirement.
4. Map each material risk to the cheapest check that detects it. Identify a negative control, such as removing a path from a disposable manifest. During execution run the control on a disposable copy and confirm the check rejects the intended defect. If unsafe, report the gap. Reuse a build only when inputs match. Preserve distinct coverage and specify when the full suite is needed.

## Return a decision

Lead with the most consequential finding and the first useful action. Include the revision, evidence map, ratings, compact current and proposed trees, and what should stay put. If the simplest safe choice is to keep the tree, say why and skip speculative moves.

Rank alternatives by impact, effort and risk. Order phases after 1 by dependency, keeping each independently functional. For each give the affected paths and consumers, prerequisites, expected differences, check commands with working directory, pass criteria, rollback and checkpoint. Separate moves from behavioral changes. Distinguish commands proposed, run, skipped and failed. End a review here.

## Carry out approved moves

Change one boundary and its consumers together. Check behavior against the original baseline and any explicitly accepted differences. Stop on unexplained drift, lost coverage or ownership changes. Keep the failing evidence. Never refresh a baseline to hide a failure. Roll back only your own scoped changes when authorized.

After each phase report the revision, paths changed, baseline location, accepted differences, checks and results, remaining risks and next authorized step. On resume repeat only checks whose evidence is missing or invalidated by changed inputs. Finish with the resulting tree and any outstanding decisions.
