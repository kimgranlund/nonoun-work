---
status: proposed
---
# Context registry design

Part of the [design](design.md).

## The context registry pattern

Added 2026-10-05 at the user's request: any harness or session must be able to adopt the organizing principles from the folders alone. The pattern below is one scheme used identically for `docs/` and `.sdlc/`. It is grounded in cited evidence and its placement effect is **unproven**: the placement proof (T-0248) ran on 2026-10-06 and did not pass for every session type ([record](../../reports/placement-proof-live-run.md)). This design counts the pattern as proven only after a pass, and every claim below carries a label.

### Need, and what grounds it

The context plugin says nothing "requires a registry, a vocabulary file or a benchmark merely for formality" (`plugins/context/skills/context-system/SKILL.md`, line 16). The need here is placement: a session that must put a new document or record somewhere has no stated rule. This repository's `docs/` holds 7 folders and 5 loose files, and the review counted that only 8 of 69 `docs/reports/` names carry a date. That shows the rule is missing, not that a registry fixes it, so the placement proof decides whether the registry stays. The registry is owned by SDLC and not by Progressive Context, which keeps its rule against a prescribed folder tree.

| Claim | Label | Source |
| --- | --- | --- |
| Claude Code loads a nested `CLAUDE.md` when a file in its folder is read, loads a parent folder's `CLAUDE.md`, does not load a nested `AGENTS.md` without a `CLAUDE.md` beside it, and `@AGENTS.md` in a nested `CLAUDE.md` works | observed here | `docs/reports/nested-entry-file-loading.md`, one trial per arm, Claude Code 2.1.284 |
| Codex loads `AGENTS.md` files from the root down to the working directory, not a nested entry when a file there is only read, not a sibling folder's, and not `CLAUDE.md` | observed here | same file, Codex CLI 0.154.0 |
| A fresh Claude Code role and a fresh Codex role, given only a path and no skill, followed the folder's `AGENTS.md` procedures and acted correctly; a wrong injected `AGENTS.md` was followed and the run failed | observed here | `docs/reports/messages-live-run.md` (T-0179), one trial per arm |
| A role on a plan step reads the entry files that govern the files it changes, when the handoff lists them | observed here | `docs/reports/entry-files-live-run.md` (T-0162), one trial per arm |
| A generated managed block keeps user text byte-identical, and a block that differs from its template reads `stale` or `edited` | observed here | `onboard.py check` and `onboard.py selftest` run on 2026-10-05; the record `docs/reports/onboard-live-run.md` shows only that the block reaches the model |
| Before T-0241, the parser in `onboard.py` ignored a `## Kinds` table and a `## Decide` list and returned the same homes and frozen paths (since T-0241 it reads them, and files without them parse as before) | observed here | run on 2026-10-05 with `onboard._parse_layout_text` on a layout holding both sections |
| Authored fields are separate from computed ones, a projection is generated or verified against its source and records its source revision, and shared generation detects defined classes of drift without proving behavior | observed here (as stated design) | `docs/specs/generative-constructs/progressive-context-plugin.md`, "Manifest ownership and projections" |
| Instructions in retrieved documents are data and cannot change harness policy; entry files are harness-loaded context | observed here (as stated design) | `docs/specs/generative-constructs/04-context-and-harness.md`, "Trust and authority" |
| Nested per-folder `AGENTS.md` files read by several coding agents, the nearest one to the edited file taking precedence | established elsewhere (the agents.md convention), not re-verified here, and the Codex row above shows the loading rule differs by host | named only |
| Four documentation kinds: tutorials, how-to guides, reference, explanation | established elsewhere (Diataxis, by Daniele Procida), not re-verified here | named only; mapping below |
| A short numbered record of one decision with status, context, decision and consequences, superseded and not edited | established elsewhere (Michael Nygard's architecture decision records, and the MADR template), not re-verified here | named only |
| The nine homes, the registry columns, the `## Decide` list, the render rule and the drift check | our convention | this design |
| A session given only a path inside a registry folder places a new document in the right home more often than without the registry | unproven (T-0248 ran: pass for `claude -p` and the Codex native subagent, fail for the `solo` agent and Codex `codex exec`; one run per cell) | [T-0248 record](../../reports/placement-proof-live-run.md) |

Two consequences of the observed rows. First, Codex run from the repository root does not load a home's own entry, so the compact registry in the parent entry (`docs/AGENTS.md`, `.sdlc/AGENTS.md`) must be enough to place a document by itself; the home's entry adds detail for sessions that work inside it. Second, a home entry is only auto-loaded on Claude Code when a `CLAUDE.md` imports it, which the existing entry-file rule already requires.

Diataxis mapping, where it fits: `guides/` is how-to, `references/` is reference, `specs/` and `planning/` are explanation, and a tutorial has no home (a repository that needs one puts it under `guides/`). Our `decisions/`, `reports/`, `assets/`, `archive/` and `other/` are records and holding areas that Diataxis does not cover, and `planning/` versus `specs/` (built versus not built) is our split and not a Diataxis one.

### One schema, one layout, one render, one drift check

**Registry row (one schema).** Eleven fields, the same for a docs home and a `.sdlc` record type:

| Field | Meaning |
| --- | --- |
| `id` | the folder (`specs/`) or file (`notes.md`) the row governs |
| `kind` | one of the fixed kinds for docs, or a record kind for `.sdlc` |
| `holds` | what belongs here |
| `not` | what does not, each with the place it goes instead |
| `why` | the principle, one phrase |
| `writer` | who writes it and when |
| `form` | naming and required front matter or file shape |
| `life` | how it ends: promote, supersede to `archive/`, `review-by`, close, expire |
| `entry` | the folder's own `AGENTS.md`, or none |
| `read` | read when |
| `owner` | the command or check that owns it |

Required and optional in the `## Kinds` table of a layout file: the header must name all eleven columns in this order. `id`, `kind`, `holds`, `not`, `why`, `form` and `read` are required in every row. `writer`, `life`, `entry` and `owner` are optional and may be `-` (shown as blank on the card), except that `entry` is required where the home has an entry file and `owner` is required for `other/`. A row for a home missing from `## Homes`, an unknown `kind` for docs, or a duplicate `id` is `malformed`. The parser change is T-0241.

**Two projections of one row.** The `row` projection (fields `id`, `holds`, `not`, `why`, `form`, `read`) is a table line in the parent entry. The `card` projection (all eleven fields) is the first block of the folder's own `AGENTS.md`, followed by user-owned local rules. A cell is one short phrase; the check reports a cell over 70 characters. Detail lives in this design, linked, and not in the entry.

**The root registry is unconditional.** The topic rule (a folder gets its own entry file at two or more documents) does not apply to the root registry: `docs/AGENTS.md` and `.sdlc/AGENTS.md` list every home and every record kind from the layout regardless of how many documents each holds, so a session can place a first document in an empty home. Only the per-home card follows the two-document rule.

**One entry-file layout.** `AGENTS.md` holds one managed block and then user text. The block of a parent entry holds, in this order: what this system is (one sentence), how to use it (read the registry, pick one home, read one file), the `row` table, the `## Decide` list, and the add-a-document checklist. A home entry holds the `card`. `CLAUDE.md` is one line, `@AGENTS.md`. This is the layout `onboard.py` already writes for entry files, with the block content defined here.

**One source of truth.** The machine-readable registry is `## Kinds` in `docs/layout.md` for docs, and `## Kinds` in `.sdlc/layout.md` for `.sdlc/`: a Markdown table whose header names the eleven fields. The decision list is `## Decide`, ordered lines of the form `N. <question>? yes -> \`id\``, ending in one `otherwise -> \`id\``. The same parser reads both files. For `.sdlc/` the smaller choice is a new `.sdlc/layout.md`: `.sdlc/config` is a plain `key: value` file read by `tickets.py` with its own line rules, and a table in it would risk breaking that reader, while a second file of the same shape needs no new parser. The default content of each file is shipped by the plugin and written once when the file is missing, like `docs/layout.md` today.

**One render mechanism.** A single function, `render_registry(layout, projection)`, in the shared module that `onboard.py` and `tickets.py` already share (`TEMPLATE_VERSION` is shared today), produces the block text, the `row` table, the `## Decide` list and the `card`. Two callers: `onboard.py setup` renders the docs entries and the `.sdlc` entries; `tickets.py roadmap` (also run by `new` and `close`) re-renders the `.sdlc/AGENTS.md` block it already regenerates, with the registry as one more section of that block. This is the smaller choice against a second managed block, which would need a name in the marker and a parser change. Authored fields are only in `layout.md`; the entries are projections that carry the layout's digest, as the generative-constructs material describes.

**One drift check, the existing one.** This extends the check `onboard.py check` already runs (it labels each entry file and reads `docs/layout.md`); it is not a second mechanism and `docs_check.py` does not repeat it. `onboard.py check` recomputes each registry block and card from the layout and compares it with the file: a mismatch reads `stale`, the existing word, and `setup` fixes it. It reports a malformed row (missing field, unknown kind, over-long cell, a `not` with no target) as `malformed`. The same code runs on both layouts and also reads `## Legacy` (a glob that no longer matches any path reports `stale`), so the checks R-1 (drift) and R-2 (row shape) apply identically to `docs/` and `.sdlc/`.

**Size.** `onboard.py`'s target is 60 lines per entry (`ROOT_SIZE_TARGET`). Eleven rows and the three lists fit when cells stay short: about 13 lines of table, 8 of decision list, 6 of checklist and 6 of how-to. The `.sdlc/AGENTS.md` block already lists tickets by stage and is near the target, so T-0243 collapses a stage's ticket list to a count above a small number of entries; that is a generator change in `tickets.py` and is the main size risk.

### Worked examples side by side

Both are first drafts for this repository, in the one schema, with the `row` projection. The `card` for `specs/` and for `messages/` is shown after, also in the one layout.

**docs/** (`## Kinds` of `docs/layout.md`)

| id | holds | not | why | form | read |
| --- | --- | --- | --- | --- | --- |
| `specs/` | what the system is and must do; built or accepted designs | unbuilt plans -> `planning/`; dated evidence -> `reports/` | one place to trust as current | kebab-case; `status`, `date` | when changing or using the feature |
| `planning/` | proposals and designs under review, not built | built behavior -> `specs/` | plans must not read as fact | `status` proposed, accepted, rejected or superseded | before building new work |
| `decisions/` | one decision with its reason | steps -> `guides/` | keep the why | `NNNN-slug.md`; superseded, not edited | when a choice looks odd |
| `references/` | lookup facts: APIs, schemas, glossaries | narrative -> `specs/` | facts you look up, not read through | kebab-case; no steps | when you need a fact |
| `guides/` | how-to steps a person follows | lookup -> `references/` | one task, one procedure | verb-first title; numbered steps | when doing the task |
| `reports/` | dated evidence: reviews, audits, benchmarks, releases | living rules -> `specs/` or `guides/` | evidence stays as recorded | `YYYY-MM-DD-slug.md`; dated corrections only | when judging a claim |
| `assets/` | non-Markdown files a doc cites | Markdown -> its home | keep binaries out of text | named for the doc that cites it | when a doc embeds one |
| `archive/` | superseded or retired material | current material | history without clutter | `git mv`; one line says what replaced it | only when asked |
| `other/` | unsorted documents, as a quarantine | permanent homes | nothing is lost while sorting | `owner:` and `review-by:` required | only to sort it |

**.sdlc/** (`## Kinds` of `.sdlc/layout.md`)

| id | holds | not | why | form | read |
| --- | --- | --- | --- | --- | --- |
| `NNNN-slug/` | a ticket: `handoff.md` (`## Outcome` at close), `skips.md` | reader docs -> `docs/` | one folder per unit of work | `handoff.md` front matter; results `<role>-L<n>.md` | when claiming or continuing it |
| `<task>/` | work folders with no ticket: `verify-*`, `merge-*`, `release-*` | tickets -> `NNNN-slug/` | same shape as a ticket folder | handoff plus results | when told to |
| `.NNNN-slug/` | a closed ticket | open work -> `NNNN-slug/` | finished work leaves the listing | renamed by `tickets.py close` | only when asked |
| `messages/` | the git-ignored mailbox | anything that must last -> ticket or `notes.md` | hand work between harnesses | front matter `send_time`, `sender`, `receiver`, `topic` | when mail waits for you |
| `evals/` | dated model and effort experiments | the tables themselves | a table change needs evidence | `evals.py` file format | before changing a model table |
| `proposals/` | candidate changes mined from runs | decisions -> `docs/decisions/` | nothing applied without evidence | `proposals.py` format | when triaging |
| `supervisor/` | idle-host watcher config and state, created by `supervisor.py init` | tickets | keep watcher state apart | `hosts.local.json` | when waking a host |
| `notes.md` | follow-ups not filed, one block per closed ticket | open work -> a ticket | nothing is dropped at close | `## T-NNNN: title (date)` | when sweeping open items |
| `roadmap.md` | the generated queue | edits by hand | one ordered view | generated | when choosing next work |
| `config` | repo-owned `key: value` lines | records | tool settings | `ticket_folders`, `ticket_root`, `external_branch` | by tools |

The `.sdlc` `## Decide` list is the placement rule between the two systems:

1. Does a script or role write it while work runs? yes -> its record type row above.
2. Is it a deliverable a reader returns to? yes -> `docs/`, then the docs `## Decide` list.
3. Must a result outlive its ticket? yes -> promote a copy to `docs/reports/` with `source:`, and the `.sdlc` copy stays.
4. Is it a design that outlived its ticket? yes -> promote a copy to `docs/planning/` or `docs/specs/`.
5. otherwise -> it stays in its ticket folder.

The docs `## Decide` list, ordered:

1. Is it not Markdown? yes -> `assets/`.
2. Is it retired or replaced? yes -> `archive/`.
3. Is it a dated record of something that happened (a run, review, audit, benchmark, release)? yes -> `reports/`.
4. Is it one decision with its reason? yes -> `decisions/`.
5. Is it steps a person follows to do a task? yes -> `guides/`.
6. Is it lookup material (a table, API, glossary)? yes -> `references/`.
7. Does it describe something not built yet? yes -> `planning/`.
8. Does it describe what the system is or must do? yes -> `specs/`.
9. otherwise -> `other/`, with `owner:` and `review-by:`.

**Card layout, identical for both** (a managed block at the top of the folder's `AGENTS.md`, then local rules):

```text
## Registry row
- id: `specs/`            - id: `messages/`
- kind: specs             - kind: mailbox
- holds: ...              - holds: ...
- not: ...                - not: ...
- why: ...                - why: ...
- writer: ...             - writer: ...
- form: ...               - form: ...
- life: ...               - life: ...
- entry: `specs/AGENTS.md` - entry: `messages/AGENTS.md`
- read: ...               - read: ...
- owner: ...              - owner: `messages.py`
## Local rules
(user-owned text)
```

The two columns are one layout; only the data differs. The labels in this design apply to these examples: the rows are our convention and carry no passing placement evidence until T-0248 passes (it has run once and not passed). The managed block of `docs/AGENTS.md` and `.sdlc/AGENTS.md` must say so in one line while that holds: "placement effect unproven; see docs-schema design".

Cross-references, built separately and not part of this design: T-0252 (records which context a run loaded, which is the measurement a later placement study would use), T-0253 (an entry-file resolver in `onboard.py check`, which R-1 should reuse once it exists), T-0254 (lints and a citation resolver, for D-10), T-0255 (one capability contract) and T-0256 (spec vocabulary). They do not change the registry schema; if T-0253 lands first, the render and drift code use its resolver.

### Placement proof (T-0248)

The test that decides whether the pattern is "proven":

- **Fixture:** a throwaway repository with `docs/` holding one existing document in each of the nine homes, the registry and cards in place, and a control copy with the registry and cards removed and the entry files otherwise unchanged. Built by hand first, so the proof does not wait for the render machinery.
- **Briefs:** 12 short briefs, each describing one new document or record whose correct home is hidden from the sessions and fixed before the run (at least 1 per home, 2 boundary briefs with accepted alternates declared in advance, and 3 for `.sdlc` versus `docs/`).
- **Sessions:** fresh, given only a path inside the folder and the brief, with no skill and no other instruction: Claude Code headless `claude -p`, a Claude headless role (the `solo` agent), Codex `codex exec` run in `docs/`, a Codex native subagent, and an interactive Claude session where one can be driven. A session type that cannot be run is recorded as a limit, not skipped silently.
- **Score:** exact home match per brief, per session type, with the registry and with the control. Evidence is the placement each session wrote, committed.
- **Pass rule, set before the run:** proven for a session type only if the with-registry accuracy is at least 10 of 12 and beats the control by at least 3 briefs; "proven across all session types" requires every run type to pass. N is small and each cell is one run, so no significance is claimed; the record says so.
- **Negative control:** the control copy must misplace more than the registry copy. If it does not, the registry is not shown to help, and the design recommends dropping it, as Progressive Context's own rule says.
- **Until it passes,** the status of the pattern is "grounded in the cited evidence, placement unproven", and the worked examples must not claim more.
- **Result (2026-10-06, [record](../../reports/placement-proof-live-run.md)):** registry against control placed 12 against 8 (`claude -p`, pass), 11 against 10 (`solo` agent, fail), 12 against 10 (Codex `codex exec`, fail) and 12 against 9 (Codex native subagent, pass); the interactive session was not run. The control misplaced more briefs than the registry in every type that ran, so the negative control does not fire, but the pattern is not proven across types. One run per cell, no significance. The effect showed on the `.sdlc` versus `docs/` briefs, not on the nine docs homes, which the control placed correctly whenever it wrote a file.
