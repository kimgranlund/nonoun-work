# Examples

Four examples ship with the skill. They do different jobs.

| Folder | What it is | Use it for |
|---|---|---|
| [minimal-system-jig](minimal-system-jig/jig.html) | The worked example. A small system jig over a small host, and it meets the jig contract. | The shape to build to: the core loop, the contract, the change set |
| [maison-jig](maison-jig/README.md) | One system jig for one system. It predates the jig contract. | Seeing the larger patterns at work: pick in both directions, before and after, undo and redo, presets, tabs, the actions menu |
| [inspector-panel](inspector-panel/README.md) | A reusable plain-DOM panel: schema-driven controls, validation, persistence and an element inspector, on ui-geometry lengths. It predates the jig contract. | A tested panel to start from when the host has no components of its own; add the jig markers and change set |
| [token-reference](token-reference/index.html) | A token reference page over its own token source: palette steps, aliases, a dark override, an excluded name and a component that reads the tokens | The valid neighbour for `scripts/check-token-inventory.mjs`, and the start of its defect cases |

## minimal-system-jig

| File | What it is |
|---|---|
| [minimal-system-jig/host/README.md](minimal-system-jig/host/README.md) | The host: a stand-in for a real project, with its two rules |
| [minimal-system-jig/host/tokens.css](minimal-system-jig/host/tokens.css) | Five constants and four derived values |
| [minimal-system-jig/host/components.css](minimal-system-jig/host/components.css), [minimal-system-jig/host/index.html](minimal-system-jig/host/index.html) | A card, a text field and a button |
| [minimal-system-jig/jig.html](minimal-system-jig/jig.html) | The jig: one page, no build step, nothing loaded from the network |
| [minimal-system-jig/changeset.json](minimal-system-jig/changeset.json) | A change set exported from the jig: one change, one override, one failing proposed check and a note |

What to read in `jig.html`:

- It loads the host's CSS by relative link and draws the host's own markup, so the canvas is the real thing.
- Context (canvas width, label length, proof background) sits apart from the five constants. Each context group carries `data-jig-view`, and the `view` check proves using it changes the canvas but not the export.
- A number constant steps by 1 on the arrow keys, by 10 with Shift and by 0.1 with Alt, and scrubs when its label is dragged.
- A changed row shows the old and the new value with a reset.
- One derived value has an override row. It exports under `overrides`, never under `changes`.
- The host's two rules report under `contract`, and the jig's own checks under `proposed`, in separate groups.
- One actions menu holds Copy JSON, Copy as prompt, Import and Reset all.

- `window.jig.probes` declares that both buttons go from 32 to 40 px when the unit steps from 4 to 5, and the `effects` check measures them on the canvas.

It builds the core loop only. Pick, before and after, undo and redo, and presets are taught in [../references/patterns.md](../references/patterns.md).

Check it from a project that has Playwright installed, with paths relative to the skill folder:

```
node scripts/check-jig.mjs examples/minimal-system-jig/jig.html
node scripts/validate-changeset.mjs examples/minimal-system-jig/changeset.json
```

`node scripts/check-jig.mjs --fixtures <group>` runs edited copies of this jig from [../scripts/fixtures/jig.json](../scripts/fixtures/jig.json): `round-trip` (imports that lose the edit or the note), `view` (a proof selector that drops the edit at one option or on the way back) and `effects` (buttons that stay put, a clamp, a missing target).

Two things in it are specific to a page opened from disk. It holds the hash of `host/tokens.css` as a constant, because a page opened as a file cannot read another file to hash it. If you change `tokens.css`, update that constant. And it writes edits on the root element, because that is where the host declares its derived values.

## maison-jig

Read [maison-jig/README.md](maison-jig/README.md) before opening it. It is not a template, and the two scripts do not apply to it.

## inspector-panel

Read [inspector-panel/README.md](inspector-panel/README.md). It was the `inspector-panels` skill. Its own tests run from its folder with `npm test` (Node 24 or later); the two scripts above apply only once a jig built from it has the markers and the change set.

## token-reference

`tokens.css` is the source, `components.css` the chip that reads it, `index.html` the reference. Each row carries its group, the value it shows per theme and a copy control; the "In use" samples repeat a token on purpose. Check it, and the cases built from it (defects, and chips whose padding is fixed, direct or calculated from its token), from a project that has Playwright installed:

```
node scripts/check-token-inventory.mjs examples/token-reference/index.html
node scripts/check-token-inventory.mjs --fixtures
```
