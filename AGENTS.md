# Repository guidance

## What this repository is

Seven peer plugins for Claude Code and Codex: SDLC, Context (formerly Progressive Context), design, dev-tools, brand-design, rsi and code-projects. `CLAUDE.md` imports this file for Claude Code. Paths and shell commands here are relative to the repository root.

## Shared rules

Read [the maintainer guide](docs/references/maintainer-guide.md) before any change; each section moved there whole: [Purpose and ownership](docs/references/maintainer-guide.md#purpose-and-ownership), [Map and how work is done here](docs/references/maintainer-guide.md#map-and-how-work-is-done-here), [Read for the task](docs/references/maintainer-guide.md#read-for-the-task), [Authoritative sources](docs/references/maintainer-guide.md#authoritative-sources).
Read the scoped guidance (`plugins/<name>/AGENTS.md`) before editing that plugin; do not assume the host loaded it automatically.

## Shared invariants

- Preserve user changes and concurrent work. Do not edit or move runtime scripts while a role or benchmark is using them.
- Use self-contained handoffs for delegated roles. A full-context fork needs a stated reason and does not establish independent review.
- Model and effort defaults are user decisions. Preserve them unless the user authorizes a change.
- Scope host-specific flags, tool behavior, and permission claims explicitly. Claude hook enforcement does not imply Codex enforcement.
- Keep one authoritative location for each fact. Update the affected contract and reference when behavior changes; avoid copying tables into this file.
- Distinguish intended, implemented, checked, and reusable behavior. Bind evidence to the material actually assessed.
- Stop only processes owned by the task. Scope formatting and fixes to relevant files; preserve unrelated worktrees, branches, and stashes.
- Publishing and external writes follow the user's authorization. Existing authorization remains valid; do not invent an additional approval step.

## Checks

[Validation proportional to the change](docs/references/maintainer-guide.md#validation-proportional-to-the-change) and [Completion](docs/references/maintainer-guide.md#completion).

<!-- sdlc:routes:start v1 sha256:dd2a4048c3c2 -->
## Folder routes

- `.sdlc/`: [CONTEXT.md](.sdlc/CONTEXT.md) first; [INSTRUCTIONS.md](.sdlc/INSTRUCTIONS.md) before working there
- `.sdlc/messages/`: [CONTEXT.md](.sdlc/messages/CONTEXT.md) first
- `docs/`: [CONTEXT.md](docs/CONTEXT.md) first; [INDEX.md](docs/INDEX.md) to find a file; [CONTRIBUTING.md](docs/CONTRIBUTING.md) before adding or changing a file there
- `docs/goals/`: [CONTEXT.md](docs/goals/CONTEXT.md) first; [INDEX.md](docs/goals/INDEX.md) to find a file
- `docs/kpi/`: [CONTEXT.md](docs/kpi/CONTEXT.md) first; [INDEX.md](docs/kpi/INDEX.md) to find a file
- `docs/other/`: [CONTEXT.md](docs/other/CONTEXT.md) first
- `docs/planning/`: [CONTEXT.md](docs/planning/CONTEXT.md) first; [INDEX.md](docs/planning/INDEX.md) to find a file
- `docs/planning/generative-constructs/`: [CONTEXT.md](docs/planning/generative-constructs/CONTEXT.md) first; [INDEX.md](docs/planning/generative-constructs/INDEX.md) to find a file
- `docs/planning/repo-onboarding/`: [CONTEXT.md](docs/planning/repo-onboarding/CONTEXT.md) first; [INDEX.md](docs/planning/repo-onboarding/INDEX.md) to find a file
- `docs/references/`: [CONTEXT.md](docs/references/CONTEXT.md) first; [INDEX.md](docs/references/INDEX.md) to find a file
- `docs/reports/`: [CONTEXT.md](docs/reports/CONTEXT.md) first
- `docs/reports/supervisor-live-run/`: [CONTEXT.md](docs/reports/supervisor-live-run/CONTEXT.md) first
- `docs/specs/`: [CONTEXT.md](docs/specs/CONTEXT.md) first; [INDEX.md](docs/specs/INDEX.md) to find a file
- `docs/specs/doc-standards/`: [CONTEXT.md](docs/specs/doc-standards/CONTEXT.md) first; [INDEX.md](docs/specs/doc-standards/INDEX.md) to find a file
- `docs/specs/generative-constructs/`: [CONTEXT.md](docs/specs/generative-constructs/CONTEXT.md) first; [INDEX.md](docs/specs/generative-constructs/INDEX.md) to find a file
- `docs/specs/new-skills/`: [CONTEXT.md](docs/specs/new-skills/CONTEXT.md) first; [INDEX.md](docs/specs/new-skills/INDEX.md) to find a file
- `docs/specs/repo-onboarding/`: [CONTEXT.md](docs/specs/repo-onboarding/CONTEXT.md) first; [INDEX.md](docs/specs/repo-onboarding/INDEX.md) to find a file
- `docs/specs/sdlc/`: [CONTEXT.md](docs/specs/sdlc/CONTEXT.md) first; [INDEX.md](docs/specs/sdlc/INDEX.md) to find a file
- `docs/work/`: [CONTEXT.md](docs/work/CONTEXT.md) first
- `docs/work/evals/`: [CONTEXT.md](docs/work/evals/CONTEXT.md) first
- `docs/work/proposals/`: [CONTEXT.md](docs/work/proposals/CONTEXT.md) first
<!-- sdlc:routes:end -->
<!-- sdlc:managed:start v4 sha256:f11a98ce788b -->
## Documents

Read [the docs contract](docs/CONTEXT.md) before adding or moving a document.

Managed by SDLC onboard, template 4.

Where this block and the repository's own guidance differ, the repository's guidance wins.

## Work records

`docs/work/` holds SDLC tickets and their task plans (plan docs under review go to `docs/planning/`); run records live in the git-ignored `.sdlc/runtime/tasks/<folder>/`, and a closed ticket keeps only its `handoff.md` with its `## Outcome`.

- Pick the lane first with `steps.py lane <task dir>` (in the plugin's `scripts/` folder): `solo` is the default for ticket levels L1 and L2, `/sdlc:fix` runs only when asked or when the lane script prints `fix`, and the full chain (`/sdlc:chain`) needs a stated reason (an L4 or L5 step, a merge step, or cross-cutting scope). Roles launch with `run.sh`. Do not spawn another plugin's builder, planner, or reviewer agent in their place.
- Worktrees: lanes live in `../<repo>.worktrees/` (`wtroot.py root`, in the plugin's `scripts/` folder). Lane open, the solo and verifier runs in a lane, land and close write `.git` or the lane tree outside the checkout, so under Codex run them with full access, not the `workspace-write` sandbox.
- Several hosts in one repo (Claude Code, Codex, Pi): one factory writes main; a worker writes only its locked lane, commits nothing, and runs `lanes.py ready` when done (the Lanes section of the plugin's `AGENTS.md`).
- Handoff files follow the `sdlc:handoff-format` skill.
- Tickets are created, closed, and archived through the `sdlc:ticket` skill.
- `docs/work/ROADMAP.md` is generated. Do not edit it by hand.
- `.sdlc/messages/` is a local mailbox. Never commit it; a `.gitignore` line for it is advised.
- Do not move or rewrite a finished run record. Write no loose file at the top of `.sdlc/` or the project root: notes go to `docs/work/NOTES.md`, an answer to another agent goes by `messages.py send`. The `.sdlc/INSTRUCTIONS.md` Folder layout lists what may sit at the top; `tickets.py check` warns on anything else and `tickets.py tidy` moves it into `docs/work/archive/`.
<!-- sdlc:managed:end -->
