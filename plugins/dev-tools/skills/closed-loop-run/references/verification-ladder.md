# Verification Ladder

Use the cheapest trustworthy check first, then widen.

| Level | Purpose | Typical examples |
|---|---|---|
| V0 Direct | Did this exact change achieve the local signal? | assertion, probe, focused visual check |
| V1 Local | Is the directly affected artifact correct? | unit test, component test, section validation |
| V2 Neighbor | Did immediate dependencies remain correct? | package/subsystem tests, linked workflow checks |
| V3 Representative Integration | Do selected cross-boundary scenarios work? | smoke/E2E subset, representative cases |
| V4 Full Regression | Did previously valid behavior stay valid? | complete relevant suite |
| V5 Outcome | Does the real-world/user objective hold? | task completion, semantic/visual outcome, production-like run |

A repair window normally stops after sufficient V0–V2 evidence. The outer cycle owns V4–V5.

## Levels in SKILL.md terms

- **V0 Direct:** exact assertion for the changed behavior.
- **V1 Local:** affected unit, component, function, document section, query, or task.
- **V2 Neighbor:** directly dependent or coupled subsystem.
- **V3 Representative integration:** selected cross-boundary scenarios likely to expose regressions.
- **V4 Full regression:** complete relevant verification set.
- **V5 Outcome evaluation:** outside-in verification of the real user/system objective.

H1 repair windows normally operate at V0–V2 and may use V3 when inexpensive. H3 owns V4–V5.

Cache and reuse unchanged evidence where validity can be proven. Invalidate cached evidence when its assumptions or dependencies change.

For a live, nondeterministic system, V4 is a full cycle over the series' fixed comparison set and V5 is the live outcome; a keyless replay of a recorded failure is a V0 or V1 check that costs nothing ([live-evaluation.md](live-evaluation.md)).

## Inside-out and outside-in evaluation

Always distinguish these perspectives when both apply.

### Inside-out

Ask whether the system behaved according to its internal structures and contracts:

- invariants
- schemas/interfaces
- dependencies
- state transitions
- architectural boundaries
- policy/rules
- expected intermediate representations
- resource use

### Outside-in

Ask whether the actual consumer-visible outcome is correct:

- task completion
- observable behavior
- usability/clarity
- rendered or produced result
- real environment behavior
- semantic alignment with intent
- quality thresholds

A run is not fully resolved when only one perspective passes unless the specification explicitly scopes verification to one side.

## Worked example: a deliverable meant to run offline after it is moved

A bundle that works from the checkout or a dev server proves the checkout. The user gets a copy in some other folder, opened from disk with no network. Verify the copy the user gets, in the user's conditions, and finish with a real task on it. The `sdlc:checking-rules` skill's release-artifact reference covers the same idea for an installed archive (expected file list from release inputs, compared by membership and bytes); this example adds running the copy after it is moved. When it shows images, slides or films, continue with [a deliverable with media](media-deliverable.md).

The bundle is synthetic: a sample picker. `index.html` links `guide.html#export`, embeds `viewer.html` in an iframe, loads `styles.css`, `config.js` and `app.js`, and `app.js` injects `data/samples.js` at runtime. The user picks a sample and exports it as JSON.

### Identify the artifact first (V0)

Record the entry point, the declared file list (from the packaging list, never from listing the copy being checked), the revision and a SHA-256 per file:

```text
entry: index.html   revision: r-0007
declared: index.html guide.html viewer.html styles.css config.js app.js data/samples.js
sha256 (first 12): index.html 6841afd72f44 ... data/samples.js 4c196bd6e7a8
```

### The ladder for this deliverable

| Level | Check | What can still pass only because the dev tree exists |
|---|---|---|
| V1 Local | Resolve every `href`, `src` and CSS `url()` against the file that owns it ([rules and controls](#resolve-from-the-owner-then-check-the-boundary)), never against the bundle root. Then check each resolved file on its own for three things: it lies inside the delivery root, it exists, and its fragment target exists (`guide.html` has `id="export"`). Grep delivered files for `file://` and for the build host's checkout prefix | Anything composed at runtime: a script-built path, an injected asset |
| V2 Neighbor | Open the entry from the checkout; exercise the link, the iframe, styles and scripts | Every read, since all files sit beside the entry and outside paths resolve too |
| V3 Representative integration | Copy only the declared files to a new temp folder unrelated to the checkout, leaving the checkout untouched. Re-hash the copy against the identity. Open the `file://` entry in a fresh browser context with network off. Log every request, including frame loads; a failed request fails, and so does any request that resolves outside the delivery root | None, if the location check runs: network off does not block `file://`, so an absolute path into the checkout still loads |
| V4 Full regression | Repeat V3 across the conditions the deliverable claims: a narrow viewport (320 px, no horizontal overflow) and a dark viewer (`colorScheme: dark`; for contrast against a host that paints the other scheme, use the rendered check in the `design:ui-colors` skill) | None |
| V5 Outcome | On the relocated copy: pick sample `S-0042`, click Export, save the download and parse its bytes | None |

V5 asserts content, not events: the file is `sample-S-0042.json` and its body is `{"id":"S-0042","values":[3,5,8],"revision":"r-0007"}`. A download event or a click that did not throw proves nothing about the export.

### Resolve from the owner, then check the boundary

A browser resolves a relative reference from the URL of its owner, so V1 does the same:

| Reference | Effective base |
|---|---|
| `href` or `src` in a page, nested or framed | that page's own URL, or its `<base href>` when it has one |
| `url()` in a `style` attribute or a `<style>` block | the same base as the page it sits in |
| `url()` or `@import` in an external stylesheet | the stylesheet's URL, not the page that links it |

Resolving says nothing about delivery. Afterwards make the resolved path canonical (follow `..` and symlinks) and require it to be inside the canonical delivery root, then require the file to exist, then its fragment. Report the three separately: a file that exists outside the root is a failure.

Controls for the resolver, on a small bundle where `index.html` links `styles/site.css`, which paints `url("tile.svg")`, and `docs/guide.html` holds `<img src="mark.svg">` and an inline `background:url(inline.svg)`:

| Placement | V1 must say | Resolving from the bundle root says |
|---|---|---|
| `styles/tile.svg`, beside the stylesheet | pass | fail, wrongly |
| `tile.svg` only at the root, beside `index.html` | fail: `styles/tile.svg` is missing | pass, wrongly |
| `docs/mark.svg` and `docs/inline.svg`, beside `docs/guide.html` | pass | fail, wrongly |
| `docs/guide.html` points at `../../outside.svg`, which exists beside the delivery root | fail: outside the delivery root | fail, but only by missing the file, so the outside read goes unreported |

### Two faults that pass in development

Inject each fault on its own into a good build, run the ladder, then restore the good build and rerun the same interaction.

1. Missing asset. `data/samples.js` stays in the checkout but is left out of the declared list. `app.js` builds its name at runtime, so the V1 reference scan has nothing to resolve, and V2 loads it from the checkout. First caught at V3: the request for `file:///tmp/deliver-X/data/samples.js` fails, the picker never fills, and V4 and V5 cannot run. Had the asset loaded only on Export, V3 would pass and V5 would be the first to catch it; record the level observed, not the one expected.
2. Absolute source path. A dev build writes the checkout root into `config.js` (`root: "/work/checkout/bundle"`), and `app.js` loads `file://` + root + `/data/samples.js`. V1's reference scan and its `file://` grep both pass, because the scheme is joined at runtime; V2 passes. At V3 every request succeeds and nothing fails, yet the location check is red: `file:///work/checkout/bundle/data/samples.js` resolves outside the delivery root. V5 passes too, since the export holds the right bytes. Only the location check catches this fault, and it would have failed on a machine without the checkout. Trust an empty outside-root list only when the same log also shows in-root `file://` subresources (`styles.css`, `app.js`), which proves the log saw file reads at all. The V1 grep for the checkout prefix flagged `config.js` in this run, so it is the cheaper catch when the build host's path is known; keep the V3 location check for when it is not.

Observed (one headless Chromium, Chrome for Testing 161, Playwright 1.66, network off, macOS; a scratch project outside the repository):

| Build | V1 | V2 | V3 | V4 narrow + dark | V5 download |
|---|---|---|---|---|---|
| Good (also the rerun after restoring each fault) | pass | pass | pass, hashes match, 0 outside reads | pass | pass, `S-0042` `[3,5,8]` |
| Missing asset | pass | pass | fail: 1 failed request | fail | not run (no samples) |
| Absolute path | references pass; prefix grep flags `config.js` | pass | fail: 1 read outside the root, 0 failed requests | fail (same read) | pass, which is why V5 alone is not enough |

This claims offline behavior for that one engine and that artifact only. Host checks still outstanding: WebKit and Firefox (whose `file://` rules differ: an iframe or an injected script from disk may be blocked), the viewer the user will really open it in (a mail client preview, a document viewer or a sandboxed host), a real dark host rather than an emulated `colorScheme`, a download folder the user's browser chooses, and a path containing spaces or non-ASCII characters.
