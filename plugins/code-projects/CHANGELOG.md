# Changelog

The code-projects plugin, newest first.

## [Unreleased]

## [0.6.0] - 2027-01-02

Released in marketplace 1.0.103.

### Fixed

- Project transfers pair each open thread with its branch and give each checkout a separate directory. (T-1659)
- A new project routes readers to the approved instructions, operating facts, owners and status. GitHub label commands include the label name. (T-1671)
- The transfer guide links directly to the current Codex instructions for AGENTS.md. (T-1673)

## [0.5.2] - 2026-12-31

Released in marketplace 1.0.101.

### Added

- The README now shows how to install the released plugin on Claude Code and Codex. (T-1593)

### Changed

- The instructions guide links to a separate checklist for setting up pull requests and CI. (T-1598)

## [0.5.1] - 2026-12-29

Released in marketplace 1.0.98.

### Fixed

- Workflow reviews now name a fallback when Opus built the change. Fresh sessions can follow the pickup prompt to the unfinished-work brief (T-1464)

## [0.5.0] - 2026-12-25

### Added

- `memory`: an optional, read-only milestone review (`references/milestone-review.md`) sorts project lessons into local facts, duplicates of known issues and new proposals, with a compact record, three synthetic worked examples, privacy rules applied before sharing, publication only within the person's authorization, and source proposals tracked apart from consolidated tickets with filed, implemented and verified outcomes (T-1118, #309).
- `instructions`: a project sets up standing owner threads beside its goal threads. `references/owner-threads.md` says which owners to start with, their rules and a template with examples, who keeps the words and knowledge, and how a project can choose local checks instead of CI on every PR (T-1308)
- `instructions`: threads work from complete briefs and return results with proof. `references/agent-work.md` holds the rules, each with what enforces it, and a brief and a result template with examples (T-1309)

### Changed

- `context`: the reference check resolves one profile for setup and validation. Only an affirmative declaration counts (a negated, quoted or pointer mention of a profile declares nothing); an existing repository that names no profile keeps its layout, with routes and inventories still checked and no file proposed; a new one without entry files gets the full layout; a nearer folder's declaration owns its subtree and is reported as an override; and two different declarations for one folder exit 2 with both lines named and nothing written (T-1132, #332).
- `context`: the reference check (`tests/check_context.py`) reads a marked generated inventory's rows only from its `generated:begin`/`generated:end` block, as Context's `refresh_inventory.py` writes it, and compares them with the files its source matches. An authored link outside the block is route-checked but is no longer a row, a generated row moved out of the block is reported missing, and malformed markers fail with the path (T-1131, #331).
- `context` and `memory` follow the repository's context profile: explicit local conventions first, then the declared profile (the lean repository profile from `context:context-system`), then the full layout. Neither requires a root `INDEX.md` or `CONTEXT.md` for a lean repository; completeness applies only to generated inventories; refresh keeps authored indexes; a memory-off fact goes to the existing designated Facts home, and an ambiguous home is asked about first. Conflicts are named, never migrated. `tests/` adds lean and full fixtures with a stdlib route check (T-1117, #308).
- `instructions`: one writing thread by default, with conditions for a second; every change of behaviour, also in the Quick lane, gets an independent review in a fresh context on another model; a person approves a change that loosens a shared test, threshold, golden file or check script. `memory` says when to start a fresh thread and what to write down first (T-1309)

## [0.3.0] - 2026-12-18

### Added

- `instructions`: setup creates a pinned Project status page with Waiting on you first (section 15, `references/status-page.md`), a report-only daily digest that flags a missing or stale page, and a `waiting-on-<login>` label on PRs the merge gate holds for the person; the person tier names the part of a file that needs them. `memory` and `context` carry the matching audit step and route-test question (#238, closes #236 and #237).

## [0.2.1] - 2026-12-17

### Changed

- Trimmed the `context`, `instructions` and `memory` descriptions to 899 model-visible characters in total (was 1947), front-loading the trigger and keeping each NOT clause; no skill was made user-only (T-1078).

## [0.2.0] - 2026-12-17

### Added

- First release in this marketplace: `instructions`, `memory` and `context` for setting up and running a Claude Code project, with Claude Code and Codex manifests. Imported from code-projects 0.2.0; `instructions` sections 9, 13 and 14 moved whole to `references/` for the skill size limit, each description gained use-when and NOT clauses, and `instructions` gained one line saying a repository's own process (for example `sdlc`) wins (T-1053). Released in marketplace 1.0.53.
