---
name: system-atlas
description: >-
  Draw a whole repo, plugin or agent system as workflow diagrams in one artifact. NOT a file-tree or
  dependency graph, or prose architecture docs. Covers a machinery inventory and map, journey marks, an
  enforcement matrix of which stated rules are enforced, and findings. NOT a design-system page (DESIGN.md).
---

# system-atlas

An atlas draws a system twice and reports where the two drawings disagree.

- Outside-in starts from an actor and a goal: what they touch, wait on, decide, and what can go
  wrong for them.
- Inside-out starts from a component and its state: who owns it, which states exist, what crosses
  which boundary, what is never allowed.
- Cross-check: every outside-in step must land on an inside-out node, and every inside-out
  boundary must surface somewhere an actor can see it. Each mismatch is a finding, not a fix.

Every section's eyebrow names its perspective. `scripts/atlas_check.py` fails a page where one
does not.

## No instructions given

Scan first. Ask only unanswered questions, recommended choice first. Use one
`AskUserQuestion` call where available, otherwise ask in chat.

1. Subject: Project, Harness, Repo, Whole system. The detected one goes first, marked recommended.
2. Playbook: Overview (recommended), Onboarding, Audit, Trace one flow.
3. Reader: me, a new contributor, a reviewer or stakeholder. This sets how much vocabulary is
   explained.
4. Size: 5, 9 (recommended), 12 diagrams.

Then:

- Trace gets one follow-up question listing the flows found in the inventory.
- A dismissed ask proceeds on the recommended answers, and the scope line says so.
- For Whole system use the split in `references/playbooks.md`, including the Repo change journey.
- The inventory and the findings run across all subjects whatever the playbook.
- The page opens with a scope line under the header: subject, playbook, reader, size, what was
  skipped. Title is `<Repo name> Atlas`, footer names the sha, and a rerun on the same repo
  updates the same page.

`references/playbooks.md` has the six playbooks, their default diagram lists, the detection
markers and the reader and size rules.

## Procedure

0. Inventory by machinery kind before drawing anything. Walk the detection globs in
   `references/machinery-kinds.md`, one pass per kind, and record every item with its evidence
   path. Then place every stated rule on the enforcement ladder in
   `references/enforcement-ladder.md`. The inventory is what the diagrams are drawn from.
   Before rung 2 or lower, search checks for both rule terms and governed paths. Trace
   registrations to what actually blocks the violation. Record both searches and any
   procedure that prevents it by construction. A missing keyword alone proves nothing.
   When the system mixes maturity (shipped, source-only, simulated demos, experiments, plans,
   retired parts), tag each capability with the optional legend and worked example in
   `references/capability-maturity.md`: maturity and simulated execution are recorded apart, and
   each claim shows only the strongest state its evidence supports. The tagged rows go in the
   optional `capabilities` list at step 5, never in the machinery inventory.
1. Aim for the chosen size. On a small system, keep just the supported concepts (at least
   one per perspective), set `scope.size` to the actual count and explain cuts in `scope.skipped`.
   Read README, skills, agents, scripts, hooks and config. Each concept needs two independent
   evidence paths (`references/evidence-rules.md`). On large systems scouts can return paths and facts.
2. Split the concepts between the two perspectives and pick a diagram kind per concept from the
   fixed table in `references/diagram-kinds.md`. Lifecycle is a state diagram, handoffs are a
   sequence diagram, gates are a flowchart, one-door adapters are a hub.
3. Draft each diagram under `references/mermaid-rules.md`: verbs on edges, human touchpoints
   shown, failure paths shown, at most 14 nodes per canvas, subgraph means ownership, dashed
   means dispatch, thick means result. Kinds are told apart by shape and a mono prefix, never by
   color.
4. Source-truth check BEFORE drawing the page. Take every node and edge label and name the file
   it came from. Cut unsupported labels. Mark file-backed intent as intended.
5. Assemble from `assets/atlas.example.json`. Use a writable copy of this skill as the working
   directory. Save your input there as `atlas.json`. Replace sample metadata with the source
   revision, paths and date. Each section's `rules` holds three sourced points (steps, constraints
   or outcomes), not necessarily three distinct policies. Keep the input trusted: except for
   Mermaid and capability cells, text can contain HTML. Escape source excerpts.
   Never hand-assemble. Run `python3 scripts/atlas_build.py atlas.json page.html` (Python 3.9+).
   It embeds Mermaid for offline use and runs `atlas_check.py`. Fix failures before sharing.
   Open `page.html` offline in a browser:
   check each diagram becomes SVG, opens in the viewer and returns on close.
   To carry a typed capability inventory, add `capabilities`, a list of six plain-text cells per
   row (ID, Capability, Tags, Path 1, Path 2, Kind). The assembler escapes the cells, puts the
   table under the machinery inventory, and adds the seven-tag key once when any tag is used,
   in a diagram alone included.
   Deliver the checked page locally. For authorized publishing on hosts with the Artifact tool,
   list by title and update the prior URL on reruns. Follow `DESIGN.md` and
   `references/mermaid-class-map.md` for styling.
6. Staleness. The atlas is stale the moment any source path it cites changes past the footer sha.
   Say so in the handoff and put the sha where a later reader will find it.

## Outputs

Five, all of them, in the page or in the handoff beside it:

1. Inventory: count per kind, every item with its evidence path.
2. Machinery map: one inside-out diagram, kinds as lanes, who invokes whom, who writes which
   record.
3. Journey marks: on each outside-in step, which kinds fire.
4. Enforcement matrix: every rule against its rung, its enforcer, and for a judged check its
   independence and whether its control can fail.
5. Findings: the list in `references/enforcement-ladder.md`, starting with a rule nothing
   enforces and a check whose control cannot fail, when present.

## Stop rules

- Stop and ask when the system has no discernible actor: an atlas without an outside-in
  perspective is half a deliverable, and the owner may want a different artifact.
- Stop drawing a canvas at 14 nodes. Split the concept instead of shrinking the type.
- Do not publish a page `atlas_check.py` fails. The failures are contract breaches, not style
  notes.
- Do not report a claim carried by one evidence path. Mark it intended and move on.
- Report a stated requirement as loose only after ruling out procedures (3), mechanical
  checks (4a) and judged checks (4b) in scope.

## Reference files

Read each when its step comes up, not before.

| File | Read it |
|---|---|
| `DESIGN.md` | Before writing or editing any page CSS. The visual contract, D1 to D12. |
| `references/playbooks.md` | Before the ask, to pick the recommendation, and again when filling the diagram list. |
| `references/machinery-kinds.md` | At step 0, the inventory pass. Globs, fields, shapes, prefixes. |
| `references/enforcement-ladder.md` | At step 0 and again at the enforcement matrix and findings. |
| `references/perspective-questions.md` | At step 2, to decide which perspective a concept belongs to. |
| `references/diagram-kinds.md` | At step 2, picking the diagram type and the shape per kind. |
| `references/mermaid-rules.md` | At step 3, while drafting every diagram. |
| `references/mermaid-class-map.md` | When a diagram kind paints wrong, or when adding a new kind. |
| `references/evidence-rules.md` | At steps 1 and 4, and before writing any finding. |
| `references/capability-maturity.md` | At step 0, when capabilities differ in maturity or run only in a simulated demo. The legend, a worked six-state example, the removed-evidence case. |
| `references/anti-patterns.md` | At step 3 and again before publishing. |
| `assets/atlas.example.json` | At step 5, to see the input shape `atlas_build.py` takes. |
| `assets/page-template.html` | Only to change the visual contract. `atlas_build.py` fills it. |
| `assets/section-block.html` | The concept section the assembler emits. Read it to change that shape. |
| `assets/table-section.html` | The three table sections (inventory, matrix, findings) and their fixed header rows, with the optional capability table and tag key. |
| `assets/viewer.js` | Only if the inlined viewer in the template needs repair. |
