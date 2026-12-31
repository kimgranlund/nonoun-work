# Owner threads

Detail for section 2 of [SKILL.md](../SKILL.md). Section numbers below are sections of that file.

A **goal thread** builds one thing and is resolved when it is done. An **owner thread** stays open, looks after one area, reviews changes to it, writes what it learns into the repository and builds little. A goal thread consults an owner only when it touches that owner's area.

## Which owners to set up

A new project starts with the five marked **always**. Add another when its condition becomes true, not before. Until releases are regular, `verification-engineer` handles them and there is no `release-engineer`.

| Owner | When | Owns | Wakes on |
|---|---|---|---|
| `project-lead` | **always** | the goal, priorities, the Project status page (section 15), and settling a disagreement between owners | a new request, or a decision that is needed |
| `plan-engineer` | **always** | research, ideas and plans; it consults the owners a plan touches | an idea or an open question; a small fix skips it and goes straight to a goal thread |
| `context-engineer` | **always** | folders, entry files, routing, and the format and place of registries | a new folder or contract, and a regular check |
| `triage-engineer` | **always** | bugs, issues and user feedback, each one sorted and handed on | a new report |
| `verification-engineer` | **always** | proof that work is ready to merge, and leftover worktrees | work that is ready to merge |
| `domain-expert` | the project has a subject of its own, such as music, health, law or finance | what is true in that field: research, sources, terms, methods, and advice on direction | a question about the subject, a plan or claim that rests on it, and a regular look at what changed in the field |
| `contracts-engineer` | others call the project's code, or two of its parts share an interface or a database | what the parts agree on: API shapes, commands, database schema and migrations, shared types; pure functions with effects at the edges | a change to one of these, or a plan that needs a new one |
| `system-ui` | it has a UI | tokens, components, layouts, UI guidelines, and their registry entries | a change to one of these |
| `system-voice` | it has public writing or a brand | the words: the lexicon and the style guides, as one shared core with a variant per surface | new product, docs or marketing copy |
| `release-engineer` | it ships versions | the release plan, versions and changelogs | a schedule, or enough finished work |
| `security-engineer` | it has logins, personal data, payments or many outside packages | those risks | a change to one of these |
| `eval-engineer` | the product itself uses AI | evals and the gates they feed | a change to a prompt, a model or a tool |

**Title.** The role name is the title (`plan-engineer`). The verb-first title rule in section 2 is for goal threads, and an owner thread does not end with a goal. The one exception is `domain-expert`: its title names the field, as in "Music synthesis expert".

## Rules for every owner

- An owner does not build features. A new feature is a new brief for a goal thread, not a new owner.
- Threads do not see each other's conversations. Send an owner a complete brief: the question, the files or PR, and what the answer is for. The owner answers from that brief and the repository.
- An owner reports what it finds, and the goal thread applies it. An owner changes only its own area's files, and only while no other thread is writing there. While it does, it counts as a writing thread (section 6).
- `verification-engineer` gives each piece of work to a fresh checker that has not seen the building. It does not judge the work from its own long conversation.
- Whoever opens a worktree closes it. `verification-engineer` looks for leftovers and asks the thread that opened each one to close it.
- `context-engineer` owns the format and place of registries. `system-voice` owns the words. `system-ui` and `contracts-engineer` own their own entries.
- `domain-expert` says what is true in the field and advises on direction. `plan-engineer` turns that into steps. `project-lead` decides priorities. The person decides the goal.
- What an owner learns goes to the home that `code-projects:memory` names, never only in the thread.

## Template

Keep these five lines for each owner on one page in the repository, and link it from the project instructions, so that every thread can see whom to ask. The owner thread's first message points to its entry.

```
<role name>
- Owns: <the area, and the folders or files that hold it>
- Wakes on: <the events, and how often it checks if it has a regular check>
- Decides alone: <what it settles without asking>
- Hands over to: <who gets what is outside its area>
- Writes down in: <the files or pages that hold what it learns>
```

The examples are for NOISE, a browser-native modular synth. Replace the paths with the project's own.

### The five a project starts with

**project-lead**
- Owns: the goal as `docs/INTENT.md` states it, the order of work, and the Project status page.
- Wakes on: a new request, a decision that is needed, or two owners who disagree.
- Decides alone: what is worked on next, and which owner's advice wins when two conflict.
- Hands over to: the person for a change to the goal; `plan-engineer` for a request that needs a plan; a goal thread for a small fix.
- Writes down in: `docs/decisions/` for decisions; the status page is rebuilt, not written by hand.

**plan-engineer**
- Owns: research into options, ideas not yet started, and plans.
- Wakes on: an idea or an open question, such as "should patches be shareable by link?".
- Decides alone: how a plan is split into goal threads, and which owners it consults.
- Hands over to: `project-lead` for the priority of a finished plan; goal threads for the steps, one brief each.
- Writes down in: `docs/plans/`, one page per plan; a settled choice goes to `docs/decisions/`.

**context-engineer**
- Owns: the folder layout, the entry files, the routing table in `AGENTS.md`, and the format and place of registries.
- Wakes on: a new folder or contract, and a route test once a month.
- Decides alone: where a file lives, and what an entry file links to.
- Hands over to: the owner of the subject for what an entry says; `project-lead` for a layout change that moves other threads' files.
- Writes down in: the entry files themselves, and `tests/routes.md` for the route test.

**triage-engineer**
- Owns: the list of bugs, issues and user feedback.
- Wakes on: a new report, such as "the filter clicks when I turn it fast".
- Decides alone: whether a report is a bug, a request, a question or a duplicate, and how urgent it looks.
- Hands over to: a goal thread for a clear bug, with the steps that show it; `plan-engineer` for a request; `project-lead` for anything urgent enough to change the order of work.
- Writes down in: the issue itself: its kind, how to reproduce it, and who has it now.

**verification-engineer**
- Owns: the proof that a piece of work is ready to merge, the list of open worktrees, and releases until they are regular.
- Wakes on: a goal thread that says its work is ready.
- Decides alone: whether the proof is complete, and what a fresh checker must look at again.
- Hands over to: the goal thread for every fix; the person for a change to the merge gate, or one that loosens a protected check (section 5).
- Writes down in: the PR's Review section for each result; `docs/decisions/` for a change to how work is proved.

### Two that join when their condition is true

**Music synthesis expert** (the `domain-expert`)
- Owns: what is true about sound synthesis: oscillators, filters, tuning, and the terms players use.
- Wakes on: a question about synthesis, a plan or a claim in the docs that rests on it, and a look at what changed in the field every three months.
- Decides alone: whether a statement about synthesis is right, how sure we are, and which source backs it.
- Hands over to: `plan-engineer` for what to build from a finding; `project-lead` for advice on direction; a human professional for the questions listed below.
- Writes down in: `docs/knowledge/synthesis.md`, routed from `AGENTS.md`; `docs/decisions/` when a finding changes a rule.

**contracts-engineer**
- Owns: `schemas/`, the module manifest format, the saved-patch format and its migrations, and the shared types.
- Wakes on: a change to one of these, or a plan that needs a new one.
- Decides alone: the shape and name of a field, and whether a change breaks a caller.
- Hands over to: a small goal thread for each contract change; the person for a breaking change (section 5); `context-engineer` for where a registry lives.
- Writes down in: the schemas and types; `docs/decisions/` for the reason behind a breaking change.

## More about domain-expert

- Each finding is one line with its source, the date it was checked and how sure it is: `<finding>. Source: <link>. Checked: <date>. Sure: high, medium or low.`
- Findings live in a knowledge home the repository routes to, so a fresh thread can reach them from the root entry file.
- A finding that changes a rule becomes a decision record.
- Most of what it reads comes from the web, so rule 8c of [agent-work.md](agent-work.md) matters most here.
- It says when a question needs a human professional, such as a doctor, a lawyer or an accountant: when a wrong answer could harm someone, break a law or cost real money. It names the kind of professional and the question to ask, and does not answer in their place.

## More about contracts-engineer

- A contract change is its own small goal thread, and it lands before the work that uses it.
- One thread at a time writes contracts.
- A change that breaks a caller names every caller and the way over to the new shape.
- A migration says how to go back, or says plainly that it cannot be undone.
- What stays inside one part is not a contract. The part's own thread changes it freely.

## Who keeps the words, kinds, relations and knowledge

| Kind | Answers | Who decides | Where |
|---|---|---|---|
| Lexicon | what we call it | `system-voice` for public words; each owner for its own area's terms | one word list per repository |
| Taxonomy | what kind it is | the owner of the area | the same word list, as broader and narrower terms, or the knowledge stack's taxonomy file |
| Ontology | how things relate, and what follows from it | `contracts-engineer` for data and types; `domain-expert` for the field | schemas and types, plus a short model page when needed |
| Registry | what we have | the owner of the area | generated from a small manifest per item |
| Knowledge | what we learned or decided | `domain-expert` for research; `project-lead` for decisions | references, decision records and dated reports |

- The owner of a subject decides what is true. `context-engineer` decides how and where it is stored, and covers any row whose owner the project does not have.
- Whoever changes a thing updates its record in the same change.
- Start with a flat word list. Add structure only after a real mix-up. A project that already has the separate files of the knowledge stack (`code-projects:context`, stage 2) keeps them.
- Keep one word list per repository. In a project with the knowledge stack that list is the lexicon; the taxonomy and ontology files beside it say what kind a thing is and how things relate, and use only the lexicon's words. When two areas use a word differently, record both meanings in the list.
- A word is retired, not deleted, so that a check can still find it.
- Any thread can propose a term. It brings two places that use the term, or one real dispute about it.

## Local verification instead of CI on every PR

This is a choice the person makes. Ask at setup; without a yes, sections 4, 5 and 12 apply as written.

With it, the same checks CI would run are run locally, on a clean checkout of the PR's latest commit after it is rebased on main. The run leaves a record: the full commit id, each check with its result, the date, and who ran it. Keep the record on the PR, because a file inside the commit cannot name that commit. The merge relies on the record: whoever merges compares its commit id with the PR's latest commit, and a new commit needs a new record. Hosted CI runs once per release, on the commit to be released, and a failure stops the release.

Below, "a good record" means one that names the PR's latest commit and shows every check passing.

**Section 4, replaced**

| Rule in `SKILL.md` | With local verification |
|---|---|
| Quick: "Auto-merge when CI is green" | merge on a good record |
| Standard: "let CI verify, and auto-merge" | run the checks locally, then merge on a good record |

**Section 5, replaced**

| Rule in `SKILL.md` or [Repository setup](repository-setup.md) | With local verification |
|---|---|
| Quick reviewer tier, no change of behaviour: "no review, CI only" | no review, a good record only |
| The agent reviewer merges when "CI is green" | it merges when the PR is good and has a good record |
| "Threads run the tests locally before they push" | they may push a draft first; the full local run comes before the PR is marked ready |
| "CI runs only when a PR is marked ready" | no CI runs on a PR; PRs still open as drafts, and ready means the record is there |
| "Scope by path inside one job" | the same tested scope script picks the local checks, and still runs everything when shared inputs change; the local command sets the skip flag that the workflow would set |
| "Offer a full run through `workflow_dispatch`" | that full run is the one run per release; there is still no CI on push to main |
| "A new push cancels the older run" | a new push makes the older record worthless |
| The merge-gate workflow runs on `pull_request_target` | whoever merges runs the gate script and path list from main, never the PR's own copy |
| The gate adds and removes `waiting-on-<login>` | whoever runs the gate script does it |
| Prerequisite: "CI, branch protection that requires it, and auto-merge enabled" | branch protection still requires a PR but no hosted check, and GitHub auto-merge is off, because nothing would hold it back |
| Setup: a workflow reads the Lane field and turns on auto-merge or adds `needs-human` | whoever merges reads the field and the Review section; a Deep PR still gets its label |
| Setup: a throwaway Quick PR "that merges itself" | a throwaway Quick PR merged on its record, after the merge was refused once with an old record |
| Setup: "Until the branch rules are active", draft PRs only | draft PRs only until that throwaway PR has passed |

**Section 12, replaced**

| Rule in `SKILL.md` | With local verification |
|---|---|
| The gate reads the PR's live state and runs again when CI finishes | whoever merges reads the PR's live state and latest commit right before merging |
| The gate waits for a required check that was not skipped, and turns auto-merge off when a PR returns to draft | a skipped or missing check is not a pass, and a draft is never merged |

**The others stay.** In section 4: plans, self-review, the independent review of every change of behaviour, the smallest lane that fits and the limit on re-plans. In section 5: small PRs, assigning the person instead of asking for their review, versioning, review before the PR, the reviewer tiers, what goes to the person, the protected tests and checks, the invariant checks, that no PR may change the gate that merges it, the 48-hour rule and its scheduled stale label (it runs no checks), no stacked PRs, the cached toolchain and short-lived CI artifacts for the release run, path rules, labels, the PR template, proving each check with a planted mistake, and the committed ruleset. Section 12 has only the two rules above; both apply again as written to any hosted check the person keeps on PRs.
