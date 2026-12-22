# Evidence and verification

Start with a consequential mismatch a real person might encounter. Work from source → runtime → guide → published output. Record the exact revision, host, input, viewport, mode, expected result, observation and limitations at each step.

## Checks

- **Routing** — From a clean session, locate a rule and its consumers, e.g. the button rule for a public website, or the pressed state on a plugin host. Check whether aliases lead to the same record. A label collision should return choices or request context.
- **Inventory** — Compare components found in exports, code and screens with documented IDs. Compare declared and consumed tokens in each supported context, including fallbacks and local overrides. Report unknown sources, unused or missing records and invalid primitive values. Use an allowlist for intentional literals. Flag ownership and rights conflicts.
- **Examples** — Import product implementations where possible. Identify host adapters, simulations and static proofs. Compare identical source data and editing state, at the same viewport and scale, and [prove it is the same control](conformance.md#compare-the-same-control) first. A screenshot alone cannot prove keyboard or command behaviour.
- **State** — Compare live and reference computed styles and bounds for relevant combinations. Test disabled keyboard changes, stale fields, release outside, pending requests, interrupted transitions, permission loss, accessible names and status announcements. Check that actions are reachable, prerequisites hold and recovery works.
- **Surfaces** — Check representative widths and breakpoint neighbours, focus and zoom, pointer, touch and keyboard, reduced motion, forced colours, dark and light mode and long or RTL content. Prioritise combinations that stress real dependencies. Record actual browser and device coverage. Separate simulated and real assistive technology results.
- **Publication** — Validate deep links, examples, actual downloads, printed sheets, assets, licensing, version compatibility and package entry points. Compare exported and served artifacts with the intended build. Check that public claims match the public channel and that private paths, secrets and unsupported controls are absent.
- **Failure injection** — In a disposable fixture break a token ID, point an example at a missing file, duplicate a synonym, omit a prerequisite or label a simulation shipped. Verify a specific failure. Restore or discard the fixture. Run behavioural checks on the original.

Use [the conformance workflow](conformance.md) to generate a matrix, verify actual bindings and record gaps and exceptions against the specific release.

## Check the guide in a browser

The generator and `node --test` read files. They pass for an example that ignores its fragment. With a trusted Playwright installation and its browser, run this from the skill directory:

```sh
node scripts/guide-probe.mjs "$PLAYWRIGHT_ENTRY" chromium
```

[guide-probe.mjs](../scripts/guide-probe.mjs) builds the guide with the shared-label fixture, then checks search, the index with scripts off, keyboard access to both Undo buttons, result announcements, and state links through a clean load, a reload, Back, Forward and an obsolete ID. Each rule also runs on copies with one part broken and must fail there. `webkit` and `firefox` are the other engines. For a product guide, write the same rules against its own states.

## Check the packaged guide

A guide that works in the checkout can still miss files, or break below the path it is served from. Pack it from a commit and check that package. This needs Node 20+, git and the same trusted Playwright installation. Nothing is installed or published.

1. Commit a plan next to the guide. Use [the bundled plan](../assets/example/guide-package.json) as the pattern:
   - `build`: the command that writes the output. It runs in a clean copy of the commit and gets the output folder and the full revision as its last two arguments. A plan runs code, so pack only a trusted repository.
   - `prefix`: the real path the guide is served from, never the root.
   - `entry` and `files`: the first page, and every output file to serve. Nothing else is copied.
   - `source`: the address of a source file, ending in `{revision}/{path}`. Pass `sourceUrl` to `generate()` to print such links, as [package-example.mjs](../scripts/package-example.mjs) does.
   - `states`: for each link to an example state, the selectors that must be visible there, with their text or `true`. Any other fragment must be an ID on the page it leads to.
2. Pack a named revision into a new folder. `pack` refuses a listed file the build did not write and any file that holds a private path of this machine.

   ```sh
   node scripts/package.mjs pack "$REPOSITORY" v1.4.0 docs/guide-package.json "$work/packed"
   ```
3. Check it in each engine. A local server gives only the listed files, below the prefix.

   ```sh
   node scripts/package.mjs check "$work/packed" "$PLAYWRIGHT_ENTRY" chromium
   ```
4. Publish `packed/site` in a separate job that holds the credentials and opens no browser. Keep `packed/receipt.json` inside: it lists every path in the repository.
5. Check the published copy against the same receipt, without those credentials. Add its address: `… chromium https://design.example/library/guide/`.

The check follows each local link to its destination. It exits 1 and names each problem:

| Name | Meaning |
|---|---|
| `missing-file` | A listed file, link or request gets no 200, even when the current page has the link's fragment |
| `outside-prefix` | A link, redirect or request leaves the prefix, such as `/sheet.css` |
| `html-fallback` | The host answers 200 with an HTML page in place of the expected file |
| `stale-revision` | `build.json` on the host names another revision, or none |
| `changed-file`, `unlisted-file` | The served bytes are not the packed ones, or the file was never packed |
| `missing-fragment`, `state-not-shown` | The destination lacks the ID, or does not show the state |
| `source-revision`, `source-missing` | A source link names a branch or another revision, or a file that revision lacks |

It opens each page once per link and sees the requests made until the page has loaded, not those after a click. Links to other hosts are counted, not followed. Source links are compared with the revision's file list, not fetched.

`node scripts/package-probe.mjs "$PLAYWRIGHT_ENTRY" chromium` proves these rules: it packs the bundled guide from a commit, then breaks copies of the package, and each copy must give exactly its named problem.

### Record what was covered

Keep three lines. One never stands in for another.

| Coverage | Revision | Browser | Result |
|---|---|---|---|
| Source | `4f2c91e` | none | `node --test` passes. No page was opened. |
| Packaged preview at `/library/guide/` | `4f2c91e` | Chromium 153, WebKit 26.6 | 27 files, 32 local links, 2 states, 5 source links, 0 problems |
| Deployed | not known | none | Unverified: not published yet |

Copy the figures from the JSON that `check` prints. It holds no path of your machine. A preview that passes says nothing about the host: redirects, fallbacks and caches are only seen in the deployed line.

## Report

For each issue list severity, scope, intended authority, observed evidence, reproduction, accountable source and smallest fix, then the regression test. Separate proven drift, allowed exceptions, proposals and unverified cases. Report how many cases were exercised out of those applicable. Give shared scale checks, matched comparisons and behaviour checks [separate lines](conformance.md#say-what-was-measured), and write "unverified" when the product could not run. Never claim release parity from an isolated pass, equal values on a shared scale, a locally merged tree or a screenshot.

## Two worked lessons

- **An instrument's controls** — A disabled slider still accepted keyboard edits. A frozen range showed a value of 48/64 with a half-filled track. Compare the rendered fraction to the value and exercise the actual control. The 28 px control size and physical finish belong to that product.
- **A capture tool's importer** — A simulated importer exposed a repair action without an eligible selection. Model the prerequisites and test both paths in context. Keep source, submitted and public capabilities separate. The project's particular corners, icon family and host palette belong to that project.
