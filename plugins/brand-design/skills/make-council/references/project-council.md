# A council in the user's own project

The layout, write order and check for "Project-local instance" in [the skill](../SKILL.md). One
council holds all the content. Each host gets thin files that point to it, so an edit to the council
reaches every host.

## Files

`<name>` is the council's folder name and `<handle>` a convener's name from `## Role agents`.

| File | Host | Holds |
|---|---|---|
| `council/skills/<name>/SKILL.md` | all | The convening procedure and the dispatch instructions, which choose the critic shell |
| `council/skills/<name>/references/roster.md`, `critics/` | all | The roster and the personas |
| `council/agents/<handle>.md` | all | The whole role text of one convener |
| `.claude/skills/<name>/SKILL.md` | Claude Code | `name`, `description` and a `Source:` line |
| `.claude/agents/<handle>.md` | Claude Code | `name`, `description`, `tools`, `model`, `effort` and a `Source:` line |
| `.agents/skills/<name>/SKILL.md` | Codex | `name`, `description` and a `Source:` line |
| `.codex/agents/<handle>.toml` | Codex | `name`, `description` and `developer_instructions` with a `Source:` line |

A `Source:` line is one line that starts with `Source:` and then the path in backticks, from the
project root, in the exact case on disk. A relative symlink from the host's skill folder to the
council folder also passes the check. Neither host scans `council/` itself, so the council shows up
once.

The Chair needs no project file. Claude Code dispatches `brand-design:council-chair-agent`, and on
Codex the council runner reads the Chair's text from the installed plugin. Codex has no other
brand-design agents, so a convener always needs its TOML file there.

Never write the plugin's install path into the project: it differs per machine and per version.

## Write order

1. Ask for hosts. List the files above plus calibration fixtures and any private map.
2. Look at each path before you write anything. If a file exists, leave it as it is, report the path
   and what you would have written, and ask. The same holds for `.claude/settings.json`,
   `.codex/config.toml` and hooks: this setup needs none of them, so it does not touch them.
3. Append the name map to the project's `.gitignore`, without changing its other lines, for example
   `/council/skills/<name>/.name-map.md`. From the project root set `MAP` to that path
   **without** its leading slash. Run `git -c core.excludesFile=/dev/null check-ignore "$MAP"`
   and continue only if it prints the path. Report conflicting rules and stop.
   Keep the ignore rule even in a fictional rehearsal. Outside Git never write private data.
4. Prepare the skill, roster and role texts before `make-critic`. Add the thin files last.
5. Run the check for the chosen hosts and fix every `FAIL` line.
6. When the user has committed the files, clone the repository into an empty temporary folder and
   run the check there. That shows what another person gets.

## Example

A fictional council for bakery labels, for both hosts. The selftest of `scripts/roster_check.py`
writes these files into a temporary project and checks them, so they pass as shown. The convening
skill, the personas and the role text are shortened: write yours in full, from steps 2 and 6 of the
skill and `make-critic`.

File `.gitignore`:

```
/council/skills/bakery-council/.name-map.md
```

File `council/skills/bakery-council/SKILL.md`:

```markdown
---
name: bakery-council
description: Convene the bakery council on a bread label. NOT for recipes.
---

# bakery-council

Roster: `references/roster.md`. Mechanics: brand-design's `council-rules`.

## Dispatch

- Critic shell: `brand-design:brand-judge`, one dispatch per critic, unnamed, with the persona,
  the label and the context inlined.
- Claude Code: dispatch the shell with the Agent tool.
- Codex: use the runner in brand-design's `check-brand-council`, `references/codex.md`. Find it in
  the installed plugin through the path of that skill.
- Phase 2: follow the plugin's deliberation dispatch. Only anonymous material goes to the Chair.
```

File `council/skills/bakery-council/references/roster.md`:

```markdown
# bakery-council roster

| handle | sub-councils | role | status | seated | fixture |
|---|---|---|---|---|---|
| crumb-c | label | lead | active | 2026-12-21 | unpromoted, inline |
| crust-k | label | member | active | 2026-12-21 | unpromoted, inline |

## Groups

- leads: label=crumb-c

## Role agents

- chair: brand-design:council-chair-agent
- label: bakery-label-convener
```

File `council/skills/bakery-council/references/critics/critic-crumb-c.md`:

```markdown
# Crumb C.

Reads a label as a shopper with an allergy. Asks what is missing.
```

File `council/skills/bakery-council/references/critics/critic-crust-k.md`:

```markdown
# Crust K.

Reads a label from two meters away. Asks what the eye finds first.
```

File `council/agents/bakery-label-convener.md`:

```markdown
---
name: bakery-label-convener
description: Convene the label sub-council of the bakery council.
---

# bakery-label-convener

Read `council/skills/bakery-council/references/roster.md`. Convene its active `label` critics only,
with the critic shell and the host route in the Dispatch section of
`council/skills/bakery-council/SKILL.md`. Return one phase 1 read.
```

File `.claude/skills/bakery-council/SKILL.md`:

```markdown
---
name: bakery-council
description: Convene the bakery council on a bread label. NOT for recipes.
---

Read the source file completely and follow it. Paths in it start at its own folder.

Source: `council/skills/bakery-council/SKILL.md`
```

File `.agents/skills/bakery-council/SKILL.md`:

```markdown
---
name: bakery-council
description: Convene the bakery council on a bread label. NOT for recipes.
---

Read the source file completely and follow it. Paths in it start at its own folder.

Source: `council/skills/bakery-council/SKILL.md`
```

File `.claude/agents/bakery-label-convener.md`:

```markdown
---
name: bakery-label-convener
description: Convene the label sub-council of the bakery council.
tools: Read, Grep, Glob, Agent
model: sonnet
effort: medium
---

Read the source file completely and follow it as your role. Its path starts at the project root.

Source: `council/agents/bakery-label-convener.md`
```

File `.codex/agents/bakery-label-convener.toml`:

```toml
name = "bakery-label-convener"
description = "Convene the label sub-council of the bakery council."
developer_instructions = """
Read the source file completely and follow it as your role. Its path starts at the project root.

Source: `council/agents/bakery-label-convener.md`
"""
```

For one host, leave out the other host's two files.

## What the check covers

The [skill's host check](../SKILL.md#project-local-instance) reports the shared council and each host apart. It
fails:

- a skill entry or role file that is missing, spelled in another case than on disk, or ignored by Git
- a skill entry whose `name` is not the council's folder name, that has no `description`, or whose
  `Source:` is missing, repeated, outside the project, or not the council's `SKILL.md`
- a TOML file that does not parse, or lacks `name`, `description` or `developer_instructions`
- a role file whose `name` is not the handle in the roster, or whose `Source:` is not that role's text
- a convener mapped to a brand-design agent, on Codex, and on either host a handle that no agent has
- a `.name-map.md` that Git does not ignore, even before the file exists

A role file without a `Source:` line may hold the whole role text; that is a warning. File name
equals `name` is this check's convention, so a role is easy to find. Outside a Git checkout, name the
project with `--project`; the ignore rules are then reported as not checked.

A project with its own code to read the replies also runs the
[collector check](../../check-brand-council/references/council-check.md#check-a-projects-own-collector)
before its first paid run.

## What it cannot show

The check reads files. It does not start a host. Status for Codex CLI 0.166.0, 2026-12-21:

- [V] Codex lists a skill from the project's `.agents/skills/`. This free command shows it, with no
  model call and an empty Codex home, from the project root:
  `CODEX_HOME="$(mktemp -d)" codex debug prompt-input hello | grep bakery-council`
- [U] Codex offers the role in `.codex/agents/`. The [Codex guide to
  subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) names that folder for
  project agents, but the command above does not list them. Ask a new session to use the role by name.
- [U] A Codex convener can start the council runner from inside its own sandbox. If it cannot, run
  the convening skill in the main session.
- [U] Claude Code lists the entries. Look for `/<name>` and the agent in a new session.
