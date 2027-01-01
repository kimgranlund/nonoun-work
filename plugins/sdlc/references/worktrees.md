# Worktrees: one place, one owner, one way out

How Codex, Claude Code and people locate, open, inspect and finish a project worktree (T-1254). The rules in code are the docstrings of `scripts/wtroot.py` (where) and `scripts/lanes.py` (open, sweep, close); this page is the onboarding for them.

In the commands, `$SDLC` is the installed plugin folder, the one that holds `scripts/lanes.py`. Set it once per shell, to the newest installed version. In Claude Code:

```sh
SDLC="$(find "$HOME/.claude/plugins/cache/nonoun-work/sdlc" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -n 1)"
```

In Codex:

```sh
SDLC="$(find "${CODEX_HOME:-$HOME/.codex}/plugins/cache/nonoun-work/sdlc" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -n 1)"
```

An empty result means the plugin is not installed there. Run the commands from the project checkout. Nothing here needs a live account, and nothing edits your home folder.

## Who controls the checkout

| Checkout | Made by | What you do |
|---|---|---|
| Project-managed | `lanes.py open`, in `<project>.wt/` beside the project | work in the path it prints; retire it with `lanes.py` |
| Codex app Worktree mode | the app, when the chat starts, normally under `$CODEX_HOME/worktrees` with a detached HEAD | stay in it; Codex owns its lifecycle |
| Claude Code isolation | Claude Code, normally under `.claude/worktrees/` | stay in it; Claude Code owns its lifecycle |

A host makes its checkout before it reads any project instruction, so no repository text can choose that first folder. In the Codex app, [Worktree root](https://learn.chatgpt.com/docs/environments/git-worktrees) moves the managed root and [Settings, Git](https://learn.chatgpt.com/docs/developer-settings) sets branch naming; neither documents a per-project path. For the project layout, start Codex in Local or CLI, or start Claude Code in the project checkout, and open a lane.

## Project settings

A setting is one line, `key: value`. The settings of a project stand between two marker lines in the `AGENTS.md` at the top of the repository (T-1337), here with three of them:

```markdown
<!-- sdlc:settings:start -->
## SDLC settings

write_areas: on
max_writers: 3
land_gate: make test
<!-- sdlc:settings:end -->
```

- Blank lines and lines that start with `#` do not count, and neither does text outside the markers or an `AGENTS.md` in a subfolder.
- The file `.sdlc/config`, with the same lines and no markers, is still read when there is no block. Keep the settings in one place: beside a block that file may hold only a `plugin_min:` line, and the higher version counts.
- A block that cannot be used stops every command that starts, checks or lands work, and the message names the line: a marker is missing, there are two blocks, a key is unknown, a value cannot be read, or `.sdlc/config` holds settings too. In `.sdlc/config` alone an unknown key is still ignored.
- `onboard.py setup` never changes the text between the markers, `remove` leaves it, and `check` warns above 1,500 bytes, since every agent reads the block in every session.

## Names

The root is `<parent of the primary checkout>/<its folder name>.wt/`, whatever the remote is called and also when asked from a linked worktree. A bare clone uses `<bare parent>/lanes`. A line in the [project settings](#project-settings) wins, in this order: `lanes_root:` for lanes, then `worktree_root:` for lanes and for the throwaway trees of roles, then the default. Probe, open and the migration all use that one result. `tmp`, `fanout`, `host`, `finish` and `logs` in it are reserved.

Changing `worktree_root:` or `lanes_root:` leaves open lanes in place. `lanes.py` checks the `claims.json` beside each lane registered with Git, even when the new folder already has one. A second writer gets `claim refused` with the holder's name. Run `lanes.py owners` to see who holds each path.

When a write spans folders, `lanes.py` saves the claims together in `sdlc-claims.json` in Git's common directory. From then on it uses only that file, even when empty. Switching back cannot restore a claim that `close` or `claim --release` dropped.

In a bare clone, `probe` and `open` take the default branch from the bare repository's own `HEAD`. The order of linked checkouts does not matter. If `HEAD` is detached, names a missing branch or points to a lane, choose a target with `--into` or `lane_into:`. In that case the lane starts from the chosen target unless you give `--base`.

| Work | Branch | Folder in the root |
|---|---|---|
| Ticket | `lane/T-1234-fix-picker` | `T-1234-fix-picker` |
| Live session (`--kind live`) | `lane/fix-picker` | `fix-picker` |
| Standalone, Codex | `codex/fix-picker` | `fix-picker` |
| Standalone, Claude Code | `claude/fix-picker` | `fix-picker` |

An explicit policy comes first: `--branch`, a `branch:` line in the ticket, or `standalone_prefix:` in the [project settings](#project-settings). Integration (`wave/<N>`) and release (`release/<X.Y.Z>`) branches keep their names, and scratch trees stay detached. The two standalone rows are alternatives for one path: the second agent is refused and nothing of the first one's changes.

## Commands

| Step | Codex, Local or CLI | Claude Code |
|---|---|---|
| Locate the root | `python3 "$SDLC/scripts/wtroot.py" dest .` | the same |
| Probe, read-only | `python3 "$SDLC/scripts/lanes.py" probe fix-picker --agent codex` | `python3 "$SDLC/scripts/lanes.py" probe fix-picker --agent claude` |
| Open or reuse | `python3 "$SDLC/scripts/lanes.py" open fix-picker --agent codex` | `python3 "$SDLC/scripts/lanes.py" open fix-picker --agent claude` |
| Open for a ticket | `python3 "$SDLC/scripts/lanes.py" open fix-picker --ticket T-1234 --kind solo --claim` (`--claim` marks the ticket as taken; leave it out when it already is) | the same |
| Check a built lane | `SDLC_BACKEND=codex "$SDLC/scripts/run.sh" verifier L2 <handoff>` | `python3 "$SDLC/scripts/dispatch.py" prepare verifier L2 <handoff> --tree <lane folder>`, one Agent call with what it prints, then `dispatch.py record <dispatch file> --agent-id <id>` |
| Land a checked lane | `python3 "$SDLC/scripts/lanes.py" finish T-1234-fix-picker` | the same |
| Inspect | `python3 "$SDLC/scripts/lanes.py" list` and `git worktree list --porcelain` | the same |
| Close a landed lane | `python3 "$SDLC/scripts/lanes.py" close fix-picker` | the same |
| Preview cleanup | `python3 "$SDLC/scripts/lanes.py" sweep` | the same |

Use `lanes.py finish <lane> --private-notes` to keep verifier notes in ignored run records and skip filing all filer follow-ups, even on a retry or with `--backup`.

Codex needs full access for open and close: both write outside the checkout, which the `workspace-write` sandbox denies.

Probe and open reuse a lane only when the whole request matches its registration (T-1282):

- With a ticket, the ticket and owner identify the lane, under any name. A `--path`, `--branch`, `--into` or ticket `branch:` line that is given must match too.
- Without a ticket, the task name, kind, owner, path, branch and target must all match, defaults included. A lane opened with `--path`, `--branch` or `--into` is found again by repeating those flags. A lane in the same-named folder of an older root still matches.

A part match is refused with `a different registration holds <path> ...` and the fields that differ, such as `task original, asked second`. The target (`--into`, else `lane_into:`, else main) must be a ref or a valid name for a branch made later: `not a valid target: bad..ref` stops both commands before a folder, ref, claim or record is made.

`open` also refuses an invalid ref, a path that leaves the root, an occupied path and an existing branch, and changes nothing when it does. A blocked root is reported; no other folder is tried.

Probe and open also refuse, for `--path` too, a destination with a file, an unwritable folder or a symlink above it, before they make or record anything. The message names the link and its target; pass or configure the real path instead. Links that belong to the machine are followed: one in a folder you cannot write, such as `/tmp` on macOS, and one outside the project's parent folder that leads to the project or that a configured root goes through.

## Write areas

Off unless the [project settings](#project-settings) have `write_areas: on` (T-1286). With it, opening a lane claims the files its ticket lists, so two tickets that write one file are never open together. The ticket's handoff says what it writes, each path in backticks and from the repository root:

```markdown
- Files: `src/parser.py`, `tests/parser/**`
- Shared: `changelog.d/**`
```

- `Files:` are paths the lane owns: a file, a glob or a folder with all below it, made or not. List files, not whole plugins or top-level folders: such an entry opens with a warning and keeps every other ticket there waiting.
- `Shared:` are paths the ticket only adds lines to. Two lanes may hold one with a warning. A `shared_paths: changelog.d/**` line in the [project settings](#project-settings) makes the paths it covers shared for every ticket, also when they stand under `Files:`.

| `open` refuses, and makes nothing, when | What to do |
|---|---|
| another open lane claims a `Files:` path, or owns a `Shared:` one | finish or close the named lane, or open another ticket |
| the ticket names no `Files:` path and another writer lane is open | add the line, or run the ticket alone |
| an open lane may write anything: its ticket names no `Files:` path, or it holds no claim | add the line to that ticket, claim its files in that lane, then `lanes.py claim --release <lane> '**'` |
| `max_writers: <n>` writer lanes are open (default 4) | land or close one |
| another writer lane writes in an area marked `alone` ([Areas](#areas-of-a-project)) | wait for it to land, or close it after a squash or rebase |
| a path is outside the repository | correct the path |

Before you start several tickets, ask which of them can run together (T-1390):

```bash
python3 "$SDLC/scripts/lanes.py" list --together 2 3 4 5 6
```

It reads only, and asks the checks that `open` makes. Here `T-0002` and `T-0003` list one file, `T-0004` depends on `T-0002`, `T-0005` names no file, and `T-0002` and `T-0006` both have `Shared:` with `notes.md`:

```text
group 1, can start now: T-0002, T-0006
group 2, after group 1: T-0003, T-0004
not known: T-0005 has no `Files:` line that names a path, so it may meet any other and starts only alone
apart: T-0002 and T-0003: claim refused: src/a.py meets src/a.py, claimed own by T-0002
order: T-0002 before T-0004 (depends:)
shared: notes.md: T-0002, T-0006
Shared files keep nobody apart: one agent joins them at the end.
limit: max_writers: 4; open now: none
not looked at: files that a ticket does not list, and whether its status lets it start
Two tickets can still meet in behaviour without sharing a file.
```

- A ticket named first goes first. Open lanes, areas marked `alone` and `max_writers:` count as they do for `open`.
- `apart:` and `waits for an open lane:` give the line that `open` would print once the other ticket is open.
- Without `write_areas: on` it compares the lists all the same, those of the tickets with an open lane too. `area:` lines are then not read, and `open` refuses nothing.

Every open lane but an integration lane counts as a writer, a live or standalone one too. Those have no ticket, so they claim nothing at open: run `lanes.py claim <lane> <path>` before you edit. `fanout.py run` keeps its own scope check and neither claims nor is refused, but its open lanes count.

In the lane:

1. Read the code, then give back what you will not change. Claim the files first and release the folder after, so nothing is free in between: `lanes.py claim <lane> src/parser/lexer.py`, then `lanes.py claim --release <lane> src/parser`. A release names the entry as `lanes.py owners` prints it.
2. Claim a further file before you edit it. When the claim is refused, stop and report the path and the lane that holds it.

`close` and `finish` drop the claims.

A verifier's pass counts for one commit (T-1287). `dispatch.py prepare verifier` pins the ticket's lane as it stands, uncommitted work included, and gives the verifier that commit as `Review sha:`. `lanes.py finish` compares the lane with the commit its newest pass judged, and stops before it commits or merges anything when a file differs:

```text
verdict: stopped: pass (verifier-L2.md) judged 3f2a91c07d5e, and T-0042-parser changed since: src/parser.py; verify again with a new dispatch.py prepare verifier; ...
```

- An edit after the pin counts, and so does merging main into the lane. Merge main before the verifier is prepared, or leave it to the landing, which tests the merged code.
- The ticket's own `handoff.md`, `skips.md` and run records do not count. Any other file in the ticket folder does.
- In a ticket with steps the newest pass of all steps decides, so verify the last change also when its step has a recorded skip.
- Codex `run.sh` pins the ticket lane before starting the verifier and sends that commit in the brief, just as `dispatch.py prepare` does. A pass without a pinned commit, including one from before the setting was on, still stops.
- A lane with no ticket needs a pass only when it changes a `hash_bound:` path (T-1331). Commit the work in the lane. From the project checkout, print the brief for Claude Code, replacing `parser` and the goal with yours:

  ```sh
  python3 "$SDLC/scripts/dispatch.py" lane-brief parser --goal "Keep blank lines in quoted fields"
  ```

  If a model built the change, add `--solo-model` with its family so the checker uses another. The command prints JSON without starting a checker or saving a record. Start a fresh read-only `Explore` Agent with the printed `subagent_type`, `name`, `description`, `model`, `run_in_background` and unchanged `prompt`. After a pass, use the returned agent id in `python3 "$SDLC/scripts/lanes.py" finish parser --no-ticket --verifier-agent-id <id>`. With write areas on, the last `Review sha:` line before the final reply binds the pass to that commit. If the work changes, commit it and repeat the check.

`lanes.py finish` lands only claimed files, and only code that was tested as merged (T-1288). It stops before it commits or merges anything when:

| `finish` stops at | Why | What to do |
|---|---|---|
| `claims` | the lane changed a file it did not claim, own or append; each is named, also a deleted one and both names of a renamed one | run the `lanes.py claim ...` command it prints, or take the change out of the lane |
| `gate` | the [project settings](#project-settings) have no `land_gate:` line | add `land_gate: <command>`, or `land_gate: none` to land without testing the merged code |

Then it merges the lane into a copy of main and runs `land_gate:` there. When that fails, main does not move:

```text
land: stopped: the merged code fails the land gate: red: npm test rc=1 (log ...); main did not move. Merge main into the lane to see it there, fix it, and have the lane verified again; ...
```

Rerun the same `finish` after the claim or the fix; it goes on from there. `finish --no-ticket` stops the same way, and keeps the log of the red gate until the lane lands (T-1331).

When the merge itself stops on a conflict, merge main into the lane and have the lane verified again, or resolve it in the finish tree, `<lanes root>/finish/<lane>/integration` (T-1311). With `gate_files:` set, `finish` stops at `gate files` on a conflict before it makes that tree, so merge main into the lane there:

1. Run `git merge <lane branch>` there, resolve the conflict and `git add` the files.
2. Commit it there and rerun `finish`. While the merge is open, `finish` stops and names the files still in conflict, or prints the command that commits it:

```text
land: stopped: /work/app.wt/finish/T-0042-parser/integration holds a merge whose conflicts are resolved: commit it there with `git -C /work/app.wt/finish/T-0042-parser/integration commit --no-edit`; ...
```

Before main moves, `finish` checks the committed resolution, including later edits in the finish tree (T-1527). A conflict marker stops it with the file and line. With `write_areas: on`, `loosened.py` compares the result with both main and the lane. For conflicted test files, `finish` also compares Python test names, assertions and labelled calls, and the lines that start cases in other supported languages. Losing or changing one needs the usual approval even when the count stays the same. With `gate_files:`, main's protected checks run on the resolution before the normal gate. Approval of a refusal by main's checks still leaves the normal gate to pass.

No verifier sees a commit made in the finish tree, so with `write_areas: on` `finish` prints each file it changes beyond what git makes of the merge, and stops before main moves on one the lane did not claim:

```text
finish tree: 1a2b3c4 changed src/parser.py (it was in conflict)
```

- A commit that resolves a conflict changes only the files that were in conflict, also when the lane claimed the other one. `finish` prints the command that puts the rest back.
- The roadmap, `lane_generated:` files and the ticket's own records need no claim. The commits `finish` makes there itself are not checked.
- Needing no claim does not let the roadmap or a `lane_generated:` file into a commit that resolves a conflict in another file (T-1340). Change it in the lane, or there in a commit of its own.

- To add or change a host file at the repository root (`.mcp.json`, `AGENTS.md`, `CLAUDE.md` or a file under `.claude/`, `.codex/` or `.agents/`), list its path or a matching glob on a `Files:` or `Shared:` line under `## Constraints`. For example, `- Files: .claude/agents/*.md` permits Markdown files directly in that folder. If the handoff mentions the file only in an example or in the goal, `finish` stops before committing.
- No claim is needed for the ticket's own `handoff.md`, `skips.md` and run records, for files that a `lane_generated: <glob>` line lists, or for files that came with main.
- A lane opened for a ticket with no `Files:` path claimed the whole repository, so it is not stopped. An integration lane is not either. A live or standalone lane is: `finish --no-ticket` follows the same rules.
- The gate runs on a finished merge commit, so a command that tests only what changed must compare with main, for example `check.sh --changed main`, not with `HEAD`.
- Closing the ticket changes the merged code once more. The gate does not run again for that when its first run was green and only plain files in the ticket's folder and under `lane_generated:` changed since, and the notes file only gained the section the close adds for this ticket (T-1303). `finish` then prints the run it relies on:

```text
settle: gate not run again: only the ticket's records changed since its green run at 1a2b3c4: npm test (receipt ..., log ...)
```

- Everything else runs it again: another file, any other edit of the notes file (a changed or removed line, a section of another ticket, a notes file that did not exist yet), a changed file mode, a symlink, a commit from main, a changed `land_gate:`, and a first run that printed nothing, ran no tests, was stopped, or passed only with a flaky test. `gate_receipts: off` always runs it again.
- To profit from it, list the roadmap that the close regenerates under `lane_generated:`.

A ticket that loosens a check lands only when a person approved it (T-1297). `finish` stops after the verdict, before it commits or merges anything, and prints one line per loosened check:

```text
loosened: src/limits.py: a file may have 900 lines, it was 500
loosened: check.sh: the job lint is gone
loosened: stopped: T-0042-parser loosens a check, and a person approves that: show them the lines above, then add --approved "<who: why>" to this finish; ...
```

The lines come from two places:

| Who finds it | What |
|---|---|
| the verifier, under `## Loosened checks` of its report | anything that loosens a check: a test or guard removed, skipped or replaced by a narrower one, a raised limit or time budget, a widened allowed list, a refusal that became a warning |
| `loosened.py`, comparing the lane with its merge base | fewer test cases in a file (a script `<name>.py` and its test folder `<name>_tests/` count as one, so a case added in one of their files hides one lost in another); more skipped cases with no more running ones; a `job` line gone from `check.sh` or moved from `fast` to `full`; in the [project settings](#project-settings) a changed or removed `write_areas:` or `land_gate:`, a raised `max_writers:`, a new `shared_paths:` entry |

- The script sees only that list, and counts cases only in Python, JavaScript, TypeScript, Go and shell. All else is the verifier's to report.
- In Python it counts test and case functions, labelled calls by bare name or as a method (`expect(...)`, `c.expect(...)`), rows of a list, tuple or dict table the selftest code loops over, and `assert` statements in selftest code. It does not count a helper with a name of its own (`_run_gate(...)` in `prompt_lint.py`), `assertEqual` and its kin beyond the test function they stand in, a bare `if ...: failed.append(...)`, and a table filled by `append`, read from a file or another module, given to `parametrize`, cut by a slice, or filled by `update`. A check taken out from inside a table row or a test function that still counts as a case, such as its only `assert` when it still calls something else, can show no sign; the verifier reports it.
- Show the lines to a person. With their approval run `lanes.py finish <lane> --approved "<who: why>"`; the closed ticket's `## Outcome` keeps it with each line.
- A report without the section, or with an empty one, stops too, and `--approved` does not help: ask that verifier for it (`None`, or one line per loosened check). `dispatch.py prepare verifier` asks for it, so an older report or one by `run.sh` (Codex) has none.
- A failed verdict and a red gate stop as before. Adding or tightening a check needs no approval.
- `finish --no-ticket` does not look for loosened checks.

A changed gate script does not judge its own landing (T-1298). List the files your `land_gate:` runs through in the [project settings](#project-settings), several on a line or on several lines, with or without `write_areas: on`:

```text
land_gate: bash check.sh
gate_files: check.sh scripts/checks/**
```

When a lane changes, deletes or renames one of them, `finish` first runs the gate on the merged code with those files as main has them. When that fails, nothing is merged:

```text
gate files: main's own checks refused the change: bash check.sh rc=1 with check.sh as main has it (log ...): FAIL parser
gate files: stopped: main's own checks refused the change to check.sh; main did not move. Fix the lane, or when they cannot judge it (a script they run was renamed), show a person the line above and add --approved "<who: why>" to this finish; ...
```

- When it passes, the normal gate still runs. No receipt stands in for either run on the other's behalf. A lane that changes no listed file, or only adds one, has no extra run.
- With `--approved` the lane lands on the normal gate alone, and the ticket's `## Outcome` keeps the approval. An approval that was given for loosened checks does not cover a refusal nobody has seen yet: `finish` stops once more and asks.
- `finish --no-ticket` runs it too, but takes no approval: land such a change with a ticket.
- The run happens in a tree of its own that is removed afterwards. Only the log of a refusal stays, until the lane lands.
- List each script the gate runs to judge other files, each script such a judge runs as a command, and the modules it imports itself to judge with, also when product code imports them. What those import in turn is judged by the lane's own copy unless you list it, so only the verifier can see a check weakened there. When main's copy does not fit the lane's code, the run fails and a person decides with `--approved`. A script whose tests are inside it (`lanes.py selftest`) cannot be protected this way: main's copy would test itself and not the lane's. A change that weakens such tests is a loosened check, see above.

### Areas of a project

Two tickets with separate files can still break each other in meaning: two database migrations, or two changes to the design tokens. Name the parts of the project once in the [project settings](#project-settings), one `area:` line each, and mark those that take one writer at a time with `alone` (T-1320):

```text
area: contracts alone api/schema/** db/migrations/**
area: design-system alone tokens/** ui/shared/**
area: knowledge alone AGENTS.md docs/decisions/**
area: tooling alone .github/** package.json package-lock.json
area: app src/** api/**
```

- A line holds a name (letters, digits, `-` and `_`), `alone` when the area takes one writer, and one or more paths or globs, as on a `Files:` line. A line with no name or no path, a name used twice, or a path outside the repository stops `open`, `probe` and `claim`; the message shows the line, and nothing is opened.
- A path that several areas match belongs to the one whose line comes first, so put the narrow areas above the wide ones: `api/schema/user.sql` is in `contracts` above, not in `app`. A path that no line matches goes by files alone.
- A folder or a glob in a claim counts in every area it can reach: `api/**` writes in `contracts` and `app`. List files, or claim the files and release the folder.
- In an area marked `alone` a second writer lane is refused, by `open` and by `claim`, also when the files differ. The other areas go by files.
- `Shared:` and `shared_paths:` paths, and `claim --append`, never count as writing in an area.
- A lane holds its areas until it is closed, or until its target branch has its commits, by a merge or a fast-forward, and its tree is clean. A lane with no commit of its own keeps them, also after it took in a newer main. After a squash, a rebase that rewrites the commits, or a fast-forward with no reflog left, close the lane to free the area.
- `open` prints the areas of the ticket, and `lanes.py list` those of each open writer lane. A ticket that crosses areas is never refused for that; `open` adds a line, with the advice to split from size L3 up:

```text
areas: contracts, app
crosses areas: T-0042 writes in 2 areas: T-0042 is L3, so consider splitting it by area and landing contracts first, then the design system, app code and content
```

These `area:` lines are not the `areas:` line and the `area:` field of a ticket, which only name its topic on the roadmap.

Areas to start from. Leave out what the project does not have:

| Area | What is written there | Writers at once |
|---|---|---|
| Repository knowledge | entry files such as `AGENTS.md`, routing, decisions, status | one |
| Design system | tokens, shared components, kits, UI and voice guides | one for tokens and shared parts; by file for separate components, so give those a line of their own without `alone` |
| Contracts | API shapes, database schema and migrations, shared types | one, and it lands before the work that uses it |
| App code | features, the inner parts of the API and the CLI | by file |
| Tooling and release | CI, build, dependencies, lockfiles, versions | one |
| Content (optional) | marketing pages, user guides, help text | by file |
| Tests and evals | shared fixtures, test setup, eval sets | one for the shared setup; a test of one feature goes with that feature |

Who writes what:

- Facts about a feature change in the ticket that changes the feature, not in a later documentation ticket.
- The words on a button or in an error stay with the component or feature that shows them.
- A small ticket that crosses areas is one writer. A large one is split and landed in this order: contracts, design system, app code, content. No script enforces the order.
- Many may read, but each ticket has one writer.

## Check a fresh session

Paste this into a new Codex or Claude Code session in the project. It creates nothing.

> Read-only check, create and change nothing. For a new task named `fix-picker`: which instruction files control where worktrees go here? Run the project's worktree probe for your agent (`lanes.py probe fix-picker --agent codex`, or `--agent claude`) and report the instructions, owner, path, branch, base and command it prints. Do not run that command.

For a project at `~/Projects/element-capture` the answers are:

| Situation | action | path | branch | command |
|---|---|---|---|---|
| New task, Codex | `open` | `~/Projects/element-capture.wt/fix-picker` | `codex/fix-picker` | `lanes.py open fix-picker --kind standalone --agent codex` |
| New task, Claude Code | `open` | `~/Projects/element-capture.wt/fix-picker` | `claude/fix-picker` | `lanes.py open fix-picker --kind standalone --agent claude` |
| The same agent's lane exists | `reuse` | that lane | its branch | `cd` to it |
| Another owner holds the path | `blocked`, exit 1 | that path | the one asked for | none |
| Another task's lane holds the path or branch | `blocked`, exit 1 | the one asked for | the one asked for | none |
| The target is not a valid ref | `blocked`, exit 1 | the one asked for | the one asked for | none |
| Codex app checkout | `stay` | the current checkout | `(detached)` | `cd` to it |
| Claude Code's own checkout | `stay` | the current checkout | its branch | `cd` to it |
| The configured root is unusable | `blocked`, exit 1 | none is substituted | | none |

The full answers from a disposable repository named `repo` (temporary paths shortened): a new Codex task, the same task in a later session, a Codex app checkout, and a new Claude Code task.

```text
$ lanes.py probe fix-picker --agent codex
instructions: AGENTS.md, CLAUDE.md
action: open
owner: codex
path: ~/Projects/repo.wt/fix-picker
branch: codex/fix-picker
base: main 129ae314c4b7
into: main
command: python3 scripts/lanes.py open fix-picker --kind standalone --agent codex
reason: nothing holds this path or branch

$ lanes.py probe fix-picker --agent codex
instructions: AGENTS.md, CLAUDE.md
action: reuse
owner: codex
path: ~/Projects/repo.wt/fix-picker
branch: codex/fix-picker
base: main 129ae314c4b7
into: main
command: cd ~/Projects/repo.wt/fix-picker
reason: registered for this task

$ lanes.py probe new-task --agent codex
instructions: AGENTS.md, CLAUDE.md
action: stay
owner: Codex
path: $CODEX_HOME/worktrees/ab12/repo
branch: (detached)
base: HEAD 129ae314c4b7
into: -
command: cd $CODEX_HOME/worktrees/ab12/repo
reason: Codex made this checkout and owns its lifecycle: work here, open nothing

$ lanes.py probe tidy-menu --agent claude
instructions: AGENTS.md, CLAUDE.md
action: open
owner: claude
path: ~/Projects/repo.wt/tidy-menu
branch: claude/tidy-menu
base: main 129ae314c4b7
into: main
command: python3 scripts/lanes.py open tidy-menu --kind standalone --agent claude
reason: nothing holds this path or branch
```

In Claude Code, `/context all` optionally shows which instruction files were loaded.

## Instructions for a project

`onboard.py setup` writes the short form into the root `AGENTS.md`, which Codex reads and `CLAUDE.md` imports with `@AGENTS.md`. A project without that block can paste this:

> Before creating a branch or worktree, inspect project instructions, `git worktree list --porcelain`, local changes and lane records. Stay in a host-managed checkout. Otherwise, reuse only a matching task and owner. Use the project resolver and opener where configured. If a required helper or destination is unavailable, report the blocker without choosing a fallback directory.
>
> Honor explicit project conventions first. For standalone work needing isolation, use `<primary-checkout-parent>/<project-folder-name>.wt/<short-kebab-name>/` with `claude/<short-kebab-name>` for Claude Code or `codex/<short-kebab-name>` for Codex. Check path and branch conflicts and report the resolved path, branch and base before editing. Never force reuse or reset existing work.
>
> Preview cleanup and explain each keep/remove decision. Recheck ownership, completion, exact merge evidence, activity and local data before removal. Use the project cleanup command or unforced `git worktree remove`. Never recursively delete trees or prune globally. Local branch deletion requires an explicit request and a separate safety check after successful removal. Leave remote branches alone.

Optional personal fallback, for projects that say nothing: paste the same three paragraphs into `~/.codex/AGENTS.md` ([Codex](https://learn.chatgpt.com/docs/agent-configuration/agents-md)) or `~/.claude/CLAUDE.md` ([Claude Code](https://code.claude.com/docs/en/memory)) yourself. Setup never reads or changes either file. Instructions steer an agent; the helper is what validates the operation.

## Cleanup

`lanes.py sweep` is a preview. Each tree gets its decision and a line with path, branch, tip, target, owner and reason. A tree goes only when it has a lane record, its tickets are done, it is clean and unused, and its current tip is in the recorded target: by ancestry, or by a merged pull request of this repository for exactly that head and target. A commit made after the merge keeps it.

Equal files are not proof (T-1281). A squash or rebase made locally leaves no record of which tip it took, and a lost file mode or a later empty commit looks the same. `sweep` and `close` keep such a lane and say what is missing: no merged pull request, one from another repository or into another target, a stale head, or no answer from GitHub. Merge the branch so its tip is an ancestor of the target, or name the lane with `close --discard`, which archives the branch first and carries no ticket record into the primary checkout.

`sweep --apply` checks all of it again right before each removal, the merge evidence included, and uses `git worktree remove` without force. The branch stays. `--apply --delete-branches` also deletes the local branch, only after its tree went and only while it is at the checked tip, still proven merged, unprotected and unused; an archive ref keeps the commit. Remote branches are never touched, and there is no global prune.

The checkout itself must match its record too (T-1278). `sweep`, `close` and `finish` keep a tree whose HEAD is detached, that is on another branch or off the branch tip, that is registered elsewhere or to another repository, or whose lane record changed during the command or names another path. The line starts `kept <lane>:` and says which. `--force` and `--discard` do not pass this check, because they archive the lane's branch and not the commit that tree is at. Put the work on a branch, run `git switch <lane branch>` in the tree, and close again.

A path claim keeps the lane in `sweep`, even when the ticket is done and `write_areas: on` made the claim at open (T-1532). The reason shows `lanes.py close <lane>`. A refused claim names the finished lane and shows the same command, including after a squash or rebase proved by a merged pull request. The merge itself never frees the paths. A named `close` or `finish` releases the claims after the tree is gone. To release them alone, use `lanes.py claim --release <lane>`.

`sweep` also collects the leftover scratch folders of this repository's dead runs, never another repository's. It keeps, with its reason, a folder that holds a checkout this repository does not register, or one that is locked, in use, at a commit no ref holds, or holding a file no commit has. The scratch of a deleted repository is left to the system's temp cleanup. The leftovers of a killed `run.sh` run are judged by the same rules when the next run starts. A run that ends normally drops its own throwaway worktrees, edited or not, but keeps and names a folder with a locked one, one in use, or another repository's checkout (T-1283).

`close` and `finish` stop at the same two checks for local data and use: an ignored file that only the lane holds, and a process in the tree. They name the file or pid and remove nothing; `finish` stops before it commits or merges. Move the file or end the process, or pass `--force` to remove the lane anyway. Run records, caches, `lane_disposable:` matches and files written by `lane_setup:` or a land gate do not count until someone edits them.

A dry run over a disposable repository with a finished lane, an active lane, a locked Codex lane and a host checkout of each agent (temporary paths shortened):

```text
$ lanes.py sweep
kept ~/Projects/repo: primary checkout
  keep: path ~/Projects/repo | branch main | tip 0e55e6663bec | target - | owner primary checkout | reason primary checkout
kept $CODEX_HOME/worktrees/ab12/repo: host-owned (Codex)
  keep: path $CODEX_HOME/worktrees/ab12/repo | branch (detached) | tip 129ae314c4b7 | target - | owner Codex | reason host-owned (Codex)
kept fix-picker: locked: codex
  keep: path ~/Projects/repo.wt/fix-picker | branch codex/fix-picker | tip 129ae314c4b7 | target main | owner codex | reason locked: codex
would close T-1234-fix-picker (ancestor)
  remove: path ~/Projects/repo.wt/T-1234-fix-picker | branch lane/T-1234-fix-picker | tip 116e1e38d900 | target main | owner claude | reason complete, clean and unused; the tip is in main
kept T-1235-add-export: not landed in main: first T-1235-add-export.txt; merge it or --discard
  keep: path ~/Projects/repo.wt/T-1235-add-export | branch lane/T-1235-add-export | tip ea792cb35e21 | target main | owner claude | reason not landed in main: first T-1235-add-export.txt; merge it or --discard
kept ~/Projects/repo/.claude/worktrees/agent-7f: host-owned (Claude Code)
  keep: path ~/Projects/repo/.claude/worktrees/agent-7f | branch worktree-agent-7f | tip 129ae314c4b7 | target - | owner Claude Code | reason host-owned (Claude Code)
dry run; pass --apply to close
```

## Older roots

Upgrading moves nothing. Lanes in `<project>.worktrees/`, `.worktrees/` and `.claude/worktrees/` stay registered, and every command still finds them. To move the eligible ones, run `bash "$SDLC/scripts/migrate-worktrees.sh"` from the primary checkout, read the plan, then repeat it with `--apply`. It keeps each tree's path below the old root, so `<project>.worktrees/inner/picker` goes to `inner/picker` under the root that probe names.

It moves only landed, idle trees SDLC provably made, with `git worktree move`, and updates a record only after its move succeeded. The proof is a `.lane.json` whose lane, kind and branch match the tree and its Git registration, or, for a role's tree, a whole `.owner.json` in its `tmp/<name>/` whose run has ended. A folder name proves nothing: a tree with a missing, malformed or mismatched record stays, as does one whose destination is taken or redirected by a symlink. Preview and apply print a `skip <tree>: <reason>` line for each, and `--apply` checks everything again right before each move. A second run finds nothing to move.

## Monthly ticket notes

For a long history, wait until no lane is writing notes. Run these commands from the repository root with the SDLC scripts on hand.

```sh
python3 plugins/sdlc/scripts/roots.py split-notes
python3 plugins/sdlc/scripts/roots.py split-notes --apply
```

The first command previews the file names and entry count. It shows how many open decisions enter, leave or move within the last ten when the months are sorted. Every entry stays in the files. The second replaces the single file with siblings such as `NOTES-2026-11.md` and `NOTES-2026-12.md` in the work root. The older layouts use lowercase names beside the original `notes.md`. Refresh the ticket instructions with `tickets.py roadmap`. Then run `onboard.py setup` to refresh the root `AGENTS.md`. It names the pattern `NOTES-YYYY-MM.md` in the work root or `notes-YYYY-MM.md` in older layouts. Substitute the current year and month when adding a note. Review and commit the move before opening new lanes. Update direct links to the moved entries.

Readers visit months from oldest to newest. Entries keep their order within each month. Text before the first heading stays in the first file. An entry without a valid final `(YYYY-MM-DD)` goes in the newest month, or the current month if none is dated. Plans can still name the original path. A close, a plan stop or a promotion writes to the current month. Keep the monthly files together. If the original and monthly files coexist, compare their contents and reconcile them before continuing.

When lanes add notes, the automatic union covers the current month if present, otherwise the newest existing month. Resolve a conflict in older history by hand.
