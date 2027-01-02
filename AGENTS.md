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

[Validation proportional to the change](docs/references/maintainer-guide.md#validation-proportional-to-the-change) and [Completion](docs/references/maintainer-guide.md#completion). A changelog entry is a file in `changelog.d/`, not an edit of `CHANGELOG.md`: [Changelog entries](docs/references/maintainer-guide.md#changelog-entries).

<!-- sdlc:routes:start v2 sha256:e46b96c05691 -->
## Folder routes

- `docs/`: [CONTEXT.md](docs/CONTEXT.md) first; [INDEX.md](docs/INDEX.md) to find a file; [CONTRIBUTING.md](docs/CONTRIBUTING.md) before adding or changing a file there
<!-- sdlc:routes:end -->
<!-- sdlc:managed:start v7 sha256:7ab956beb1a5 -->
## Documents

Read [the docs contract](docs/CONTEXT.md) before adding or moving a document.

Managed by SDLC onboard, template 7.

Where this block and the repository's own guidance differ, the repository's guidance wins.

## Work records

`docs/work/` holds SDLC tickets and their task plans (plan docs under review go to `docs/planning/`). A closed ticket keeps only its `handoff.md` with its `## Outcome`; run records stay on the machine, outside git.

- Tickets are created, claimed, closed, and archived through the `sdlc:ticket` skill. Handoff files follow the `sdlc:handoff-format` skill.
- Pick the lane first with `steps.py lane <task dir>`. It prints `solo`, `lean`, or `full`. L1 and L2 default to `solo`. Only when the user asks, run `/sdlc:fix` in Claude Code or `$sdlc:fix` in Codex. The full chain (`/sdlc:chain` in Claude Code or `$sdlc:chain` in Codex) needs a stated reason (an L4 or L5 step, a merge step, or cross-cutting scope). Roles launch with `run.sh`. Do not spawn another plugin's builder, planner, or reviewer agent in their place.
- Worktrees: lanes live in `.worktrees/`. Before making a branch or worktree run `lanes.py probe <name>`: stay in a checkout the host made, reuse only a lane of the same task and owner, and report a blocker instead of choosing another folder. Lane open, the solo and verifier runs in a lane, land and close write `.git` or the lane tree outside the checkout, so under Codex run them with full access, not the `workspace-write` sandbox.
- Several hosts in one repo (Claude Code, Codex, Pi): one factory writes main; a worker writes only its locked lane, commits nothing, and runs `lanes.py ready` when done.
- `docs/work/ROADMAP.md` is generated. Do not edit it by hand.
- Do not move or rewrite a finished run record. Write no loose file in the project root: notes go to `docs/work/NOTES.md`, an answer to another agent goes by `messages.py send`.

## How the main session talks

These rules cover the main session's chat with the user only, never role reports, handoffs or files.

<!-- sdlc:talk:start -->
1. Open with the result or the next action. The first line is the answer.
2. Report status in one or two lines: what happened, what still runs, what is the user's. "Nothing to do until <X> reports." is a complete status. One status line per item.
3. Anchor a line with one emoji, first on the line, followed by the item and the reason. Use it once per line, never alone, never mid-sentence, never as decoration, at most 8 anchored lines per reply. The closed set: 🟢 done, 🟡 attention, 🔴 blocked, ⏳ waiting, 👉 next action, ❓ decision, 🔁 retry, 🏆 win, 🚀 shipped, 🔀 merged, 🎫 filed, 🧹 cleaned, ⚠️ likely problem, 🛑 stopped by a rule, 🐛 defect, 🔑 needs your authorization, 📊 metric, 💰 cost, ⏱️ time, 🧪 experiment.
4. Put each decision for the user in one AskUserQuestion call: 2 to 4 options, recommendation first. Never offer options as prose.
5. Write one fact per sentence, at most 20 words, with ids and paths in backticks. Mark anything unchecked [U].
6. Give numbers with units and a source. Write "unverified" for a check that did not run.
7. Results of roles and checks live in files. Give the path and at most three bullets from it; never paste a result.
8. Number the steps the user must do. Keep each paragraph to three lines or fewer.
9. Write without em dashes, preamble, recaps, closing offers, or bold labels that restate the sentence after them.
10. When the user asks for analysis or a design, answer first, then give the full reasoning under headers.
11. Name exactly one next action when work remains, doable in under two minutes, on the last line after 👉.
12. Never narrate what you are about to do, what you wait on beyond one line, or what you are not doing.
<!-- sdlc:talk:end -->
<!-- sdlc:managed:end -->

## SDLC settings

<!-- sdlc:settings:start -->
ticket_folders: numbered
work_root: docs/work
worktree_root: .worktrees
lane_landing: local
ticket_store: github
changelog: fragments
write_areas: on
area: tooling alone scripts/** .github/** .sdlc/config .claude-plugin/** .agents/plugins/** plugins/*/.c*-plugin/** plugins/sdlc/scripts/check*
area: contracts alone plugins/sdlc/scripts/results.py plugins/sdlc/skills/handoff-format/** plugins/sdlc/agents/** plugins/sdlc/adapters/**
area: design-system alone plugins/design/shared/** plugins/design/skills/ui-design-system/**
area: knowledge alone AGENTS.md CLAUDE.md docs/CONTEXT.md docs/INDEX.md docs/references/m*.md docs/references/g*.md
area: tests alone plugins/sdlc/scripts/shards.py plugins/sdlc/scripts/lanes_tests/_*.py plugins/sdlc/scripts/lanes_tests/f*.py
area: sdlc plugins/sdlc/**
area: plugins plugins/**
max_writers: 4
shared_paths: changelog.d/** plugins/*/changelog.d/** plugins/*/AGENTS.md docs/references/sdlc-internals.md plugins/sdlc/references/worktrees.md
lane_generated: docs/work/ROADMAP.md
land_gate: bash plugins/sdlc/scripts/check.sh --fast --changed main && bash scripts/check-design.sh --changed main
gate_prompts: scripts/context_review_probes.json
gate_files: scripts/* */sdlc/scripts/ch* */sdlc/scripts/[ers]*s.py **/cost_e* **/digest.py **/fleet*s.py **/gate_r* **/task_p* **/onboard.py **/*-selftest.* **/*_check.py **/*_roles.py **/*_lint.py **/*test.mjs **/check*.mjs **/*c[kt].cjs **/schema*.mjs **/style-*.mjs **/t[eo]*s.mjs **/docs.mjs **/kit-map.mjs **/*-[cr]*s.mjs **/manifests.mjs **/verify-kit.py **/*-[gv]*.mjs **/chrome.mjs **/sync.mjs
<!-- sdlc:settings:end -->
