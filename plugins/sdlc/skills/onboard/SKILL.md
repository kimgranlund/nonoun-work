---
name: onboard
description: "Set up SDLC in a repository and choose how you work there (live, hybrid or factory), switch that mode, or check or remove what it added. Keeps anything the repository already wrote. NOT for moving existing documents into the layout."
argument-hint: "[<mode> | mode <live|hybrid|factory> | setup|remove|move-state [options] | check]"
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/onboard.py:*)
disable-model-invocation: true
user-invocable: true
---

**Codex host:** Before following this workflow, read the Codex adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` and apply its tool, argument, path, and process translations. Claude Code follows the workflow below directly.

Arguments: `$ARGUMENTS`

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<mode>` | Set the repository up in one run, as `live`, `hybrid` or `factory` | the skill asks | `live` |
| `mode <live\|hybrid\|factory>` | Switch a repository that is set up: the session agent and its text in `AGENTS.md`, both or neither | - | `mode hybrid` |
| `--replace-agent` | With `<mode>` or `mode`: also replace a session agent that is not from sdlc. Only after the user agreed to that | off | `mode live --replace-agent` |
| `--preview`, `--yes`, `--git-init` | The skill adds these itself, as the workflow says | off | - |
| `setup` | Refresh only: show the diff of every managed block the repository already holds, then write it on approval | - | `setup` |
| `--init` | With `setup`: also create missing files, append a block to an unmanaged entry file, and declare a session agent only for a chosen mode. Only when the user asks to onboard the repository | off | `setup --init` |
| `--local` | With `setup --init`: declare the chosen agent in `.claude/settings.local.json` (personal, not committed) instead of `.claude/settings.json` (shared, committed) | off | `setup --init --local` |
| `--mode` | With `setup --init`: the session agent to declare: `factory`, `hybrid` or `live`. A mode that is unknown or cannot be applied is refused before any write | keep the existing choice | `setup --init --mode live` |
| `--force` | With `setup`: also replace a managed block or the root routes block edited by hand | off | `setup --force` |
| `remove` | Take out what setup added: show the dry run, then write it on approval. Only when the user asks to remove SDLC from the repository | - | `remove` |
| `--yes` | With `remove`: write without the dry run. The skill adds it itself once the user approves the dry run | off | `remove --yes` |
| `--force` | With `remove`: also strip a block edited by hand (its text no longer matches the hash on its start marker). Only when the user asks | off | `remove --force` |
| `check` | Report the state of each managed file and write nothing. When a folder contract (an `AGENTS.md` or `CONTEXT.md`) names a `.agents/skills/<name>/SKILL.md` path yet no skill route resolves, it also prints `warning: <file> names <skill path> but no skill route resolves; see steps.py routes` on stderr; the exit code does not change | - | `check` |
| `move-state` | Move the project out of the tracked `.sdlc/` folder: show the preview, then write it on approval. Only when the user asks | - | `move-state` |
| `--apply` | With `move-state`: write the moves. The skill adds it itself once the user approves the preview | off | `move-state --apply` |
| `--finish` | With `move-state`: remove `.sdlc/config`, which by then holds only `plugin_min:`. Only when the user says that every machine that works on the project, Codex too, runs that sdlc version or a later one | off | `move-state --finish` |

Run `start` and `mode` in the main checkout. In a bare repository this is the worktree on the branch named by the repository's own HEAD. If HEAD is detached, names a lane or has no single checkout, both commands stop. Other worktrees show where to run the command and change nothing.

Run from the project root. Below, `onboard.py` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/onboard.py"`. If unset, set `CLAUDE_PLUGIN_ROOT` to the folder two levels above this skill folder. Brackets mark optional arguments. Replace M with a mode.
- `onboard.py ask` prints the question, one line per mode with the suggested mode first, and a last line `Suggested: <mode>, because <reason>.` Exit 3: nothing to ask, and the output says why. `--git-init` first makes the folder a Git repository when it is none.
- `onboard.py start [--mode M] --preview` prints the short preview; `--dry-run` in its place prints the full text of every change.
- `onboard.py start [--mode M] --yes` is the one call that does the work: the files, the settings block, the session agent, its text in `AGENTS.md`, and the final check. It writes everything or nothing, and ends with what is set and how to switch. Without `--mode` the session agent that is there stays; with none (and not under Codex) it takes the suggestion of `ask` and says so.
- A new project in `live` needs only `AGENTS.md`, `CLAUDE.md` and the agent settings. The first ticket or a switch to another mode adds the rest. A full setup stays full.
- `onboard.py mode M` switches the agent and the typed root text together. It reports open tickets and lanes.
- In a POSIX terminal run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/onboard.sh"`. If asked for a mode, a blank answer or three invalid choices print the three commands and write nothing.
- `onboard.py setup --dry-run [--force] [--init [--local] [--mode M]]` prints a unified diff of every change and writes nothing.
- `onboard.py setup [--init [--local] [--mode M]] [--force]` writes the same changes; `--force` also replaces a managed block, or the root `AGENTS.md` routes block, edited by hand. Without it, setup prints `edited <path> ...; left unchanged` on stderr and keeps the block byte for byte; the routes block counts as edited when its text no longer matches the hash on its start marker, so an untouched block still refreshes when a typed file is added or removed.
- `setup --init --mode M` sets the agent in `.claude/settings.json` (`--local` uses `.claude/settings.local.json`) and preserves other keys. Existing agents and malformed settings stay untouched. An invalid mode exits 2. A valid choice that cannot apply exits 1 before writing. Without a choice, setup keeps the mode or prints how to choose one. Under Codex (`SDLC_BACKEND=codex` or a detected Codex session), omit `--mode`. The agent message “nothing written” refers only to Claude settings. Project files can still change.
- In typed projects, Work records follows the agent in local then shared settings, then an explicit choice at initialization, otherwise the existing block. With no choice a new block says so. Live uses tickets, lanes or roles only by name. Hybrid handles L1 and L2 live and routes larger, background or `hash_bound:` asks to tickets. Other agents get factory text. Changing the agent can make the block `stale`. Plain `setup` refreshes it. The talk rules stay the same.
- In a new repo (no settings, ticket folder or id ref yet), `--init` adds the settings block with `work_root: docs/tickets` to the root `AGENTS.md`, makes no `.sdlc/` (the first command that writes there does, and git ignores it) and writes the typed set, unless the setup is light. The files, and what an older repository keeps: [references/new-repository.md](references/new-repository.md).
- Without `--init`, setup refreshes the managed blocks that files already hold and changes nothing else. It prints one `--init would create <path>` or `--init would append a block to <path>` line on stderr for each file `--init` would add, `--init --mode <mode> would set agent in <path>` when the declaration is missing, and `--init would set work_root: docs/tickets in AGENTS.md` in a new repo.
- The project settings stand between `<!-- sdlc:settings:start -->` and `<!-- sdlc:settings:end -->` in the root `AGENTS.md`; `.sdlc/config` is still read when there is no block. The block belongs to the project: setup, `--force` included, leaves it byte for byte, `remove` keeps it and prints `kept AGENTS.md settings block`, and `check` warns on stderr when it holds more than 1,500 bytes. A block that cannot be used stops all three with its line, before they write. The keys and an example: "Project settings" in `${CLAUDE_PLUGIN_ROOT}/references/worktrees.md`.
- For `remove`, read [what the dry run reports, what gets stripped and what stays](references/remove.md).
- `onboard.py check` reports the state of each file as one `<label> <path>` line and writes nothing. It exits 1 when a required entry file, layout or routes block is not in order, and outside Codex when a hybrid setup names no session agent. What each label and line means: [check output](references/check-output.md).
- `onboard.py move-state` prints each move as a `would` line and writes nothing; `--apply` writes. The settings go into the block of the root `AGENTS.md`, `gate-ledger.jsonl`, `by-hand.md` and hand-written lines of the guidance files into the ticket folder, and `.gitignore` gets a `/.sdlc/` line. In a light setup it says that there is nothing to move. It exits 1 and names the reason while a lane, a run or an unread message is open, when the project has no `work_root:` or no typed folder files (it names the command to run first), and when a file cannot be moved whole. A `stays <path>` line names a file it does not know and leaves. A run that stopped is started again with the same command. It stages what it writes and removes, so that no commit has only half of it, and commits nothing.

Workflow:
1. With no argument or a mode, set up the repository. With an explicit mode skip `ask`.
   - Otherwise run `onboard.py ask`. On exit 0 use one AskUserQuestion call with the printed question and indented options in order (mode as label, sentence as description). Mark the first label `(Recommended)` and append the last line’s reason to its description. Without that tool show the lines and wait for an answer. On exit 3 show the message and continue without a mode. With nobody to ask, preview without a mode and stop.
   - Run `onboard.py start --mode <answer> --preview`, or `onboard.py start --preview` without a mode. Show the result. On `Nothing to change.` run `onboard.py check`, report and stop. Otherwise ask once whether to write.
   - Only on approval run `onboard.py start --mode <answer> --yes` or `onboard.py start --yes`, keeping the preview options. Show the full output and stop.
2. With `mode <live|hybrid|factory>`, run `onboard.py mode <mode>`, show its output and stop; the command is the user's yes. When it says that the repository is not set up yet, go on with step 1 and that mode.
3. If `ask`, `start` or `mode` fails, show the error and stop unless the Git prompt below applies or the error suggests `--replace-agent`. In that case ask once whether to replace the other agent. Only with consent retry the same step with `--replace-agent`, keeping it through preview and write.
4. For `check`, run `onboard.py check` and report both streams. For `remove`, run `onboard.py remove`, show both streams and only on a successful preview and approval run `onboard.py remove --yes`. Include `--force` in both only if explicitly requested. For `move-state`, run `onboard.py move-state`, show both streams and only on a successful preview and approval run `onboard.py move-state --apply`. For an authorized finish (see table) run `onboard.py move-state --finish` instead. Report all output including `check by hand:` and stop.
5. For `setup` run `onboard.py setup --dry-run` with the requested options, including `--init` only for onboarding. To replace hand edits only on explicit request, preview with `onboard.py setup --dry-run --force` and the same other options. Show the diff and stderr including `--init would` lines.
6. Stop on a failed preview or an empty diff. Report any skipped blocks. Preview any changed options again before approval. Otherwise ask once whether to apply the diff.
7. On approval run `onboard.py setup` with the preview options except `--dry-run`, then report its output and `onboard.py check`.

Not a Git work tree: when `onboard.py` exits 1 with `not a Git work tree`, it wrote nothing. Make one AskUserQuestion call (header `Not a repo`) with these options, each with a one-line consequence:
- `Run git init here (Recommended)`: creates a repository in this folder and onboards it.
- `Use another folder`: reruns onboarding from the folder you name.
- `Stop`: changes nothing.

On the first, run `onboard.py ask --git-init` only with consent. For a request without arguments, handle its output and exit code in step 1 without rerunning `ask`. Otherwise retry the original request. On the second retry in the named folder. On the third stop. Without AskUserQuestion use numbered plain text.

Rules:
- The script writes every file. Write no file text yourself, and never hand-edit the managed blocks or `docs/layout.md` output to work around a report.
- On a parse error (exit 1 naming a file and line), report the file and line and stop. Do not retry or patch the file.
- The default homes include `goals/` and `kpi/`. Setup lists them in the docs guidance and never creates either folder empty. `docs_check.py` rules G-1 to G-5 check their files.
- The default homes include `designs/` for write-once grill designs. A `docs/layout.md` that lists its homes gains `designs/` only when the repository adds it under `## Homes` (and its `## Kinds` row, when the layout has that table); setup does not rewrite an existing `docs/layout.md`.

## Standing authorization: managed-block refresh

Maintainer decision 2026-10-09, amended for folder contracts and, 2026-12-14, for typed repositories. A factory may refresh stale managed blocks in its own repository without asking, under this rule and nothing broader:
1. Run `onboard.py check`, then `onboard.py setup --dry-run`.
2. If the diff touches only managed blocks: `<!-- sdlc:managed:start -->` blocks inside folder contracts under `docs/` (`docs/**/CONTEXT.md`, or in a repository whose `docs/layout.md` declares no `## Folder contracts`, `docs/**/AGENTS.md` and the `CLAUDE.md` stubs beside them), the generated lists in `docs/**/INDEX.md` of a typed repository, and the `sdlc:routes` block of the root `AGENTS.md` (nothing outside a managed block), run `onboard.py setup --yes` and commit the result in that repository. This replaces the step 6 question.
3. Never run setup when the dry-run shows the root entry (beyond its `sdlc:routes` block), a template version change, a new managed file, or a deleted one. Never pass `--init`, and never `--force` over a hand-edited block. Never run `onboard.py start` or `onboard.py mode`: how a person works is the person's choice. Never run `onboard.py remove`, `onboard.py migrate-context` or `onboard.py move-state`, with or without a flag: moving a repo to the typed folder files (`docs/` and `.sdlc/`) or out of `.sdlc/`, and removing an entry file take the maintainer's explicit command. Never run `tickets.py migrate-size --apply` under this rule. Never run it in another repository.
4. Otherwise report to the maintainer with the dry-run diff and stop.
