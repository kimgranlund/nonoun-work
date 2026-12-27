---
status: accepted
owner: maintainer
---
# Skill improvements: scope from seven requests for input

Scope note of 2026-12-27 for [#708](https://github.com/kimgranlund/nonoun-work/issues/708) (`sdlc`), [#732](https://github.com/kimgranlund/nonoun-work/issues/732) (`fill-worksheet`), [#733](https://github.com/kimgranlund/nonoun-work/issues/733) (`explore-variants`), [#738](https://github.com/kimgranlund/nonoun-work/issues/738) (`ui-design-system`), [#741](https://github.com/kimgranlund/nonoun-work/issues/741) (`ui-geometry`), [#748](https://github.com/kimgranlund/nonoun-work/issues/748) (`repo-organization`) and [#750](https://github.com/kimgranlund/nonoun-work/issues/750) (`context-system`). The maintainer saw 24 ideas side by side and chose all of them. The requests stay open until January, and later answers become follow-ups.

Contents: [Who answered](#who-answered) · [What all answers share](#what-all-answers-share) · [Answers and decisions](#answers-and-decisions) · [Order](#order) · [Left out](#left-out) · [Not known](#not-known)

## Who answered

| Request | Projects | Kinds of project without an answer |
|---|---|---|
| `sdlc` | 9 | those that use lanes and write areas |
| `fill-worksheet` | 10 | many texts in several languages; several people who decide |
| `explore-variants` | 11 | none |
| `ui-design-system` | 8 | no written design system; design files first |
| `ui-geometry` | 9 | apps used mostly by touch |
| `repo-organization` | 9 | small repositories |
| `context-system` | 10 | small repositories; no instructions for agents |

All answers were posted from one account, and many projects answered several requests. Count them per request and never as independent. "Seen" means that a project says it saw something in its own code. We checked none of it.

## What all answers share

Many projects never used the skill, because they already had something of their own that does part of the job. So every improvement has to:

- read what the project already has (its list, its script, its tests) and work beside it;
- give a first useful result when nothing is prepared, or say what is missing;
- say what it did not look at. A silent gap was behind most of the reported faults.

## Answers and decisions

"First" counts the projects that want the candidate built first.

### ui-design-system

7 of 8 want a check against drift first, 1 wants agents to use what exists. In most reported cases all names were right and the result was wrong: another fill, two states that look the same, a key that does nothing. An owner added two points: put sizes in order by one written rule before any component, and take Radix as the list of parts unless the project has its own.

| Idea | What it does |
|---|---|
| What people see | Opens the same control in the guide and in the product, and compares what is on screen in every state. A difference that is meant is accepted once, with a reason, and stays visible |
| Is a copy left? | Lists texts, values and formulas in the guide that could be loaded from the product |
| What it does | Presses every control in the guide's examples and reports where nothing happens |
| What is missing? | Compares the project's parts with a list from outside, when a system is created or audited, not every day |

### ui-geometry

7 of 9 want difficult conditions first, 2 the lasting check, and all 9 name both. The usual fault is a correct length in the wrong place.

| Idea | What it does |
|---|---|
| Try it when it is hard | Opens pages narrow, with text at 200 %, long labels and a low window, and names the smallest case that fails |
| Compare with the neighbour | Checks relations: an inner corner fits the outer one, two texts start on one line |
| Every size from one rule | Computes each size again from the project's own rule and names those that do not follow |

### fill-worksheet

6 of 10 want a value shown in its place first. The other four chose four different candidates. A project with 148 assumed decisions found 53 of them wrong for the person while all tests were green. Below about 10 to 20 values the chat wins.

| Idea | What it does |
|---|---|
| In its place | Shows the value where it will appear, live while typing. Allowed values are offered as choices |
| Is this right? | Lists what agents assumed; keep is one click, change opens the likely alternatives, and "wrong question" is an answer |
| Look before it writes | Shows what a paste will change before anything is written, and refuses a field that changed since |
| Short way in the chat | Up to about 15 values are asked in the chat, with sources and one saved record |

The builder also becomes one file with a checksum on every GitHub release (#749).

### explore-variants

6 of 11 want the choice carried into the product, 3 a short way, 2 answers made of real parts. In one project 87 of 91 questions had two or three answers.

| Idea | What it does |
|---|---|
| It comes with checks | The choice leaves with a list of cases to test and a record: what was asked, what the person said, what the builder decided alone. "Not judged" is never "rejected" |
| Short way | Two or three answers with real parts and a letter in the chat |
| Only what the product can do | Marks what the project's rules forbid and lists every place the choice will reach |

Two more decisions: a variant the agent believes is wrong no longer earns a place, and the recommendation is shown only after the person has marked.

### repo-organization

4 of 9 want the map of mentions first, 4 the comparison, 1 the check for others at work. Mentions in ignore lists, search patterns and rules fail without a sound.

| Idea | What it does |
|---|---|
| A map of every mention | Lists every place that names a path, sorted by kind, with what would notice a break |
| Who is in the way? | Lists branches, worktrees and sessions that touch the folder, before each step |
| Compare before and after | Two builds of the old state and one of the new, every difference, and every use that was never tried. #746 is part of it |

### context-system

6 of 10 want trials first, 2 the check for outdated rules, 2 the list of what holds each rule. Dead links are mostly solved. What remains is a wrong conclusion from the right text, or an old sentence with only valid names.

| Idea | What it does |
|---|---|
| Try it with a fresh agent | Tasks in the person's own words, a fresh agent, and a kept result that separates finding the text from the right conclusion |
| Who still says the old thing? | After a decision changed, lists the sentences, numbers and hand-kept lists that still describe the old one |
| What holds each rule? | One table: the rule, what notices when it is broken, and an example that must fail |

### sdlc

4 of 9 want one form for messages between tools, 3 one list for the person, 2 planning by shared files. 4 projects asked for something that was not on our list: a quiet time on a shared computer.

| Idea | What it does |
|---|---|
| One list of what waits for you | Questions, approvals and finished checks together, each with evidence, a recommendation and what a yes does not cover |
| Book the computer | A quiet time that sessions see before they start a heavy check |
| One form for a request | A review or handover on the pull request, bound to one commit |
| Plan around what is shared | Says before work starts which tickets can run together and which files somebody has to join |

## Order

The first ticket of each skill comes first, in this order: what most projects wanted. One ticket per skill at a time, at most four writers. The ideas with the least support come last: the outside list, every size from one rule, planning around shared files, and the check for others at work, which goes along with the map.

The tickets are T-1371 to T-1390. Each names its skill in the title.

## Left out

- `fill-worksheet` for several people: nobody asked for it.
- `ui-design-system`, a trial whether agents use what exists: it becomes a case of the trials in `context-system`.
- Rewriting history or public addresses after a move.
- A general tool that writes answers back into any file format: 3 of 10 said it would not have helped.
- `testing-review` (#714) and `model-gateway` (#715): decided before, with tickets of their own.

## Not known

- Whether a skill that a project never used gets used after these changes.
- Everything about the kinds of project in the first table that did not answer.
- What each improvement catches in a real project. The examples the maintainer saw were drawings, and some of their rows were made up. No ticket may use them as evidence.
