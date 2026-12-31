# Handoff

The reader is an engineer or an agent in the kit's repo who hasn't seen this work. Give a folder with the built page, its record, adapter and skin, screenshots, and a `HANDOFF.md` of about two pages.

## Before writing it

- Record the repo, version, commit and date it was built from.
- Read the repo's agent file and recorded decisions, and list where the design meets one.
- Run every command in the document from a fresh copy of the folder.

## Shape

```markdown
# Handoff: <kit> component page template

Paste this to start:
> Read HANDOFF.md. Settle its first decisions with me, then do the first pull request only.

## Goal
Two or three sentences. Say that the template is a reference to port from, not code to drop in, and that nothing in the repo has been changed.

## What the site does well, and what gets in the way
Keep: …
| Problem | What was seen |

## What's in the folder
| Path | What it is |

## Run it
Commands, with what a good run prints and how long it takes.

## The page
Layout at each width. Sections in order, each with its source, and how many components have it.

## Decisions for the owner
1. **Topic (before which pull request).** The conflict, in a sentence or two.
   - A. … **Recommended:** why.
   - B. … What it costs.

## Do it in three pull requests
### PR 1: Markdown files and llms.txt
What to change, in which files.
Done when: checks that pass or fail.
### PR 2: section order and navigation
### PR 3: one component's picker, code switch and drawing

## Facts worth keeping
What was measured, and what surprised you.

## Worth a look in the kit
Faults found on the way, with the numbers. These are not part of the work.

## Not done
What was not tested, and what only works for one component.
```

## Order of the pull requests

Markdown and `llms.txt` come first: they change no page and help agents at once. Section order and navigation come next, since every page gains. The picker and the drawing come last, on one component. Each step is useful if the next never happens.

Count before promising. "Every component gets a matrix" means nothing if three of fifty have variants: write the count beside the section.

The repo's rules win over the handoff wherever they disagree. Say so in it.
