---
name: app-as-cli
description: "Make every app action a named command through one kernel, with GUI, agent, shell and MCP as thin clients: design, retrofit or audit. Use for \"make this app scriptable\", \"add an agent, CLI or MCP door\", \"audit for a command kernel\". NOT for generation pipelines (context:generative-systems), cross-harness plugins (dev-tools:author-cross-harness-plugins) or one-off scripts."
---

# App as a CLI

Design the command language first and make every interface a client of it. A GUI turns gestures into commands, a chat turns sentences into commands through a model, a script is commands in a file, and a protocol adapter (MCP, WebMCP, HTTP) turns a wire format into commands. All of them end in the same `{ op, args }` values on one registry, so a new interface is a small adapter, not a second app.

The approach rests on two rules. Everything else in this skill follows from them.

1. **Every change is a value, not a call.** An edit is plain data applied through one registry.
2. **Every action has a text spelling.** A typed line and an agent's tool call are the same thing, parsed by the same declaration.

Read "document" and "record" for whatever the app holds: a glyph and a node, a sheet and a cell, a part and a face, an account and a field.

## When to use it

- **Design:** a new app that people and agents will share.
- **Retrofit:** an existing click-first app that needs an agent, a CLI, an MCP server or scripting.
- **Audit:** scoring an app (or a plan for one) against the parts below.
- **Extend:** adding a new door (a CLI binary, an MCP server, CI) to an app that already has a kernel.

Not for a one-off script, or an API that has no interactive surface to stay in step with.

## The parts

Seventeen parts in five groups. Each part has an **intent** (why it exists), **steps** (how to build it), a **check** (what proves it holds, with a negative control that must fail), and **where it bends** (the trade-off to decide early). Build in group order; within a group, the order is the order of dependence.

### A. The language

**A1. Action as data**
- *Intent:* make every change serialisable, loggable, diffable and safe to accept from a model, because a value can be inspected before it runs and a call cannot.
- *Steps:* Define one shape, `{ op, args }`. Write one function, `apply(state, step) → { state, inverse, warnings }`, that never mutates its input. Route every write through it: buttons, drags, typed lines, agent calls, background workers.
- *Check:* a lint or grep finds no write to the model outside the registry. Applying the inverse returns a state whose digest equals the start. Negative control: a deliberate direct mutation in a fixture is flagged.
- *Where it bends:* the Command pattern as objects with `execute()` is not enough. Inert data that a registry interprets is what makes commands loggable and safe to take from a model.

**A2. One declaration per action**
- *Intent:* the tool list, the CLI parser and the help text can't drift apart if they are generated from one source.
- *Steps:* Declare each op once: the pure function, a JSON Schema for its arguments, effect hints (read-only, destructive, idempotent), its inverse op for anything that adds, the capabilities it needs (see D1), aliases, a recording policy per field (C1), and a version (a hash of its schema and aliases). Generate the model's tool list, the CLI parser, completion and `describe` from it.
- *Check:* a test fails when an op lacks a schema, an effect hint, or (for an add) an inverse. The generated tool list and the CLI command list name the same ops.
- *Where it bends:* effect hints from your own code can be trusted; hints from third-party tools get pessimistic defaults.

**A3. A text spelling for every action**
- *Intent:* people and models write the same line, so a transcript is readable and a chat run is a script.
- *Steps:* Give each command a one-line form (`verb target key=value --flag -- why`). Keep a command table that declares, per command: its effect class (read, view, edit, file, external), its flags, whether it takes or returns a set, whether it takes free text, and whether it replays. Parse every line from that table. Refuse an undeclared flag, filter or value with a teaching error that shows a corrected example, before anything runs.
- *Check:* round trip: `parse(print(step))` equals `step` for every op's example. Negative control: a misspelt flag is refused, not read as a positional argument.
- *Where it bends:* a lenient parser feels friendly and hides mistakes. A filter that silently matches nothing is the worst bug in this part; make it an error.

**A4. Stable addressing**
- *Intent:* a proposal stays valid while the person keeps working, and a script written yesterday applies today.
- *Steps:* Give every addressable thing a stable id, and print paths from them (`doc/view/part/item`). Never address by index, screen position or display name; names print, ids hold. Add a selector language for sets (`scope >> element[predicate]`) and named result handles (`--as $name`) that hold ids, so large sets never pass through a model's context. Refuse a step that names an id the state lacks, whole: a call mixing known and unknown ids changes nothing. A target the app doesn't own (an embedded page, a tab, a node found by selector) gets a session handle bound to its document, identity and revision, checked before a side effect and before a late reply is kept.
- *Check:* rename a thing, and a saved selection prints the new name. A stale-id test: an op on a deleted id fails with the id named and leaves no undo step. Negative control: a host that rebinds a stale handle to a new node under the same selector fails.
- *Where it bends:* ids minted at random break replay. Mint them outside the op (keeping ops pure) and record them (C2).

**A5. Vocabulary as data**
- *Intent:* the words people use map to ops through data that can grow, not through code or a model's guess.
- *Steps:* Keep op and concept names in a runtime vocabulary (SKOS-style: preferred label, alternative labels, definition). Follow one naming pattern (`verbNoun` from one verb list). Rename through a deprecation window: the old name works for one release and the result carries a `renamed` warning. Queue a word the vocabulary doesn't know for a person; never guess.
- *Check:* every op name matches the pattern. An old name still runs and warns. An unknown word lands in the queue, not in an op.
- *Where it bends:* once a model and saved scripts depend on a name, renaming it is a breaking API change. Treat the verb list as public.

Naming choices, host actions (`unavailable`), input spellings, id lookups, control addresses and readouts, and acts kept out (real-time streams): [language details](references/language.md). Tool names, the contract lock and its CI check, the registry file and the typed API: [registry](references/registry.md). Handles on outside targets: [targets outside the model](references/language.md#targets-outside-the-model-a4).

### B. The kernel

**B1. Layers that compile to primitives**
- *Intent:* the model and the person can work at any level of abstraction, and whatever they ask for arrives as primitive steps a person or a test can read.
- *Steps:* Make a small set of primitive ops (L0) the only code that changes state. Stack the rest above it: reads and measures (L1, computed, never stored), parametric treatments (L2), batch jobs over many documents (L3), intent from a model (L4). Each higher layer emits L0 steps. Expose a few dozen tools to the model, with primitive op names as arguments to one `edit` tool rather than tools of their own.
- *Check:* an import or path rule fails when anything above L0 writes state. Read tools are marked read-only and a test confirms they leave the state digest unchanged.
- *Where it bends:* commands that are too fine flood the history and the model's context; commands that are too coarse hide what changed and can't be checked. The layers answer both.

**B2. Transactions with a reason**
- *Intent:* history reads as a log of decisions, and one act (even across hundreds of documents) is one undo.
- *Steps:* Every act is one undo step labelled with its why, in the requester's words. A batch is one step. A multi-stage line (`find … | apply … | check`) is one transaction: check every stage before any runs, and if a stage fails after a write, take the write back so the failed line changes nothing and is recorded as failed. Before keeping a transaction, run the [domain gate](references/hardening.md#the-domain-gate-on-the-rendered-result-b2) on its rendered result.
- *Check:* a 200-target batch leaves one undo entry with its label. A pipeline whose last stage fails leaves the digest unchanged.
- *Where it bends:* a reason is cheap to require and expensive to add later; put it in the step shape now.

**B3. The policy gate**
- *Intent:* who may do what is decided in one place, so no door reimplements the rules and no door can skip them.
- *Steps:* Every call carries a caller kind (person, agent, ci, …) set by the surface, never by the caller. One function, `decide(caller, act, settings) → direct | propose | refuse`, with the reason, reads a table keyed by caller and by what the act does (read, small edit, large edit, ops on an always-propose list, export, delete). A proposal is a previewable diff the person accepts whole or in part. A few acts belong to the person alone (delete, free storage, discard unsaved work, accept an export); the agent is refused with a teaching error that names the command for the person to run.
- *Check:* one test per table cell. Negative controls: an agent call claiming to be the person is still the agent; a proposal-only act through `commit` is refused.
- *Where it bends:* a proposal changes the result's type (applied vs proposed), so every caller must understand both. Decide the thresholds (how many targets before propose) as settings, not code.

Side doors, caller versus surface, replay marks, the actor on every step, concurrent edits and gesture-gated acts (`needs_person`): read [the policy gate](references/policy-gate.md) before writing the caller table.

**B4. Dry runs and one diff format**
- *Intent:* any caller can see what a line would do, and throw it away.
- *Steps:* Define one diff format (per document: items moved by id, added, removed, retyped; fields before and after; warnings and skipped targets). Add `--plan` to every write: run the line, print the diff (text, or data with `--json`), keep nothing (no undo step, no handle numbers, no history). Say whether the real run would apply or propose, and why. Add `explain <op> --on <doc>` that runs on a scratch copy and shows before and after.
- *Check:* `--plan` leaves the digest and every counter unchanged. The plan's diff equals the diff of the real run.
- *Where it bends:* a proposal is state that stays open; a plan is not. Keep both, for different callers.

### C. Record and replay

**C1. The session script**
- *Intent:* a transcript is a script: bug reports reproduce, chat runs become regression tests, and history explains itself.
- *Steps:* Record every act from every caller as its command line, in one script. Before each act, write the view lines it reads (which document, which view) when they changed, so a pasted script replays on a fresh session. Record failed acts as comments, acts that leave the app (open a file, send an export) as `# … (not replayed)`, and a chat turn between `# request:` and `# end of request`. Save the script with the document, under a header naming the format version and the op set's version.
- *Check:* replay a script mixed from every caller on a fresh session and compare state digests. Negative control: edit one line and the digests differ.
- *Where it bends:* this is not event sourcing. The script logs commands, which re-run logic, so a changed op can replay differently. That is a feature (C3) as long as the header version catches it.

**C2. Deterministic replay**
- *Intent:* a replay reproduces exactly what the live run made, including the ids it minted.
- *Steps:* Mint ids in the session, not in ops, through a mint function the script can feed. After an act that minted ids, write `# ids name=id, …` ahead of its line; on replay, reuse them unless the state already holds one. Hash the registry (each op's name, schema and aliases) into the script header; a replay under a different hash warns and names the ops that changed.
- *Check:* record a create, replay, compare ids and digest. Negative control: drop the `# ids` line and the digest differs.
- *Where it bends:* seeding ids from a counter makes them guessable and clash across branches. Record them instead.

**C3. Outcome evals**
- *Intent:* an agent is graded on what it produced, not on how it phrased its calls.
- *Steps:* Write eval cases that assert on the state afterwards (a count, a measure, a width, a field). Give each a negative control: a wrong call sequence must fail it. Store recorded agent runs with the model and effort used. In CI, replay every run the change adds or alters against the base branch's cases and fail a recorded pass the replay can't reproduce. Require a fresh recorded run when anything the model sees changes (prompt, tool list, descriptions).
- *Check:* every write op is run by at least one passing case. The negative controls fail.
- *Where it bends:* there are many right ways to do most edits. Comparing calls to a golden transcript fails good runs and passes lucky ones.

Plans, script formats, the recording policy (a seeded sentinel found in any saved byte fails), replay drift, one digest per runtime, pipes and stub tools: [replay](references/replay.md).

### D. The doors

Surface manifest (D1), thin adapters (D2) with a shared case file, stateless doors and doors as functions, self-description (D3) with its domain catalog, and the interactive budget (D4): read [the doors](references/the-doors.md), and for MCP, WebMCP or chat [the protocol notes](references/protocols.md), before building or auditing a door. Gesture-gated acts: [the policy gate](references/policy-gate.md).

### E. Growth

**E1. Composition**
- *Intent:* small named verbs compose into jobs without new code.
- *Steps:* Add sequences (`a ; b`), pipes (`a | b`, passing a handle of ids as `$_`, never text) and set algebra on handles (`&`, `+`, `-`). Split only outside quotes, brackets and the `--` why, and never split a command that takes free text. Allow at most one write stage per pipeline, and make it one transaction (B2).
- *Check:* a why containing `|` stays whole. A pipeline with two write stages is refused before anything runs.
- *Where it bends:* Unix pipes stream text; here handles stream ids, so hundreds of targets never cross a model's context.

## How to run it

### Design (greenfield)

1. Name the document, its addressable things and their ids (A4) before any screen.
2. Write the first ten ops as declarations (A1, A2) with their one-line spellings (A3) and an example each.
3. Decide the layers (B1) and which ops are L0.
4. Write the caller table (B3) and the capability list (D1) as data, with defaults.
5. Build the kernel and the session script (C1, C2) with a replay test, then the first door. Make the GUI a door, not the owner of the logic.
6. Add outcome evals (C3) with the first agent-facing tool.

### Retrofit (click-first app)

Work in this order; each step is its own change, because steps 1 to 3 touch shared contracts.

1. Route every write through one `apply` (A1). Inventory the handlers that mutate state directly; each one becomes an op.
2. Replace index and position addressing with ids (A4), and record minted ids (C2).
3. Add the declaration table and generate the tool list and parser from it (A2, A3).
4. Record and save the session script; add the replay test (C1).
5. Move permission rules into one caller table (B3).
6. Add the surface manifest (D1), then new doors (D2).
7. Add plans, describe, composition and evals as the doors need them (B4, D3, E1, C3).

### Audit

Run [the checker](references/checker.md) on the app first. Score each part with evidence (a file and line, a test name, or a command and its output), never from the README alone:

| Part | Status | Evidence | Next step |
|---|---|---|---|
| A1 Action as data | holds / partial / missing | `path:line`, test name | one sentence |

Run the [hardening checklist](references/hardening.md), one test per item. Then answer the ten questions. Each "no" marks a place where one interface knows something the others don't.

1. Can every action a user takes in the GUI be written as one line of text?
2. Is every change a plain data value, applied through one registry, whichever interface sent it?
3. Does one declaration per action generate the tool list, the CLI parser and the help?
4. Does the log of a session replay to the same state on a fresh one?
5. Does each undo step say why, in the user's words?
6. Are things addressed by stable id, never by index, position or display name?
7. Are reads and writes separate tools, with reads marked safe?
8. Do approval rules live in the kernel rather than in each interface?
9. Do higher-level actions compile down to a small set of primitives that alone change state?
10. Do agent evals check the state afterwards, not the calls made?

## Rules of thumb

- When a door needs a special case, move the rule into the kernel or the policy table.
- When a model needs a new tool, first ask whether it is an op argument to an existing tool.
- When something fails silently, make it a teaching error naming what is valid.
- When a check can't fail, it proves nothing: every check ships a negative control.
- Cite a source with the date checked for any claim about a protocol or platform API (MCP, WebMCP, a browser API); drafts change.

## Lineage

The classic patterns behind the parts, and where each analogy breaks: [lineage](references/lineage.md).
