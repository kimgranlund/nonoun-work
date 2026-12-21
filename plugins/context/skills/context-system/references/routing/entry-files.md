# Entry files

Load when writing, restructuring or reviewing a file an agent or person opens first: a repository's `AGENTS.md`, `CLAUDE.md` or `README.md`, a package's local entry, an `AUTHORING.md`, or a skill's `SKILL.md`. The principles behind it are in [the tier model](tier-model.md#entry-intent-and-ownership); the fill-in skeleton is [the local entry template](../../templates/local-entry.md). A published repository's README, `llms.txt` and repo page: [public front door](public-front-door.md).

Contents: [Shape](#shape) · [Route table](#route-table) · [Contents line](#contents-line) · [Budgets](#budgets) · [Host and skill entries](#host-and-skill-entries) · [Folder contracts](#folder-contracts) · [Placement](#placement) · [Anti-patterns](#anti-patterns) · [Enforcement ladder](#enforcement-ladder) · [Checks](#checks)

## Shape

An entry routes; it does not teach. In this order:

1. **Purpose** (one or two sentences): what this scope is, who it is for, what it is not for.
2. **Mode split**, when authors and consumers both arrive here: one line each, "Using … → …; changing … → …" ([authoring and consuming](../manifests.md#authoring-and-consuming)).
3. **Contents**, when the file has four or more sections or runs past one screen: one line of anchor links.
4. **Route table:** task or question → file to read → when to load it (or when to stop).
5. **Invariants:** only the rules that hold across every route, each short and each naming its check.
6. **Commands:** how to verify ("done means green") and the one or two commands every task runs.
7. **Map and index:** where things live, linking a generated inventory rather than listing items by hand.

Everything else (procedures, rationale, history, examples) lives in the files the routes point at.

## Route table

| Column | Rule |
|---|---|
| Task / question | Phrased as the reader's need ("Add a component", "Why is X shaped like this?"), not as a file name |
| Read next | One authoritative file or section per row; link the section anchor when the file is long |
| Load when / stop when | The condition that makes the file necessary, so a reader can skip it otherwise |

Each row ends at an authoritative source within a bounded number of reads; a route that passes through summaries must still deliver the governing content ([traversal](traversal.md)). No row restates a rule that its target owns. Order rows by frequency of use, and keep author rows and consumer rows apart.

## Contents line

A contents line lists the file's own sections as anchor links on one line (`Contents: [Shape](#shape) · …`), directly under the purpose. It is not a second route table: it orients a reader inside one file. Generate it, or check it, when the file changes often; a stale anchor is a broken route.

## Budgets

- The root entry fits in about one screen; detail moves into linked files with a load condition.
- An always-loaded set (host instructions, the root entry) stays minimal: everything in it costs every task.
- A skill's `SKILL.md` stays under the host's re-injection limit and routes to references; each reference link says when to load it.
- Inventories (components, skills, endpoints) are generated into an index file and linked, never copied into the entry; copied counts go stale.

## Host and skill entries

- One canonical, tool-neutral entry (`AGENTS.md`); host files (`CLAUDE.md`, Codex instructions) import or point to it and add only host-specific facts.
- Only the root carries an entry file (plugin roots excepted); every other folder routes through its `CONTEXT.md` ([folder contracts](#folder-contracts)), or, under the [lean repository profile](#lean-repository-profile), through a route to its source or local files.
- A skill's frontmatter `description` is its routing surface: what it does, when to use it, and the nearest cases it does not cover. Its body opens with purpose, contents and a route table, like any entry; trigger cases live in its eval suite.

## Folder contracts

This section is the one authority for where a folder's routing and rules live: the Full ICM rule below, and the opt-in
[lean repository profile](#lean-repository-profile). Other skills and templates link here instead of restating it.

- **One root entry.** The repository or workspace root holds the canonical `AGENTS.md`; `CLAUDE.md` beside it imports
  or points to it. No other folder has an entry file.
- **A `CONTEXT.md` per working and hub folder.** It is that folder's contract: purpose, a route table, inputs, outputs
  and the human check. A working folder holds two or more documents, directly or through subfolders it does not hand
  to a child contract; a hub folder links the contracts of its child folders. A folder with one document gets no
  contract: its parent links the document.
- **No nested entry files, except plugin roots.** No nested `AGENTS.md` or `CLAUDE.md` below the root. A plugin root is
  a package boundary that ships on its own, so it keeps its `AGENTS.md` (and a `CLAUDE.md` stub importing it).
- **Every `CONTEXT.md` is reached by a route row**, in the root entry or in the parent folder's `CONTEXT.md`, with a
  load condition. A contract no route names is never read.

Typed folder files: a folder's contract may be split into up to four files, each written only when the folder needs
it: `CONTEXT.md` (purpose and routes, read first), `INDEX.md` (a contents list, generated unless it declares itself
authored: [index roles](#index-roles)), `INSTRUCTIONS.md` (rules for
an agent working in the folder) and `CONTRIBUTING.md` (how to add or change a file there). Host entry files
(`AGENTS.md`, `CLAUDE.md`) stay at the root, where the hosts load them; the root entry declares each folder's typed
files, and an agent reaches them only through that declaration.

Why route rows and not host loading: Claude Code never loads a nested `CONTEXT.md` on its own, and it delivers a
subdirectory `CLAUDE.md` only after a file there is read or written ([host adapter](hosts/claude-code.md)). Codex loads
only the `AGENTS.md` chain from the root to the working directory and never reads `CLAUDE.md` or `CONTEXT.md` (observed
live, 2026-12-02). A route row is the one path both hosts follow, before the first edit in the folder.

### Lean repository profile

An opt-in alternative to the rules above for an existing software repository (apps, packages, a demo, test fixtures),
where a contract per working folder would mostly restate the code. Full ICM stays the default for a workspace that
chose it; nothing here changes its rules or checks.

- **Choose it** when most folders are source code whose layout already tells a reader where to go, and only a few
  places carry a decision or constraint that changes the work. Choose Full ICM when folders are pipeline stages with
  inputs, outputs and a human check.
- **Keep the repository's convention.** Adopting the profile moves, renames or creates no file on its own. An existing
  `README.md` per package, a generated `INDEX.md` or a docs folder stays where it is; the root entry routes to it. Each
  move is its own proposed change.
- **Entry:** the canonical `AGENTS.md` at the root, with an optional host pointer (`CLAUDE.md` importing it). No root
  `INDEX.md` or `CONTEXT.md` is required, and source, test and fixture folders need no document of their own.
- **Navigation where a reader must choose a destination:** an authored `INDEX.md` ([index roles](#index-roles)), or a
  row in the parent's file. **Context where a decision or constraint changes the work:** a `CONTEXT.md` holding the
  rule. A folder that needs both has both; a folder that needs neither is linked straight to its source.
- **Every contract is still reached by a route**, and a shared contract names the contracts of its consumers, so a
  change to it reaches both sides. `scripts/check_links.py --routes` checks that every declared contract is reachable
  from the entry and that no route points at a missing path.

The skill's lean repository fixture (`lean-repo`, in the source tree's fixtures; not shipped) shows the four shapes:

```text
AGENTS.md                    routes; CLAUDE.md imports it
apps/INDEX.md                routing-only hub (authored): editor source, reader contract
apps/reader/CONTEXT.md       consumer rule: accept the current and previous frame schema
packages/engine/CONTEXT.md   runtime contract: producer rule, names the reader contract
design/INDEX.md, CONTEXT.md  both: where to change an icon, and the rule that masters are the source
demo/main.py                 linked straight from the root; no document in the folder
```

- **Single-surface edit** (fix the demo): the root row leads to `demo/main.py` in one read; no contract applies.
- **Shared contract change** (a frame schema field): the root row leads to the engine contract (producer rule), which
  links the reader contract (consumer rule); both are read before the edit.
- **Validation:** with the root row to the engine contract removed, `--routes` reports it `unreachable`; with the
  contract moved to another folder, it reports the root's route as `broken-route`, although other `CONTEXT.md` files
  exist (the lean profile test in the source tree).

### Index roles

An `INDEX.md` serves one of two roles, declared on its first line. One file has one owner: a person or a generator,
never both. An area that needs both roles keeps two files.

| Role | First line | Owner | Holds | Checked by |
|---|---|---|---|---|
| Authored task index | `<!-- index: authored -->` | A maintainer | Route rows: task, destination, condition | `check_links.py --routes`: destinations resolve and are reachable |
| Generated inventory | `<!-- index: generated; source: GLOB; ... -->` | Its generator | One line per file in the source set | The generator's own drift check against the source set, or `refresh_inventory.py --check` |

- **Undeclared:** an `INDEX.md` with no declaration is a generated contents list, as before. A repository that already
  generates `INDEX.md` keeps working unchanged.
- **An authored route** is a row of task (the reader's need), destination (one file or section) and condition for
  following it. The governing rule stays in the local `CONTEXT.md`; the row links it. Usage and maintenance procedures
  stay in the documents that own them, and the index links those too.
- **A generated inventory** is never edited by hand; an authored index links it rather than copying its list. The
  fixture's `apps/INDEX.md` is authored, `regression/INDEX.md` is generated, and `design/` holds both: an authored
  `INDEX.md` beside a generated `INVENTORY.md`.
- **Refresh:** a generated index opts in to the skill's `scripts/refresh_inventory.py` with its declaration and one
  block between `<!-- generated:begin -->` and `<!-- generated:end -->` lines. The script lists the files the source
  glob matches (relative to the index folder, sorted, one Markdown link line per file, its label escaped and its path
  percent-encoded) and rewrites only that block; text outside it is authored and keeps every byte.
  `refresh_inventory.py INDEX` refreshes a stale block, and `--check` writes nothing and exits 1 with the repair command. An authored, undeclared or malformed index is refused
  unchanged; a repository with its own generator keeps that workflow.

## Placement

Where a rule or fact lives is decided by who must receive it, when, and whether it must hold whatever the reader
decides. Take the first row that fits. The home is one place; every other surface routes to it.

| The rule or fact | Lives in | Because |
|---|---|---|
| Must hold whatever the agent decides | A check that blocks or reports ([enforcement ladder](#enforcement-ladder)), with the rule stated once in its contract | Text is advisory on every host |
| Applies to every task and every agent, delegated ones included | The root entry, or a file the host loads with it | Only the always-loaded set reaches every start |
| Governs one scope or one kind of task | A contract in the corpus (a folder's `CONTEXT.md`, [folder contracts](#folder-contracts)), reached by a route row with a load condition | No host loads a `CONTEXT.md` on its own, and a host delivers a scoped rule only after the first read or write in the scope |
| Is a procedure used on some tasks, in more than one corpus | A skill; its description is its route | The body loads only on use |
| Is about one person or one machine | The host's personal memory, or a local uncommitted file | It reaches no other person, machine or delegated agent |

Memory, a local file or a skill is never the only home of a rule the corpus's other readers need. What each surface
delivers, and when, is host behaviour: read it from the [host adapter](hosts/claude-code.md), do not assume it.

## Anti-patterns

- A wall of rules before any route; rules with no named check.
- "Read everything first" or a mandatory read list for every task.
- Tables copied from their owning file, inventories and counts typed by hand.
- Links with no load condition, so every link looks required.
- Authors and consumers mixed in one sequence of steps.
- History, changelogs and dated evidence in the entry instead of linked records.

## Enforcement ladder

A rule in an entry or a contract is advisory. An agent acts against it when the conversation says to, when the rule
was never delivered, or when it was summarized away. The check a rule names sits on one of three rungs:

| Rung | The check | What happens to a breach |
|---|---|---|
| Stated | None: the sentence alone, marked as judgement | Nothing; it relies on the reader |
| Detected | A lint, validator or test, run by hand or as a CI gate | Reported after the act; a gate keeps it from merging |
| Blocked | A host hook or permission rule that refuses the action | Prevented, whatever the agent was told |

Put a rule on the lowest rung whose failure the corpus can afford, and name that rung's check beside the rule. A
blocked rule is still stated once in its contract, and the block's message says what to do instead. A block covers
only the actions it matches (a hook on file edits does not see a shell command). Its negative control is the same
request with the block removed: the breach must happen without it and must not happen with it.

## Checks

- Every link resolves, including anchors (a link checker or the repository's packaging check).
- Every route row names a representative task; test a sample statically or with a fresh agent ([routing review](../review/briefs-and-acceptance.md)).
- Every invariant names the check that enforces it and its rung ([enforcement ladder](#enforcement-ladder)), or is marked as judgement.
- Generated inventories pass their drift check; for registries, run `scripts/check_registry.py` ([manifests](../manifests.md#registries)).
