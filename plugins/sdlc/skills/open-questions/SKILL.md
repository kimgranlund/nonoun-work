---
name: open-questions
description: "Clear a task's loose ends (open questions, unconfirmed defaults) in one AskUserQuestion round at close. NOT before a task starts (/clarify) or for filing (/ticket)."
argument-hint: "[<task-dir>]"
allowed-tools: Read, Grep, Glob, Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py:*), AskUserQuestion
---

**Codex host:** Before following this workflow, read the Codex adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` and apply its tool, argument, path, and process translations. Claude Code follows the workflow below directly.

Arguments: `$ARGUMENTS` (a task dir such as `<work root>/<slug>/`, the work root being `.sdlc` by default and `docs/work` with `work_root: docs/work`; empty means the current task).

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<task-dir>` | The task dir to scan | the current task | `.sdlc/add-retry/` |

## 1. Collect

Run this from the repository root, never from the task dir: root and result paths come from the project settings (the block in the root `AGENTS.md`, else `.sdlc/config`), and the task dir only narrows what is listed.

`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py --root .sdlc sweep --scope <task dir>` lists every file to read, one `<kind> TAB <path>` line each, in whatever layout the repo uses; with no argument, pass the current task's dir. Without `--scope` the sweep lists every open task, so drop it only when no task is current. Builder, verifier and filer results sit in the records dir, not beside the handoff, and the sweep lists only the newest of each. Read every `handoff` and `result` line it prints (ignore `notes`). Exit 1 with a `task_paths.py:` line on stderr is a lookup error: report it, never `Nothing open.`.

Scan for items still open:

- `(gap: ...; default: ...)` lines in the task handoff's `## Intent`, written by the /clarify flow.
- `## Plan review` entries in the task handoff that are still unanswered.
- Builder `## Notes`, verifier `## For the next attempt`, and, when /file ran, filer output in the listed results that ask for a user decision.
- The `decide:` follow-ups that the close dry run (`tickets.py close <task> --dry-run`) lists from the verifier `## Notes`, and from the filer output only when /file ran, when they were not asked about yet: one question, which one becomes the one ticket, or none.
- Questions raised earlier in this session that got no answer.

Ground every item in something actually raised, and note where. Do not invent items.

Drop stale items: anything already asked in /file's own publishing round, or settled since it was raised.

## 2. Nothing open

If no item qualifies, report one line, `Nothing open.`, and stop.

## 3. Ask once

Make exactly ONE AskUserQuestion call: 1 to 4 questions, each with 2 to 4 options.

- Put an option first, marked `(Recommended)`, only where a default or lean was actually stated (the `default:` of a gap line, or a stated lean in the source). Otherwise leave the options unranked.
- More than 4 items: ask the 4 most consequential and name the count of the rest in the question framing ("4 of 7 open; 3 minor left").
- Under /chain 7 (its close-out), the /file decide and publish questions ride in this same call and take two of the four slots, leaving two for the other items.
- Never a second round in the same turn.

## 4. Resolve

After the answers, resolve each item by name: one line per item saying what was decided and where it lands (the handoff line, the ticket, the step). A declined or skipped question is recorded as declined and is not re-asked in this session.

## Unattended

Headless (`SDLC_HEADLESS=1`, `SDLC_ROLE` set) or no person present: never call AskUserQuestion. List the open items as plain lines in the final report, each with its source and any stated default, or say `Nothing open.`

## Example

Good: one call, two questions. "Retry budget for the fetch step?" with options `3 (Recommended)`, the gap default, and `5`; "Keep the legacy flag?" with `Keep` and `Drop`, unranked because nobody stated a lean.

Bad: asking "Anything else you want changed?" (not grounded in a raised item), marking an option recommended with no stated default, or asking again a question the user declined earlier.

For a sweep that also covers blockers and reasons its options, use `/sdlc:ask`.
