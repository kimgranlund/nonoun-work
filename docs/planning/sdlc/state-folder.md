---
status: accepted
owner: maintainer
---
# The `.sdlc` folder leaves git

Plan of 2026-12-25. The maintainer asked whether a project still needs `.sdlc/`, and wants it only where somebody chooses to run SDLC locally. The work starts after release 1.0.89.

The answer: a project does not need the folder, a machine that runs SDLC agents does. After this plan `.sdlc/` is no longer in git. It appears on a machine with the first command that has something to write, and git ignores it. A project that only has tickets and settings never sees it.

Contents: [Decisions](#decisions) · [What is in it today](#what-is-in-it-today) · [Where each part goes](#where-each-part-goes) · [Settings in AGENTS.md](#settings-in-agentsmd) · [The folder on a machine](#the-folder-on-a-machine) · [Moving a project](#moving-a-project) · [Tickets](#tickets) · [Left out](#left-out) · [Not known](#not-known)

## Decisions

By the maintainer on 2026-12-25:

1. Plan it now, build it after 1.0.89.
2. Working files stay in an ignored `.sdlc/` inside the project. Codex's standard sandbox writes only inside the project, so a folder elsewhere would need more access.
3. A moved project keeps a one-line `.sdlc/config` for a while, so that older versions refuse to start agents. A second command removes it. New projects never get it.
4. Settings live in the root `AGENTS.md`. The alternative was a file `sdlc.config` in the root. The price of this choice is that every agent reads the settings in every session, and that an edit of the text can break a protection. Both are handled below.

## What is in it today

In this repository: 70 MB, of which seven files with 37 KB are in git.

| Part | In git | Used for |
|---|---|---|
| `config` | yes | settings, 4,485 bytes |
| `CONTEXT.md`, `INSTRUCTIONS.md` | yes | how to work with tickets, generated |
| `by-hand.md` | yes | the same without the plugin, generated |
| `messages/CONTEXT.md` | yes | how to use the mailbox, generated |
| `messages/.gitignore` | yes | keeps messages out of git |
| `gate-ledger.jsonl` | yes | one line per full check of a merged state; `fanout.py` writes it and reads it back from the merged commit |
| `runtime/`, `messages/`, `supervisor/` | no | run records, logs, locks, mail |

Two facts shape the order of the work:

- **Settings are read in many places.** In `plugins/sdlc/scripts/`, 29 files name the settings file in a function of their own (a count that still holds some test helpers), beside one hook and one shell script. `roots.read_config` exists, and three other scripts call it. A place that is missed reads "no settings", and then write areas, the land gate and the approval of loosened checks are off without a message.
- **Older versions do not notice.** Tried with 1.19.1 on a small repository: without `.sdlc/config` its version check has nothing to say. With a config that holds only `plugin_min:` the check refuses and names the version it needs. `dispatch.py`, `solo_run.py`, `run.sh` and `lanes.py open` ask that check. `tickets.py` of 1.19.1 does not: it wrote a new ticket into `.sdlc/tickets/`.

## Where each part goes

| Part | New place |
|---|---|
| `config` | a block in the root `AGENTS.md` |
| `CONTEXT.md`, `INSTRUCTIONS.md` | gone. The skill `sdlc:ticket` holds the procedures; the block in `AGENTS.md` names the skill, never a path into the plugin, since that differs per host and version |
| `by-hand.md` | the ticket folder (`docs/work/by-hand.md` here). It is for people without the plugin, so it cannot live in the plugin |
| Lines that a project wrote itself in `.sdlc/CONTEXT.md` | the `CONTEXT.md` of the ticket folder, word for word |
| `messages/CONTEXT.md` | written on the machine together with the mailbox |
| `gate-ledger.jsonl` | the ticket folder, since it must be in the merged commit |
| `runtime/`, `messages/`, `supervisor/` | stay in `.sdlc/`, ignored |

Closed tickets are never rewritten. Their `router: .sdlc/CONTEXT.md` line points to nothing after the move, and that is no error: no script checks the line today. New tickets no longer carry it.

## Settings in AGENTS.md

- One block between two marker lines, in the format of today, `key: value` per line. `onboard setup` never rewrites its content, and `onboard remove` leaves it and says so.
- Only the root `AGENTS.md` counts. A project with no changed default has no block.
- **A broken block stops, it does not switch off.** With one marker missing, two blocks, an unknown key or a value that cannot be read, every command that starts, checks or lands work refuses and names the line. The same holds when both places hold settings, apart from the one line of decision 3.
- `loosened.py` watches the block as it watches the file today: a removed block, a changed `land_gate:` or `write_areas:`, a raised `max_writers:` and a new `shared_paths:` entry ask for a person.
- The block stays short. In this repository the settings would make `AGENTS.md` 63 % longer (7,080 bytes plus 4,485), and 3,262 of these bytes are the nine `gate_files:` lines. Patterns that cover the same files, or more, replace the lists. The goal here is a block of at most 1,500 bytes. `onboard check` warns above that size.

## The folder on a machine

The first command that writes makes `.sdlc/` with a `.gitignore` that holds `*`. So the project's own `.gitignore` needs no line, and a command that only reads makes nothing.

## Moving a project

`onboard.py move-state`, with a preview unless `--apply` is given:

1. It refuses while a lane, a run or an unread message is open, and names it.
2. It moves the parts as in the table, removes the old files from git and leaves the ignored ones where they are.
3. It writes the one-line `.sdlc/config` with `plugin_min:` set to the first version that reads the new place.
4. `onboard.py move-state --finish` removes that line and the file. The person runs it when every machine, and Codex, is updated.

A project that does not move keeps working. The old place is read until a major version drops it, and the changelog of that version says so. The move changes the watched settings, so `lanes.py finish` asks for a person's approval once; that is right.

## Tickets

| Ticket | What | Size | After |
|---|---|---|---|
| T-1336 | Every script reads settings through one function; nothing else changes | L3 | 1.0.89 |
| T-1337 | Settings in `AGENTS.md`, beside the old place | L3 | T-1336 |
| T-1338 | Guidance and ledger leave the folder; the folder is made on demand | L3 | T-1337 |
| T-1339 | `move-state`, and this repository moves | L2 | T-1338 |

Four tickets, one more than announced: the first one changes no behaviour, so a missed reader shows before anything has moved.

## Left out

- The ticket folders in `docs/work/`. With tickets on GitHub a copy of each stays in the repository, over 1,300 folders here. Whether that is still needed is a question of its own.
- The name and format of the run records.
- `docs/layout.md` and the other files `onboard` makes in `docs/`.

## Not known

- How Codex handles an `AGENTS.md` that grows by the block in a project that is already near its size limit.
- Whether another project keeps files of its own in `.sdlc/`. `move-state` leaves what it does not know and names it.
- `lanes.py open` of an older version was not tried to the end. Its version check was tried, and the code calls it.
