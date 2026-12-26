---
name: ask
description: "Ask every open question and blocker found in the thread, tickets, runs and notes, in AskUserQuestion rounds. NOT for questions nobody raised. Use before a long unattended run."
argument-hint: "[<topic|task-dir>]"
allowed-tools: Read, Grep, Glob, Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py:*), Bash(git log:*), Bash(git status:*), Bash(ls:*), AskUserQuestion
---

**Codex host:** Before following this workflow, read the Codex adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` and apply its tool, argument, path, and process translations. AskUserQuestion becomes the host's question mechanism. Claude Code follows the workflow below directly.

Arguments: `$ARGUMENTS` (a topic, or a task dir such as `.sdlc/tickets/<slug>/`; empty means the whole session and the current task).

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<topic\|task-dir>` | A topic, or a task dir that narrows what is reported | the whole session and the current task | `.sdlc/tickets/add-retry/` |

## 1. Sweep

Collect every item that needs the person, and cite where each came from. Look in:

- **The conversation:** a question asked and never answered, a decision deferred, an assumption stated and not confirmed.
- **The task folder:** `(gap: ...; default: ...)` lines in the handoff `## Intent`, unanswered `## Plan review` entries, builder `## Notes`, a verifier `fail` or `## For the next attempt`, filer `decide:` follow-ups.
- **Tickets and notes:** tickets with status `blocked` or a `## Deferred` note, and the notes file (`notes.md` in `.sdlc/`, `.sdlc/notes/notes.md` with `layout: topics`, `docs/work/NOTES.md` with `work_root: docs/work`).
- **Run results:** a failed, interrupted, or `inherited red` result.
- **External blockers the thread names:** a rate or weekly limit, a missing credential, a permission denial, a failing check.

Run the searches before you ask anything; the conversation alone is not the sweep. Run every command from the repository root, never from the task dir: root and ticket paths come from the project settings (the block in the root `AGENTS.md`, else `.sdlc/config`), and a supplied task dir only narrows what is reported.

- `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc blockers` lists open tickets with status `blocked` or a `## Deferred` note in whatever layout the repo uses (flat, `ticket_root: tickets`, or `layout: topics`), never a closed or done one. With a task dir add `--scope <task dir>`. Read each hit. `none` means no ticket qualifies. A `not a ticket root` refusal (or a `.sdlc` that does not exist) means the repo has no tickets: note `no tickets` and go on with the other searches, it is not an error. An error naming a missing ticket directory under a real root is a finding to report, not `Nothing open.`.
- `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py --root .sdlc sweep` lists every file to inspect, one `<kind> TAB <path>` line each, in whatever layout the repo uses. With a task dir add `--scope <task dir>`. It leaves out closed tasks, superseded steps and results a newer run replaced, so do not grep for more. Read every listed file:
  - `handoff`: unresolved `gap:` lines in `## Intent` and unanswered `## Plan review` entries. A ticket with status `ready` can hold one, and `blockers` does not list it.
  - `result`: the third field is its verdict or status. Look for a `## Verdict` of `fail`, a status of `blocked` or `inherited red`, a first line starting `blocked:`, and open questions in `## Notes` or `## For the next attempt`.
  - `notes`: open entries. With a task dir, only the entries that name that task. `missing` means the repo has no notes file yet.

  Exit 1 with a `task_paths.py:` line on stderr is a lookup error: report it as a finding, never as `Nothing open.`. The exception is `state root does not exist`, the `no tickets` case above.

Never invent an item. Drop one already answered or made stale since it was raised. If both commands ran without a lookup error, every listed file was read and nothing qualifies, say `Nothing open.` and stop.

## 2. Reason the options

For each item write 2 to 4 distinct options. Each option's description carries its consequence in one line: cost, risk, and what it unblocks. Put an option first marked `(Recommended)` only when evidence in the thread or repo supports it, and name that evidence in the description; otherwise leave the options unranked. Use the `preview` field when options are code, config, or layout to compare.

## 3. Ask in rounds

AskUserQuestion takes 1 to 4 questions per call, so ask in rounds of at most 4 questions, one call per round, in sequence within the same turn. Ask up to 5 rounds, 20 items in all. Rank every item first: blockers before nice-to-decide items, then the highest stakes first. Fill round 1 with the top 4, round 2 with the next 4, and so on, so the most consequential items are always asked earliest. With more than 20 items, ask the 20 most consequential and name the rest in the first round's framing ("20 of 27 open").

Each round's framing says where it stands ("round 2 of 3, 8 items still open"). Header chips are at most 12 characters, each option label is 1 to 5 words, and each question holds one decision. Before each later round, re-check its items against the answers so far: skip an item an earlier answer settled or mooted, say so in one line, and drop a round that empties out. Do not ask a new question the answers raised unless it is a blocker, and then name it as an addition.

If AskUserQuestion is unavailable in this session (a headless run, for example), ask the same items as numbered plain-text questions, numbered 1 to N across all rounds in the same order, with the same options and consequences, then end the turn; say that it is plain text.

## 4. Take prose when an answer needs it

AskUserQuestion has no rich text field: the automatic "Other" box is plain text. When an item needs prose (a spec, a long answer, pasted content), say so in the question and include the option `Write it in chat`; choosing it ends your turn so the person can reply in full. For a long structured answer, offer to create a small file (for example under `.sdlc/` or `docs/`) for the person to edit, then wait. Never present the "Other" box as rich text.

## 5. Resolve

After the last round, record a decision where it belongs only when the person asked or a task folder clearly owns it (the handoff `## Intent` line or a line in the notes file). Then state in two lines what is now decided and what is unblocked. A declined question is recorded as declined, not asked again.

## Unattended

Headless (`SDLC_HEADLESS=1`, `SDLC_ROLE` set) or no person present: never call AskUserQuestion. List the open items and blockers as plain lines in the final report, each with its source and any stated default.

The shorter task-folder-only version of this sweep is `/sdlc:open-questions`.
