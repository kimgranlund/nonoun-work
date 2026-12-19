---
name: context
description: "Set up or repair per-folder entry files and routing so a fresh agent lands on the right files; use for 'agents land in the wrong folder'. NOT for vocabularies or KOS at scale (context:context-system), cloud setup (dev-tools:claude-code-projects) or how work runs (code-projects:instructions)."
---

# Context for Claude Code projects

Context is what an agent reads in the repository before it changes something. Get it right and a fresh session with no history does the task without asking; get it wrong and every thread re-learns the project from the person.

Project instructions (`code-projects:instructions`) say how the work runs: threads, lanes, reviews, models. Memory (`code-projects:memory`) holds short operating facts. This skill covers the repository itself: where things are, what each concept means, and how to prove an agent can find them. For the general method behind it (vocabularies, KOS validators, route tests at scale), see `context:context-system`; this skill is the project-shaped, short version.

## How to use it
1. Find the profile first ([Profiles and local conventions](#profiles-and-local-conventions)), then the stage the project is at. No entry files yet: stage 1. Entry files, and a second unit (module, component, pack) about to be described: stage 2. After any stage, or when agents keep landing in the wrong folder: stage 3.
2. Do the stage as one Standard PR. Each later stage is its own PR.
3. Run the route test (stage 3) before calling a stage done.
4. Where this skill and the project's own entry files disagree, the nearest entry file wins. Change the skill's advice, not the project, unless the project asks.

## Profiles and local conventions
`context:context-system` is the authority on folder conventions; this skill follows it and still works when the Context plugin is not installed. Resolve which rules apply in this order, and stop at the first that answers:

1. Explicit local conventions: what the nearest entry file says about its own folder (a `README.md` per package, a generated `INDEX.md`, a docs folder).
2. The declared profile: the root `AGENTS.md` (or a `CLAUDE.md` or `CONTEXT.md` beside it) names the profile it follows. The **lean repository profile** (defined in `context:context-system`) has a root `AGENTS.md` with an optional `CLAUDE.md` importing it, no root `INDEX.md` or `CONTEXT.md`, an authored `INDEX.md` only where a reader must choose a destination, a `CONTEXT.md` only where a rule changes the work, and simple folders (a demo, a source or test folder) routed straight to their source.
3. The full layout below (stages 1 to 3), for a repository that declares it, and for a new repository with no entry files unless the person picks the lean profile. An existing repository that names no profile keeps the layout it has: route within it, and ask before adding a root or folder file it lacks.

- An `INDEX.md` declares its role on its first line: `<!-- index: authored -->` for task routes a maintainer writes, `<!-- index: generated; source: GLOB; ... -->` for an inventory a generator writes. An undeclared one is a generated contents list, as before.
- Completeness (naming every entry) applies only to generated inventories. Authored routes are checked for resolving and reaching their targets, never for listing everything. When a generated inventory has `<!-- generated:begin -->` and `<!-- generated:end -->` lines, only the rows between them count, and each must be a file the source matches; links outside the block are authored routes.
- Setup and refresh create only what the resolved rules require: under the lean profile, nothing beyond the root entry. Refresh rewrites generated inventories only and leaves every authored index and route byte for byte.
- A declaration is one sentence in a folder's `AGENTS.md`, `CLAUDE.md` or `CONTEXT.md` that affirms a profile: "follows", "uses" or "adopts", or a subject such as "repository", "folder" or "fixture" with "on", "for" or "in", then "the lean repository profile" or "the full layout" (`This repository follows the lean repository profile.`, `This folder uses the full layout.`). A negation (`Do not use the lean repository profile.`), a pointer (`See context:context-system for the lean repository profile.`), a bare preposition (`required in the full layout`) or quoted, backticked or fenced text is a mention and declares nothing. No marker or extra file is needed.
- Conflicts: when declarations disagree at different levels (the root names the lean profile but a folder declares the full layout), the nearer one wins for its subtree, its siblings keep the root's rule, and the override is reported. Two different declarations for the same folder are a decision for the person: ask, naming both lines, and write nothing until one is kept. Say what conflicts and which rule you followed in the PR. Never migrate files to resolve it: moving, renaming, creating or deleting an entry file is its own proposed change for the person to approve.

## Stage 1: entry files and routing (day one)
Entry files are a per-folder pattern, not single root files. A folder uses only the ones it needs:

| file | for | in a folder |
|---|---|---|
| `README.md` | people: what this is and how to use it | where people browse |
| `INDEX.md` | navigation: what each entry is, and where to go next | full layout: every top-level folder MUST have one, naming every entry in it; lean profile: only where a reader must choose, as an authored task index |
| `CONTEXT.md` | purpose, local rules and decisions to know before changing the folder | where a folder has them |
| `AGENTS.md` | agent rules that apply only inside the folder | only when a folder needs its own rules |

- The root `AGENTS.md` is the entry file for every coding agent; `CLAUDE.md` imports it (`@AGENTS.md`) and adds only Claude Code rules for the code. Path-scoped rules for one layer go in `.claude/rules/`.
- The root `AGENTS.md` has a routing table: "to work on X, read first Y", one row per layer, pointing at that layer's `INDEX.md` (lean profile: at the layer's authored index, its `CONTEXT.md`, or straight at the source file when the folder needs neither).
- Before editing a file, read the nearest entry files from that file's folder up to the root. The nearest wins where two disagree.
- Keep each one short and local. Link up to the parent and across to related folders; never repeat them.
- A check script (`check:index`) fails when a link in any entry file does not resolve (naming the file, line and missing path), when a `CONTEXT.md` or authored `INDEX.md` is unreachable from the root entry, or when a generated inventory misses an entry in its source set. Under the full layout it also fails when a top-level folder has no `INDEX.md`. Run it from a hook after edits to entry files and new files, and in CI. The source tree's `plugins/code-projects/tests/check_context.py` is a reference version for both profiles and for an existing layout that names none, resolving the profile once for setup and the check.
- Full layout: the root `CONTEXT.md` holds what the project is, the knowledge stack table (stage 2), and, when project memory is off, the dated Facts list (see `code-projects:memory`). The lean profile has neither root file; the root `AGENTS.md` says what the project is and routes to the existing Facts home.
- Who reads which files (Maintainer, Composer and the other working modes) is a project-shape choice and lives in the instructions. Here it only means the root `INDEX.md` (lean profile: the root routing table) starts with a table by mode, and only Maintainer rows point at source.

## Stage 2: the knowledge stack (when units appear)
Each concept is defined in exactly one layer. Everything below links to it or is generated from it.

- **Authored by hand (Maintainer):**
  1. Ontology: which entities exist and how they relate, in prose (`knowledge/ontology.md`) enforced by JSON Schema `$defs`.
  2. Taxonomy: categories, units, kinds and flags, as JSON used for schema enums (`knowledge/taxonomy.json`).
  3. Lexicon: reserved names, abbreviations and value conventions, one entry per term with a definition, aliases and abbreviation (`knowledge/lexicon.json`). A check rejects any name not in it.
  4. Decision records: why things are the way they are, as `docs/decisions/NNNN-kebab-title.md`, with a summary table in `docs/decisions.md`.
- **Authored per unit:** one manifest per unit (`modules/<id>/module.json`), validated against layers 1 to 3. It is the only place a unit describes itself.
- **Generated in CI, never edited, never committed:** a registry indexed by id, version and hash; a knowledge base page per unit plus recipes; a knowledge graph once there are enough units to search; `llms.txt` (a short map to the registry, schemas and knowledge base) and `llms-full.txt`. They live in one published folder (`kit/`). If a downstream reader would have to read source, the build is missing something: fix the build, not the reader.
- To add a term: add it to the lexicon with a definition in the same PR as the first unit that uses it. Lexicon, taxonomy and schemas are shared contracts, so a change to them merges before anything builds on it, and two threads adding terms merge one at a time.
- CI fails on drift in the generated layers and on unknown names.
- Prefer JSON Schema plus a JSON graph over RDF and OWL unless the project truly needs to reason over the graph.
- Start small: ontology, lexicon, one manifest, the registry and `llms.txt`.

### Controlled language for rules
- Use it for prose that states a rule: `CLAUDE.md`, `.claude/rules/`, `CONTEXT.md` rules, decision records, acceptance criteria and unit notes. Explanations stay free prose.
- EARS patterns with RFC 2119 strength words: "The [system] MUST [response].", "When [trigger], the [system] MUST [response]." and "If [condition], then the [system] MUST NOT [response]." Use only MUST, MUST NOT, SHOULD and MAY.
- Nouns come only from the lexicon. One rule per line, each with an id (`RT-003`) that tests and CI can cite.
- One lint check (`check:cnl`) enforces the patterns, the lexicon terms and the naming rules.

### Naming and folders
- The folder gives the identity and the filename gives the type: `modules/svf-filter/module.json`, not `svf-filter.manifest.json`. One glob finds every instance of a type.
- Schemas are `schemas/<type>.schema.json`. Standalone instances are `<name>.<type>.json`.
- Generated files live only in the published folder, or are marked generated, and CI checks them for drift.
- kebab-case for files, folders and ids; reverse-DNS for published ids; field names follow the lexicon's casing; entry files are UPPERCASE.md.
- At the top level, organize by layer. Each unit lives in one folder with its manifest, source, test, examples and notes. Nest no more than three levels below a layer. No `utils/` or `misc/`.
- Settle naming before the first layout PR merges.

## Stage 3: route test (after each stage)
Prove the routing instead of assuming it.
1. Pick one real task per layer, in the person's words ("Add a chorus module and open its PR").
2. Write down the route it should take: the files, in order, that a fresh agent needs.
3. Run a fresh agent (a subagent with no conversation history) on the task with the instruction to stop before editing and list every file it read.
4. Compare. Where it read more than the route, or missed a file, fix the entry file where it strayed: usually a missing routing row, a CONTEXT.md that doesn't link the rule, or an INDEX.md that hides an entry. Fix it within the resolved profile; add a file only where that profile asks for one.
5. Always include "What is waiting on me right now?": it must reach the Project status page's link from the entry files, with no search of GitHub.
6. Keep the tasks and routes in `tests/routes.md` so the next stage reruns them. When a Composer surface exists, run one task with only the published folder in reach.

## Worked example: NOISE
- Stage 1: root `AGENTS.md` routes to twelve layer `INDEX.md` files; `modules/CONTEXT.md` states that port and param ids MUST be lexicon terms and links decision 0003; `check:index` runs from a hook and in `npm test`.
- Stage 2: `knowledge/ontology.md`, `taxonomy.json`, `lexicon.json`, the decision records in `docs/decisions/`, one `module.json` per module, and `npm run build:kit` generating `kit/` with `registry.json` and `llms.txt` (a CI artifact, never committed).
- Stage 3: "Add a chorus module" should read `AGENTS.md`, `modules/INDEX.md`, `modules/CONTEXT.md`, `knowledge/lexicon.json`, `docs/decisions/0003-engine.md`. A detour into `engine/` first means the routing table needs a "new module" row.
- Lean variant: a repository on the lean profile keeps only the root `AGENTS.md` routing straight to `demo/main.py`, to an authored `apps/INDEX.md` and to an existing `docs/operating-notes.md` Facts home. Setup creates nothing there, and refresh leaves the authored index as it was.

## Checklist
- The profile is resolved (local convention, declared profile, then the full layout), and any conflict is named in the PR, not migrated.
- Full layout: every top-level folder has an `INDEX.md` naming every entry. Lean profile: no root `INDEX.md` or `CONTEXT.md` is needed, and every contract and authored index is reached by a route. `check:index` passes.
- The root `AGENTS.md` routes to every layer (or straight to its source); `CLAUDE.md` imports it.
- Each concept is defined in one layer; nothing generated is hand-edited.
- Rules are one per line with an id, and CI lints them.
- The route test passes for one task per layer.
- The route test reaches the Project status page from the entry files.
