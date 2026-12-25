---
name: instructions
description: "Write or revise a project's standing instructions: threads, lanes, reviews, CI, PRs, models; e.g. 'write our project instructions'. NOT for a repo's own process such as sdlc, cloud setup (dev-tools:claude-code-projects), command APIs (dev-tools:app-as-cli), UI kits (design:ui-frameworks) or entry files (code-projects:context)."
---

# Project instructions for Claude Code projects

Use this skill to draft or tighten a project's standing instructions. These are the rules every thread follows. The aim is a project that stays fast as it grows: PRs that don't pile up, process sized to the change, parallel threads that don't collide, and models picked on purpose.

## How to use it
1. Read the project's source material, such as the first thread, existing docs or the repository. Pull out only what is durable: the architecture rules, the vocabulary, the visual direction, and the open decisions.
2. Draft the instructions using the sections below. Fill in the project-specific parts and keep everything else generic. Aim for about one screen; cut anything a thread would do anyway. Ask which owner threads apply (section 2).
3. Show the draft to the person before applying it. Apply it only once they approve.
4. Once approved, create the Project status page (section 15) before any build thread starts. Setup is not done without it.
5. List open decisions explicitly as "Still open: ... Ask before assuming."
6. Where the repository already runs its own process (for example `sdlc`), that process wins where it and these instructions differ, above all on lanes, reviews and models (sections 4, 5 and 7).

## Template

### 1. Project and architecture (project-specific)
- One sentence on what the project is.
- Intent: a short `docs/INTENT.md` in the repo holds the purpose and the architecture principles, one per line, each with an id (`P-003`). Instructions link to it rather than copy it. Reviewers check every PR against it and the decision records, so it is what keeps the project coherent without the person reading every diff. Change it only through a decision record.
- The hard technical rules a thread could break without noticing: threading model, data model, contracts, and invariants.
- Vocabulary: the names and standards to reuse.
- Design direction, if there's a UI.
- Still open: the undecided forks. Ask before assuming either. When one is decided, move it to a "Decided" line and update the decision record in the same change, so no thread asks again.

### 2. Threads
- Two kinds: a **goal thread** builds one thing and follows this section. An **owner thread** looks after one area, stays open and builds little; the rules below on one goal, goal titles and resolving do not apply to it. Which owners, their rules, and local checks instead of CI: [references/owner-threads.md](references/owner-threads.md).
- Each thread has one goal, tied to one layer or deliverable. Title it by that goal: verb first, sentence case, 3 to 6 words ("Build the minimal Rust engine").
  - Name the layer or deliverable inside the goal ("Build the store's undo commands", not "Build undo"). No layer, lane or output prefixes: they spend the characters a thread list shows, and threads that span layers need made-up ones.
  - Put the key word in the first 20 characters, because phone lists cut titles short.
  - No project name, ids, paths or PR numbers in a title.
  - The thread's first message states its finish line: what is true when the thread can be resolved. The title names the goal, not the end state.
  - Rename the thread when its goal changes or narrows.
  - Rejected, so threads don't reopen it: a layer prefix ("engine · …"), an output prefix ("PR · …"), a structured code ("[D] engine — …"), and finish-line titles ("Rust engine plays a note").
- When work drifts into another layer, start a new thread instead of widening the current one.
- A thread ends in something concrete: a PR, a published artifact, or a decision. It says what it produced and what is still open.
- Settled decisions go into the repo with their reason, in `docs/decisions/` (never only in memory, which other tools and people can't see). Where every other kind of fact goes is in `code-projects:memory`. A thread that contradicts a recorded decision flags it rather than quietly diverging.
- Resolve a thread once its output is delivered and nothing waits on it. Move knowledge into docs, schemas or memory, not long chat threads.
- Scheduled tasks only report. They never change code or settings.

### 3. Artifacts and canvases
Use the lightest format that does the job, and update an existing artifact rather than making a new one.
- **System diagrams:** architecture and data flow. Why: structure is easier to judge in a picture. How: one diagram per layer, using project vocabulary, kept current.
- **Design canvases and boards:** mockups, components and token sheets. Why: visual direction must be judged before code. How: options side by side, at real size, with a note per option.
- **Interactive pages:** demos and prototypes. Why: behaviour, sound and motion can only be judged live. How: self-contained, one idea per page.
- **Docs:** specs, decision records and reference. Why: they get read, commented on and kept. How: one doc per topic, ending with decisions and open questions.
- **Repository:** code and schemas. Docs link to them rather than copying them.

### 4. Lanes: size the process to the change
- **Quick:** copy, a config value, a rename, a one-file fix, or a question. No plan, no review step. Auto-merge when CI is green. Small Quick fixes from one thread go out together in one PR.
- **Standard:** one component, one module, or one schema field. A plan of three lines, then build, self-review with `/code-review` at medium effort, let CI verify, and auto-merge.
- **Deep:** core architecture, concurrency or real-time paths, data format versions, and open decisions. A written plan, `/code-review` at high effort, then one independent review on a different model (section 7) that merges if it's good.
- Default to the smallest lane that fits. Allow at most one re-plan per thread. If the work stalls twice, stop and ask instead of looping.

### 5. Pull requests
- Keep PRs small, one concern each, and aim for under about 300 lines of code. Say whether docs and config count toward that.
- If the PR author is the same GitHub account as the person, a review request fails. Assigning them is enough.
- Versioning rules must separate additive changes from breaking ones. A new optional field keeps the version and adds a fixture. A breaking change bumps the version, adds a migration, and waits for a human. "Bump on every change" combined with "a bump needs a human" puts every edit in front of the person.
- Reviews before the PR, not after: the building thread runs `/code-review` on its own diff, sized by lane (section 4), and fixes what it finds before opening the PR. The review checks the diff against `docs/INTENT.md` and the decision records as well as for bugs.
- Reviewer models are tiered by risk, and the reviewer is always a different model from the builder:
  - Quick: no review, CI only.
  - Standard: `/code-review` on Sonnet; if Sonnet built it, Opus reviews.
  - Workflow and dependency changes, in every language (`package.json`, `Cargo.toml` and their lock files alike): Opus at high effort.
  - Deep: Fable at high effort, since Opus builds Deep work.
  The agent reviewer merges when the PR is good and CI is green, and otherwise sends fixes to the owning thread.
- The person reviews only changes to a recorded decision or to `docs/INTENT.md`, changes to the merge gate itself, changes to secrets or repository settings, and anything that deletes data or history. A PR that only adds a new decision goes to the Opus tier; one that removes or changes a recorded line goes to the person, otherwise every new decision lands on them. Everything else is delegated to the tiers above. If the person says they get too many PRs, this list is the first thing to tighten.
- Keep CI lean, because it costs:
  - Threads run the tests locally before they push.
  - PRs open as drafts; CI runs only when a PR is marked ready.
  - Scope by path inside one job, not with workflow-level `paths:` filters, which leave a required check pending forever. A small, tested scope script maps changed files to steps (a compiled-language build only when its folder changed, browser tests only for the code they exercise). It runs everything when workflows, manifests, lock files or the toolchain change, and includes shared inputs (schemas, vocabulary, shared libraries) for any test that reads them. Tests that need a build skip on an explicit env flag the workflow sets, not on `CI=true`.
  - No CI on push to main: merges made by the workflow token don't trigger it anyway. Offer a full run through `workflow_dispatch`, cache the toolchain and build directory, and keep published CI artifacts only briefly.
  - A new push cancels the older run on the same PR (`concurrency` with `cancel-in-progress`).
  - The checks that stay are the invariants an agent could break without noticing: schemas, project-specific checks, and the tests.
- No PR may change the gate that merges it. The merge-gate workflow runs on `pull_request_target` and checks out the default branch, so the gate script, path list and workflow come from main and the PR's own code never runs; under plain `pull_request`, a PR can rewrite its own gate. Changes to the gate files (the gate workflow, the gate script, the path list, the rulesets and `docs/INTENT.md`) go to the person, never to an agent tier, because an agent that can merge them can downgrade every later path.
- When the gate holds a PR for the person, it adds `waiting-on-<login>` and removes it once their label lands or the PR closes; the status page (section 15) lists these. Name the part that needs them (a decisions table, a gate file), not a whole file that also changes for routine reasons.
- A PR open for 48 hours gets merged, closed or split. Don't stack dependent PRs.
- Prerequisite: a repository with CI, branch protection that requires it, and auto-merge enabled.

#### Repository setup that makes this work
- The PR template carries a Lane field (quick, standard or deep), and a workflow reads it. Quick and Standard PRs get auto-merge, and Deep PRs get a `needs-human` label.
- Path rules override the lane: changes to core or real-time code, dependency manifests, `.github/`, or format versions always get the review tier above them, whatever lane the PR claims.
- Keep the paths in one list file, one `<prefix> [tier]` per line, where the tier is opus (the default), fable or the person; when several match, the most senior tier wins. Labels name the reviewer (`review-opus`, `review-fable`, `needs-<person>`), not a generic `needs-human`. Create each label with `gh label create --force` before adding it, which needs `issues: write`.
- The PR template carries a Review section (builder model, `/code-review` level, reviewer model, findings fixed) and a "Calls made" section listing the reversible choices made without asking.
- A scheduled workflow labels PRs open for more than 48 hours as stale.
- Prove that each CI check catches a deliberately planted mistake before relying on it.
- Branch rules usually can't be set by an agent. Commit the ruleset as `.github/rulesets/main.json`, and have the person import it from Settings, then Rules, then Rulesets, then New ruleset, then Import. Tell them to press **Create** with Enforcement status set to **Active**, because importing only fills in the form. Then verify that the ruleset is listed.
- Finish setup with one throwaway Quick PR that merges itself, to prove the path from end to end.
- Until the branch rules are active, other threads open draft PRs only, because auto-merge without required checks doesn't wait for CI.

### 6. Parallel work
- One thread owns one layer and its folders. Two threads never edit the same files.
- Shared contracts (schemas, vocabulary, interfaces) change in one thread and merge first, before anything builds on them.
- No more than 3 build threads at once. Rebase on main before merging, and merge one at a time.

### 7. Models and effort
Name the latest model of each family when writing the instructions.
- **Haiku, low effort:** Quick lane, lookups, renames, formatting, lint fixes, changelogs, digests, and sorting asks into lanes.
- **Sonnet, medium effort:** the default for Standard work. That covers components and modules behind a fixed contract, schema edits, tests, demo pages, and research-based reports.
- **Opus, high effort:** Deep build work where correctness is hard. That covers concurrency, real-time and memory code, compilers and graph logic, and tricky bugs.
- **Fable, high effort (xhigh only for the hardest):** architecture forks, open decisions, and the single independent review in the Deep lane, so the reviewer is a different model from the builder. Use it sparingly and never for routine edits.
- Review follows the same table one step up: whoever reviews is never the model that built (section 5).

### 8. Repository Claude layer (`.claude/`)
Project instructions govern how the work runs. The repo's Claude layer governs the code itself, and is versioned with it.
- **CLAUDE.md:** short. It covers the invariants, the lanes, which layer owns which folder, and links to schemas. It points to the code and docs rather than copying them.
- **Rules (`.claude/rules/`):** path-scoped, one per layer, with only the invariants that are easy to break there.
- **Skills:** repeatable procedures such as scaffolding a unit, a schema or version change, or a domain checklist. Defer any skill that depends on an open decision.
- Keep project instructions for how people work together, and the repo's CLAUDE.md and rules for how the code must be. Don't duplicate them.
- **Agents:** one per kind of work, each pinned to a model and effort level from section 7 in its frontmatter. Keep the builder and the independent reviewer as separate agents on different models, and give reviewers read-only tools.
- **Hooks:** call the same scripts CI runs, so the two can't disagree. Run only the check that covers the edited file, and exit with code 2 so Claude fixes the problem right away. Skip quietly when dependencies aren't installed, and unit-test which check each path triggers.
- Name deferred skills in CLAUDE.md, with the open decision they wait on, so they aren't forgotten.
- Ship the layer as one Standard PR, and grow it only when a pattern repeats.

### 9. Working modes (use cases)
Moved whole to [references/working-modes.md](references/working-modes.md): maintainer, composer, extender, integrator, end user and steward, each with its own entry files.

### 10. Repository context
- What agents read in the repository before changing it (per-folder entry files and routing, the knowledge stack, controlled language for rules, naming for files and folders, and the route test) is set up with `code-projects:context`. The instructions only say that it exists and which stage the project is at.
- Short operating facts that a fresh session would otherwise ask again, and where they go when project memory is off, are covered by `code-projects:memory`.

### 11. Gathering input from the person
- Ask only about choices that change the goal, `docs/INTENT.md` or a recorded decision, or that can't be undone. Make reversible calls yourself, say which one you made, and log it in the thread's output so the person can reverse it later.
- Write every question as lettered options: A, B, C (and D at most). Each option gets one line on what it leads to, and one option is marked Recommended with its reason. The person can answer with just a letter, or a letter plus a note.
- Batch what is left: one worksheet a day for the whole project, with sourced options and a recommendation on each, and the person pastes back the resulting JSON. Keep working on the recommended option while it waits, unless the step can't be undone.
- One or two urgent questions can go straight in chat in that form; anything that can wait goes on the day's worksheet.
- Record each answer as a decision record, so no thread asks again.

### 12. Auto-merge pitfalls
- Marking a PR ready right after a push can skip the auto-merge gate. Make the gate read the PR's live state, and run it again when CI finishes.
- A job skipped by `if: !draft` reports success to required checks. The gate must wait for a run of the required check that was not skipped before it enables auto-merge, and must turn auto-merge off when a PR returns to draft (listen for `converted_to_draft`).

### 13. Command API (for systems agents should drive)
Moved whole to [references/command-api.md](references/command-api.md): named commands with schemas, pure edits with inverses, one registry with thin adapters, effects at the edges.

### 14. UI architecture
Moved whole to [references/ui-architecture.md](references/ui-architecture.md): cascade layers, scale-based color tokens, a folder per level, views through queries and commands.

### 15. Project status page (made at setup)
The person never searches GitHub for what waits on them. Setup publishes and pins one **Project status** page, **Waiting on you** first, linked from the instructions and the root entry file. It is rebuilt on every PR open, merge or close, every question to the person and answer, and at thread end. A report-only daily digest lists what waits and flags a missing or stale page. Contents, setup steps and proof: [references/status-page.md](references/status-page.md).

## Scheduled tasks
Always set up the daily status digest (section 15). Offer at most two more, and only if they're useful:
- A weekly platform or dependency watch: what changed upstream that affects the project. Use Sonnet.
- A weekly progress digest covering what changed, what is blocked, and which decisions are open. Use Haiku.