---
name: memory
description: "Decide where a project fact lives (memory, docs or instructions) and audit memory at thread end; use for 'where should this fact live'. NOT for project instructions (code-projects:instructions), entry files (code-projects:context) or cloud setup (dev-tools:claude-code-projects)."
---

# Memory for Claude Code projects

A fresh session starts with no history. Anything it needs that isn't written down, it asks the person again. This skill makes sure each fact a thread learns ends up in exactly one place a later session will read, whether or not project memory is turned on.

Memory is one home among several, not the only one. Most facts belong in the repository, where every tool, person and reviewer can see them. Project memory holds only the short operating facts that belong to no file.

## The homes table
Put each fact in the first row that fits. One home per fact; everywhere else links to it.

| kind of fact | home | example (NOISE) |
|---|---|---|
| How the work runs: threads, lanes, reviews, models | project instructions (`code-projects:instructions`) | "Questions to Kim go as lettered options" |
| Purpose and architecture principles | `docs/INTENT.md`, one id per principle | "The audio thread never allocates" (as a principle with an id) |
| A settled choice and its reason | a decision record in `docs/decisions/` | "0003: each module is its own Wasm, called through a function table" |
| A rule for the code everywhere | `CLAUDE.md` / `AGENTS.md` | "Every route is a cable" |
| A rule or fact about one folder | that folder's `CONTEXT.md`, or `.claude/rules/` | "Port and param ids MUST be lexicon terms" |
| A name or term | the lexicon | "`depth`: modulation depth, 0 to 1" |
| A short operating fact that fits no file | **project memory if it is on; otherwise the project's designated Facts home (see below)** | "A review request on Kim's own PRs fails, so assign Kim instead" |
| Progress, ids and what is waiting in one thread | that thread's own messages and checklist, not a shared file | |

## Operating facts
- One line each: the fact, its source (a PR, a decision, a message link) and the date it was learned.
- Keep the list short: about 30 lines. Past that, some of them belong in a file from the table above; move them.
- Never put a rule or a decision here. If it constrains future work, it is a decision record or an instructions line.
- Never put secrets, tokens or personal details here.

### When project memory is off
- The facts live in a `## Facts` section, in the same one-line form, in the home the project already designates: the file a route from the root `AGENTS.md` leads to that has a `## Facts` section (a `docs/operating-notes.md`, say). Follow the repository's context profile and local conventions (`code-projects:context`, Profiles and local conventions); under the lean repository profile there is no root `CONTEXT.md`, and none is created for this.
- No designated home yet: under the full layout, add the `## Facts` section at the end of the root `CONTEXT.md` and route to it from `AGENTS.md`. Otherwise, or when two routed files both carry a Facts list, ask the person which file is the home before creating or moving anything.
- Write the fact once. If it already lives anywhere in the repository, link to it instead of copying it.
- The list is append-only within a PR, so parallel threads rarely conflict. If two PRs both add a fact, the second rebases and keeps both.
- When asked to "remember" something, say in one line that memory is off and where you wrote it instead.

### When project memory is on
- Read memory first, then the repository.
- Write operating facts to memory, and replace the Facts list in its home with one line that says memory holds them.
- Don't copy into memory anything that already has a home in the table: it will drift from the original.
- Memory is replaced as a whole when saved, so read it again right before writing.

## Start fresh
A long thread carries old guesses along with the facts. Start a new one when:
- the task is finished. The next task gets its own thread; an owner thread stays open.
- two corrections of the same mistake have failed. A third in the same thread argues with the same wrong idea.

Write down first, because the new thread sees nothing of this one:
1. The facts, through the audit below.
2. Every safety rule that was only said in chat, such as "never touch the live patches". It goes to its home in the table as soon as it is said, not only now.
3. For unfinished work, a new brief (`code-projects:instructions`, `references/agent-work.md`): the last commit, what was tried, why each try failed, and what is left. If you use the pickup prompt from `code-projects:transfer`, point it to this brief.

## End of thread: audit and promote
Before resolving a thread, take five minutes:
1. List the facts this thread learned or relied on that weren't written down.
2. Put each in its home from the table.
3. If a fact in memory or the Facts list is now wrong, fix or delete it, with the source of the correction.
4. If a fact appears in two homes, keep the one higher in the table and delete the other.
5. If an operating fact has been needed by three threads, promote it to a file (usually the nearest existing `CONTEXT.md` or a decision record; create none the profile does not ask for).
6. If the thread opened, merged or closed a PR, or asked or answered a question for the person, make sure the Project status page is rebuilt (`code-projects:instructions`, section 15).
7. If a mistake came back that was corrected before, writing it down again is not enough: take the four steps in rule 6 of `references/agent-work.md` in `code-projects:instructions`.
8. Say in the thread's last message what you recorded and where.

Optional, at a milestone or when the person asks: a read-only review of which lessons could improve reusable tools across projects, sorted into local facts, duplicates of known issues and new proposals, with privacy and authorization rules applied before anything is shared. See [milestone review](references/milestone-review.md).

A weekly scheduled digest may run the same audit across the project. Like every scheduled task it only reports (`code-projects:instructions`, section 2).

## Worked example: NOISE
Project memory is off. Decisions already live in `docs/decisions/` and `docs/decisions.md`, and folder rules in each `CONTEXT.md`; `docs/INTENT.md` is being added by the review-process work. What NOISE lacks today is a home for operating facts such as "assign Kim instead of requesting review" and "CI's browser smoke test uses the runner's Chrome (PR 22)". With this skill they go in a Facts list at the end of the root `CONTEXT.md`. A thread that adds a chorus module then reads `AGENTS.md`, the Facts list and `modules/CONTEXT.md`, and needs to ask Kim nothing.

A repository on the lean profile instead routes "run something the way CI does" from its root `AGENTS.md` to an existing `docs/operating-notes.md` with a `## Facts` section. The fact goes there, once; no root `CONTEXT.md` appears, and a fresh session finds it by following that one route.

## Checklist
- Every fact the thread relied on has one home, listed in the table.
- No decision or rule lives only in memory or chat.
- The Facts list (or memory) is under about 30 lines, each with a source and date, in the one home the project designates; nothing was created or moved to make room for it.
- The thread's last message says what was recorded and where.
