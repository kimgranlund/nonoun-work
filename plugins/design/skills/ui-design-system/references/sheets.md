# Component taxonomy and sheets

## Identify the job

Use [the shared contract guidance](contracts.md) for identity, aliases, relation direction and release checks. Open [the taxonomy](../assets/taxonomy.json) by family. Each type has a purpose, inherits its family's sheet template and can override it. Search by intent before choosing a visual match. The optional APG link is a behaviour review route. A native element may already provide the entire interaction. A similar shape alone does not justify an ARIA role.

| Family | Choose by | Boundary case |
|---|---|---|
| actions | What happens on activation? | A link goes somewhere. A button runs a command. |
| input | What can be entered? | Multiline plain text and a structured editor have different contracts. |
| choices | How many values can be selected? | Applying a setting immediately can call for a switch. |
| adjustment | How does the value vary? | A range input is one thumb. A range slider can represent two limits. |
| navigation | What changes location or view? | A tab reveals its associated panel. |
| commands | How are actions grouped? | A menu contains commands. A select changes a value. |
| containment | What belongs or moves together? | A draggable splitter must also work without dragging. |
| overlays | Does focus move? Can the user leave? | Interactive help needs a different pattern from a tooltip. |
| feedback | What has changed? | A badge reports. A tag identifies. A removable tag contains a button. A filter chip changes a criterion. |
| content | How is the information read? | Preserve heading structure and the meaning of a definition list. |
| collections | Does the reader navigate cells? | A read-only comparison often needs a table. An interactive grid owns focus movement. |
| media | How do time, space or data relate? | A chart needs equivalent values. A timeline may also support editing. |
| instruments | Which domain operation is performed? | A meter reports a level. A dial changes it. |
| workflows | What has to persist across steps? | Record partial success, retries, and who can undo. |
| agents | Where does control pass between person and system? | Previewing an edit and applying it require different permissions. |

Treat this as a vocabulary, not a backlog. Record actual variants and contexts on the component. Avoid multiplying type IDs for size, theme, product tier, platform, interaction state or marketing names. Give variants separate records when behaviour or ownership differs. Scope ambiguous terms by host. If a purpose is genuinely missing, extend the project's copy of the taxonomy with a unique kebab-case type, intent and nearest template. Recheck affected lookups.

## Choose a sheet

Start with [shared questions](../assets/templates/common.json), then one profile. The JSON keys are input fields. Values in these templates are prompts, never defaults. Complete each field with a string or list of observations. Use an explicit reason for inapplicable items. Unanswered prompts remain visible for review.

- [Control](../assets/templates/control.json) — An individual interactive part. Include the hit area as well as the visible shape. Test disabled activation and focus combined with hover.
- [Reference](../assets/templates/reference.json) — A reading surface or indicator. Specify meaningful alternatives, units and announcement frequency.
- [Composite](../assets/templates/composite.json) — A coordinated group. Trace child dependencies, roving focus, dismissal, scroll and nested actions.
- [Workflow](../assets/templates/workflow.json) — A sequence of actions. Document permissions, interruption, persistence, retry and undo.

Use the [HTML shell](../assets/templates/page.html) and [stylesheet](../assets/templates/sheet.css) for a local review. Use the same data with the product’s actual components for live pages. Before signing off, compare a real instance at rest, hover, keyboard focus, press, selection, pending, error, disabled and recovery as applicable. Include foreground, background, border, outline, shape, duration and reduced motion. Keep control geometry stable across states.

## Generate a local reference

From the skill directory with Node 20+ and a shell, run the following. No install step is needed for generation.

```sh
work=$(mktemp -d)
node scripts/example.mjs > "$work/inventory.json"
node scripts/generate.mjs "$work/inventory.json" assets/example "$work/guide" --link-examples
node --test
```

Open `index.html` in the output directory printed by the command. Type “Fix selection” in the search box and open the one result, Repair selection. Follow it to the children, open the local simulation, check the disabled command, select the item and activate Repair. Confirm the announced result. The simulation never changes a file.

For a project, replace the [example adapter](../scripts/example.mjs) with an export from its typed registry, JSON declarations, or a reviewed inventory. Keep the adapter in the project. Read committed files at a pinned revision or explicitly label a working copy. Never execute code extracted from unknown projects. Pass the resulting JSON, the source root and a **new** output directory. Existing destinations are refused. Omit `--link-examples` for portable output. Enable it only with trusted local HTML. Linked examples refer back to the original tree, so a published guide has to carry them: [check the package](verification.md#check-the-packaged-guide). The generator checks files, not anchors, bundlers or runtime behaviour.

```json
{
  "schemaVersion": 1,
  "project": "Library",
  "revision": "sample-1",
  "components": [{
    "id": "apply-filter",
    "name": "Apply filter",
    "type": "button",
    "purpose": "Apply the current filter to the results.",
    "status": "documented",
    "owner": "search",
    "sources": ["src/filter.ts"]
  }]
}
```

Replace the example path with a real file. [Inventory](../assets/inventory.d.ts) defines the TypeScript input. Use `satisfies Inventory` when exporting typed data. JSON is checked at runtime. A key given twice in one object is refused and named. Write each source path in the case the file has on disk: another case is refused on every host. Each ID is unique lowercase kebab case. Choose proposed, documented, implemented or deprecated based on evidence. Record approval in `design`, host in `surface`, provenance in `delivery` and test scope in `verification`. A source path does not establish deployment. Use a local HTML path with an optional simple fragment for `example`. Use component IDs for `children`, and project token IDs for `tokens`. These token names are references for inspection. Validate actual values separately with the [token checks](contracts.md).

### Find a control by its visible words

The index searches names, IDs, `aliases` and `labels`. The same words are printed in each row, so they stay readable and findable with scripts off. Every word of the query must occur in one component's terms.

- `aliases` are other names for one component. The manifest resolves each to one ID, and an alias on two components stops the build.
- `labels` are the words the product shows, copied as written. Two components may share one. Labels go into the record and the index, never into `lexicon` or the agent contracts, so agent lookup does not change. Take them from reviewed source data where it exists.
- Give each control that shares a label its own `name`, and set `surface` (its host) or list it in a parent's `children`. The index prints both beside the link and ties them to it for a screen reader.

For a worked case, run `node scripts/example.mjs --shared-label` in place of `node scripts/example.mjs` above. Search for “Undo”: one result is in the Editor toolbar, the other in the Result card.

### Link to one state of an example

Give a live example one fragment per state when reviewers need to discuss that state. The [bundled example](../assets/example/index.html) reads `#variant.theme.outcome`, such as `#compact.dark.failed`. Use it in `example` too: `index.html#compact.dark.failed`.

- **Shareable:** the variant, theme and outcome, each from a fixed list of fixture values. The outcome decides the message and the recovery action on offer.
- **Temporary:** focus, scroll position and the count of simulated edits. A reload clears them.
- **History:** each new state adds an entry. Back and Forward change what is shown. They do not undo or repeat an edit.
- **Opening a link only draws the state.** It never runs the command that would lead there. Keep drawing and editing in separate functions.
- **Retiring a fixture:** remove its ID and never reuse it for another state. An old link then shows a visible notice and the default state. Update the links you own in the same change.
- **Never put real data in a link:** no document text, names, account IDs, tokens or credentials. A fragment stays in browser history, chat logs and screenshots.

The generator checks that the file exists, not that the page restores the fragment. [Check that in a browser](verification.md#check-the-guide-in-a-browser).

## Retrieve and reconcile

1. Read `manifest.json`. Resolve an ID, name or alias through `lexicon` (normalize to NFC, trim, lowercase, collapse whitespace). Read only that ID's `registry` entry and its `record` or `sheet`. For example, “Fix selection” leads to `repair-selection`.
2. Each record belongs to one type in one family. Follow ordered `children` for composition and generated `usedBy` for consumers. Cycles and ambiguous aliases block generation. `sources.json` maps paths to SHA-256 file digests. The inventory digest covers the parsed input serialized as two-space JSON with a trailing newline.
3. Check `coverage.json` for open questions. Pass an optional independent array of IDs as `discovered` to compare implementations with declarations. A null comparison means no discovery. An empty array means discovery found nothing. Write each name as found: `Repair` or `repair button` is kept as written and listed in `onlyDiscovered`. A blank, repeated or non-text entry is refused and named. Compare like scopes. A guide-only workflow can legitimately have no separate anatomy entry. Investigate case, aliases, grouping and host boundaries before treating differences as defects.
4. Regenerate in a clean directory and diff. Review differences in source hashes, names, types, children, prompts and behaviour. Keep generated files read-only. Restrict internal paths and notes to trusted reviewers. Publish a separately reviewed projection.

For an agent consumer, follow `manifest.json` → `contracts` and [check the projection](contracts.md#check-a-release). The paired validation there needs `context:agent-contracts`; without that skill, report it as not checked. The example profile reserves the ID `registry` and the term prefix `id:`. Use lowercase kebab-case IDs up to 80 characters and at most 512 Unicode code points per projected text field, including aliases, revision, design, surface and delivery. Keep longer details in the sheet. Split large releases by audience or domain if an individual JSON file exceeds the reader’s 1 MiB limit.

The generated manifest is the component inventory. The [agent contract fixture](contracts.md) demonstrates a separate action and token graph with context checks. Keep their purposes distinct. The adapter projects shared facts from that graph into the sheets. Production systems should read their own authoritative records.
