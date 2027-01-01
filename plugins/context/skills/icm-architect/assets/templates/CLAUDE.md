# {Workspace name}

{One sentence: what this workspace is and what leaves it.}

{Keep only rows for folders you use. Replace placeholders with actual paths.}

## Where things live

| Folder | What it holds |
|---|---|
| `stages/CONTEXT.md` | find a stage contract by name |
| `_shared/` | factory: rules and reference that never change per run |
| `_templates/` | blank starters — new work is a copy, not a blank page |
| `setup/` | one-time factory configuration |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| choosing a stage for run {id} | `CONTEXT.md` | check prior output approval |
| asked for status | scan `stages/*/output/` for {id} | report what exists |
| setting up for a new user | `setup/questionnaire.md` | answers written to `_shared/` |

## The one rule

Nothing moves to the next stage until a person has read the output of the last one.
