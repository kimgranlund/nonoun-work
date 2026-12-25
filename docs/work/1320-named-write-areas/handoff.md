---
id: T-1320
issue: 693
title: "sdlc: a project names its write areas, and a ticket sees when it crosses them"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1306]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1320-t1320
worktree: ../nonoun-work.wt/T-1320-t1320
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A project says once which parts it has (repository knowledge, design system, contracts, app code) and which of them take one writer at a time. A ticket that crosses parts is noticed when its lane opens.

## Context
The maintainer asked on 2026-12-24 whether writers should have fixed lanes, such as REPO, DESIGN-SYSTEM and APP, and approved this shape: named areas with default paths, where the ticket's own file list still decides. Fixed lanes are too strict inside an area (two app tickets with separate files can run together) and too loose across areas (one feature often needs an API, a component and a guide).

With `write_areas: on`, `lanes.py open` claims `Files:` and `Shared:`, refuses a path another open lane owns, and holds the number of writers to `max_writers:` (`docs/planning/sdlc/write-areas.md`). It knows nothing about parts of a project. So two tickets with separate files in the design tokens, or two database migrations, open side by side and break each other in meaning, not in files.

The areas to describe, each with a suggested rule:

| Area | Writes | Writers at once |
|---|---|---|
| Repository knowledge | entry files, routing, decisions, status | 1 |
| Design system | tokens, shared components, kits, UI and voice guides | 1 for tokens and shared parts, by file for separate components |
| Contracts | API shapes, database schema and migrations, shared types | 1, lands before the work that uses it |
| App code | features, inner parts of API and CLI | by file |
| Tooling and release | CI, build, dependencies, lockfiles, versions | 1 |
| Content (optional) | marketing pages, user guides, help text | by file |
| Tests and evals | shared fixtures, test setup, eval sets | 1 for the shared setup |

## Acceptance criteria
- [ ] 1. `.sdlc/config` takes `area:` lines, one per area: a name, an optional `alone`, and one or more globs, for example `area: contracts alone api/schema/** db/migrations/**`. A line without a glob, or a name used twice, is reported by `lanes.py open` with the line, and nothing is opened. Without any `area:` line, or with `write_areas:` off, every command prints and does what it did before.
- [ ] 2. In an area marked `alone`, a second writer lane is refused with the area and the open lane named, also when the files differ. Areas without the mark go by files, as today. Paths under `Shared:` and `shared_paths:` never count as writing in an area, and a lane that has landed or closed holds none.
- [ ] 3. A path that several areas match belongs to the one whose line comes first, and the documentation says so. A path that none matches goes by files.
- [ ] 4. `lanes.py open` prints the areas a ticket writes in. When there are two or more it adds one line that says so and suggests a split when the ticket is large. It never refuses for crossing areas alone.
- [ ] 5. `lanes.py claim` for a further file applies criterion 2 the same way.
- [ ] 6. `lanes.py list` shows the areas of each open writer lane.
- [ ] 7. `plugins/sdlc/references/worktrees.md` holds the table above in plain words with these rules: facts about a feature change in the ticket that changes the feature; the words on a button or in an error stay with the component or feature that shows them; a ticket that crosses areas is one writer when small, and otherwise split and landed in the order contracts, design system, app code, content; many readers and one writer per ticket.
- [ ] 8. `docs/planning/sdlc/write-areas.md` gets the rule in one line. This repository's own `.sdlc/config` gets no `area:` line in this ticket: the report proposes lines and shows, for the last 40 landed tickets, how many would have waited for them.
- [ ] 9. Each rule has a selftest case that fails without it, with the names written out in the case.

## Constraints
- Starts after release 1.0.88 (maintainer decision 2026-12-24).
- Out of scope: new agents or roles, owner threads (T-1308), writing the lines for a project during onboarding, and enforcing the landing order.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/lane_*.py`, `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/lanes_tests/**`, `docs/planning/sdlc/write-areas.md`
- Shared: `changelog.d/**`, `plugins/sdlc/references/worktrees.md`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md` (the line for `area:`)
