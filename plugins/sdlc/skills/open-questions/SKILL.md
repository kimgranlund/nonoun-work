---
name: open-questions
description: "Clear a task's loose ends (open questions, unconfirmed defaults) in one AskUserQuestion round at close. NOT before a task starts (/clarify) or for filing (/ticket)."
argument-hint: "[<task-dir>]"
allowed-tools: Read, Grep, Glob, Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py:*), AskUserQuestion
---

**Codex host:** Read and apply `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` if available, else host questions.

Arguments: `$ARGUMENTS` (a task dir such as `<work root>/<slug>/`, the work root being `.sdlc` by default and `docs/work` with `work_root: docs/work`; empty means the current task).

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<task-dir>` | The task dir to scan | the current task | `.sdlc/add-retry/` |

## 1. Collect

Run from the repo root. Without the plugin script, read the supplied handoff and available results directly. Report incomplete coverage.

`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py --root .sdlc sweep --scope <task dir>` uses project settings. Read the first two tab-separated fields (kind and path). Ignore trailing status fields. Default to the current task dir. Omit `--scope <task dir>` only when no task is current to scan all open tasks. Read all `handoff` and `result` paths (newest results per role), ignore `notes`. Report lookup errors and stop.

Scan for items still open:

- `(gap: ...; default: ...)` lines in the task handoff's `## Intent`, written by the /clarify flow.
- `## Plan review` entries in the task handoff that are still unanswered.
- Builder `## Notes`, verifier `## For the next attempt`, and, when /file ran, filer output in the listed results that ask for a user decision.
- Group unasked `decide:` follow-ups into one choice of one ticket or none. Use the close preview for tickets (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py close <slug> --dry-run`, add `--filer` after /file). The host may request permission for this preview. For drafts or unavailable previews read verifier Notes and any filer output directly.
- Unanswered questions from this session and unresolved user choices in Intent or the linked design. Skip planning defaults needing no user decision.

Ground every item in something actually raised, and note where. Do not invent items.

Check against project files, code and replies. Drop settled items and anything already asked in /file's publishing round.

## 2. Nothing open

If no item qualifies, say `Nothing open.` only after a complete scan. Otherwise report the missing sources. Stop.

## 3. Ask once

Make exactly ONE AskUserQuestion call: 1 to 4 questions, each with 2 to 4 options.

- Put an option first, marked `(Recommended)`, only where a default or lean was actually stated (the `default:` of a gap line, or a stated lean in the source). Otherwise leave the options unranked.
- More than 4 items: ask the 4 most consequential and name the count of the rest in the question framing ("4 of 7 open; 3 minor left").
- Under /chain 7 (its close-out), the /file decide and publish questions ride in this same call and take two of the four slots, leaving two for the other items.
- Never a second round in the same turn.

## 4. Resolve

Report one line per item with decision and destination (handoff, ticket or step). Leave files untouched. Mark declines and skips and do not repeat them this session.

## Unattended

Headless (`SDLC_HEADLESS=1`, `SDLC_ROLE` set) or no person: never ask. List open items with sources and stated defaults, or apply section 2.

## Example

Good: one call, two questions. "Retry budget for the fetch step?" with options `3 (Recommended)`, the gap default, and `5`; "Keep the legacy flag?" with `Keep` and `Drop`, unranked because nobody stated a lean.

Bad: asking "Anything else you want changed?" (not grounded in a raised item), marking an option recommended with no stated default, or asking again a question the user declined earlier.

For a sweep that also covers blockers and reasons its options, use `/sdlc:ask`.
