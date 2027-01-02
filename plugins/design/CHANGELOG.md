# Changelog

The design plugin, newest first. Releases before this file are recorded in the repository [CHANGELOG.md](../../CHANGELOG.md).

## [Unreleased]

## [0.34.0] - 2027-01-02

Released in marketplace 1.0.103.

### Added

- Icon authors can try a named change at selected sizes and measure drawings with square caps and bevel joins.
- Icon authors can replay an electric pickup edit, trace family constraints and compare editable drawings at two sizes.

### Changed

- Design commands now explain how to upgrade when Node.js is too old. (T-1652)
- Creating or extending a brand system now starts with a working foundation, even with Design alone. Asset lookups remain read-only. (T-1730)

### Fixed

- Design Crit gives each reviewer the shared rubric and shows how a failed task affects later checks. (T-1665)
- Interaction, browser support, inspector and wireframe references link directly to the updated source pages. (T-1673)
- ui-style-frames explains how to work from notes and export a square still and loop from a sample canvas. (T-1684)
- Explore Variants and Fill Worksheet show when a partial answer needs follow-up before a handover or a write. (T-1697)
- Price tables keep missing amounts distinct from zero. The form guide explains how to check each control by keyboard. (T-1698)
- Get button, card and table sizes from one font size and read their measured contrast from one primary color. (T-1699)
- Wireframe review keeps the exit result when a run ends just as it is stopped on a Mac. (T-1701)
- Build three working button alternatives or two screen layouts, copy all notes and ask about conflicting choices. (T-1702)
- ui-materials shows which cards take glass and how to measure label contrast over a picture. (T-1703)
- Build and check a flowchart without a style file, and try a two-release digest with a missing cost. (T-1704)
- UI docs now name missing manifest descriptions. The inspector guide shows how to report undocumented states. (T-1705)
- Proof a new icon family at 16 px and fit a small brand board using the same measurements in both commands. (T-1706)
- Creative teams ask one question about conflicting instructions and name who decided each result. Brand lookups explain expected ambiguity. (T-1707)
- The design system audit shows how to cite conflicting colors and identify which source governs. (T-1709)
- The Figma connector explains which steps need an account and stops the processes it started if setup fails. (T-1735)

## [0.33.2] - 2026-12-31

Released in marketplace 1.0.102.

## [0.33.1] - 2026-12-31

Released in marketplace 1.0.101.

### Changed

- The UI materials guide links to the roles of each design skill, and component variants links to checks for searchable pickers and multi-select. (T-1598)

## [0.33.0] - 2026-12-31

Released in marketplace 1.0.100.

### Added

- New skill `ui-docs-site`: design, build or check the documentation pages of a UI kit in any framework, for people (HTML) and coding agents (Markdown, `llms.txt`, a registry). One record per component, read from the kit's own sources, makes every version. `check-page.mjs` holds the page to its record in a browser, and three finished Button pages show the method (T-1541).
- Icon reviews can keep a drawing at one size and request changes at another. The checker flags a conflicting drawing verdict. (T-1588)

### Changed

- The `ui-colors` regression check generates up to four independent test systems at once and removes its temporary files when interrupted. (T-1511)
- The design plugin listing now mentions UI kit documentation sites, component structure, creative teams, approved brand assets and Figma connector setup. The Claude marketplace also lists worksheets and ship digests (T-1575).
- The narrow window check now tries widths around the page’s media queries and lists widths it had to skip. (T-1586)

### Fixed

- Wireframe review and ship digest refuse to write a page over an input file, even through a link. (T-1522)
- Worksheet previews update while you type even when a form field is named `replaceChildren`. (T-1538)
- The ui-anatomy page check now explains how to replace an obsolete `summary` that names a grid instead of reporting the grid as unnamed. (T-1540)
- The ui-docs-site checks honor PLAYWRIGHT_FROM and CHROME_PATH, report the browser version and clean up test files. (T-1574)
- The `ui-docs-site` examples link the exact NOWIND and Affine UI sources and explain how to build each kit and check its Button page in Chromium (T-1576).

## [0.32.0] - 2026-12-30

Released in marketplace 1.0.99.

### Added

- The ui-colors family exporter can write optional palette classes for a page or region, with named slots and an optional CSS layer (T-1489)
- The ui-colors skill fits one table for mixing accent seeds with neutral steps and reports the color differences, lightness reversals and lost contrast pairs (T-1490)
- The ui-colors skill can write a second stylesheet with one editable seed per accent, with a report on the tradeoffs for each palette (T-1491)

### Changed

- Brand System and UI Design System now default to American English in guidance and generated prose while preserving product copy and identifiers (T-1485)

### Fixed

- Keep generated contrast pairs in both default high-contrast modes of the editable ui-colors stylesheet and name losses after seed edits (T-1500).

## [0.31.1] - 2026-12-29

Released in marketplace 1.0.98.

### Fixed

- design: the Page and grid reports use the same gutter at every density. The bento geometry example now names its standard preset (T-1465)
- design: type specimen captions identify the drawing, its size range and any fallback. The drawing guide measures two returns and the examples identify their sources (T-1466)
- design: clarified variant selection and handover, the release digest and two HTML accessibility examples. The sample brand review date is relative (T-1467)
- creative-team and ui-design-system: the label and journey commands explain unreadable or malformed input in one line and accept JSON with a leading byte order mark (T-1468)
- Explore Variants links an order gap to the held answer, shows answers for removed options and preserves notes as written (T-1475).
- Brand System commands now work through linked skill folders. Design checks flag fragile entry paths and unlisted browser scripts (T-1476).

## [0.31.0] - 2026-12-29

Released in marketplace 1.0.97.

### Added

- ui-geometry: proposal JSON includes the number of sizes explained by the proposed rule, matching the text report (T-1425)
- **`creative-team`.** Give it one sentence or an existing piece of work. It puts together the few disciplines the decision needs, tests the brief and the claims, and compares a revision with what came before. A small script checks a long review of labels and lists every owner note that was cleared.
- **`ui-design-system` measures a control and follows a journey.** `anatomy` and `gutter` report icon, gap, padding and gutter. `journey` checks that a choice survives links, reload and reset. `run-journey.mjs` repeats a journey on a running site.

### Changed

- ship-digest opens with the newest release: each check, what to do, what is not tested yet, known limits and what changed. The open learnings come second, each with three answers that a page of another period finds again. The trend, the last ten releases and the closed rest follow, and each release and learning has an address (T-1399)
- **`explore-variants` keeps more of a reader's answers, and never applies a stale one.** Editing one option holds only the answers to that option and to any that draw from it. A change to anything the options share, such as a style, a script or the introduction, holds every answer. So does the first rebuild of a page made with an earlier version, once. A held answer stays readable, and the reader applies or discards it.
- **A changed option, or an answered one that leaves the page, clears the next step** such as "Build it". The page asks the reader to choose again and keeps the overall note.
- **`explore-variants` can ask where each part goes.** With `data-destinations`, a reader places parts of the options in order, by destination.
- **`brand-system` sends a creative request to the right skill** and keeps ownership, permission, approval and publication apart.

### Fixed

- ui-geometry: conditions and neighbours now run through a symlink to the skill and report the same faults as the direct command (T-1421)
- SVG figures refuse dangling output links and unknown keys in spec allow entries before writing (T-1423)
- The parts search skips hex-like IDs and URL fragments and finds viewport, character and percentage sizes (T-1435).
- Worksheets now name unanswered wrong questions beside Copy and take readers to the missing reasons. The build flags more external template loads (T-1437).
- Design commands run when the skill folder is a symbolic link, including links whose names contain spaces (T-1439).
- Concurrent press checks now count requests on separate ports, so a neighbouring page cannot change a result (T-1441).
- Geometry checks refuse nonfinite sizes and rounding steps and identify formulas that overflow (T-1451).
- Panel drawings now check that dimensions join from edge to edge and that slider zero marks match the table (T-1454).

## [0.30.0] - 2026-12-29

Released in marketplace 1.0.96.

### Added

- `ui-design-system`: find the controls in a guide that do nothing. One command finds the controls of a page without a list, uses each one by pointer and by keyboard on a fresh page, and names those where nothing changed, those that look available but refuse, and those the page marks as an illustration. Links, downloads and requests are stopped and reported as a reaction. It says what it did not look at, and that a reaction is no proof of the right one (T-1372)
- `ui-design-system`: ask what is missing against a list from outside, when a system is created or audited. It asks once whether the project has a list of its own, and else offers the part names of the Radix primitives and the jobs of the twelve Radix colour steps. The answer is a table: present, missing on purpose with the reason, open. Nothing is created without a yes, and for a small project it stops at the parts the product uses. When a system is created, the scales now come before components: raw values with the sizes first, then roles, then parts (T-1373)
- `ui-geometry`: compute every size again from the project's own rule. `node scripts/rule.mjs lengths.json` reads `ui-geometry.rule.json`, a unit and one formula per role with its rounding, and lists the sizes that follow, those that differ with both values, those accepted with a reason, and those no rule covers. A formula is data and never runs as code. Without a rule it proposes one from the sizes, says how many it explains and writes nothing (T-1376)
- `fill-worksheet`: use the builder without the plugin. Each GitHub release carries `fill-worksheet.mjs`, one file that needs only Node and builds a page, reconciles a paste and prints its version, beside its SHA-256. `references/one-file.md` says how a project fetches a fixed version and checks the sum before it runs the file (T-1380)

## [0.29.0] - 2026-12-28

Released in marketplace 1.0.95.

### Added

- The svg-figure-authoring skill makes SVG diagrams, flow charts with lanes and exact drawings from a JSON file or a small module, with a computed layout and checks for overlaps, loose arrows, contrast in light and dark, and missing descriptions (T-1356)
- `ui-geometry`: check a length against its neighbour. `node scripts/neighbours.mjs <address>` compares named pairs of parts as the page shows them: an inner corner in its outer one, the same left or right edge, one baseline, equal heights, a least distance and a least size, each with a tolerance you can set. It repeats that narrow, with large text, with long labels and in a low window, and prints a pair that is missing there as "not there", never as fine. Without a pairs file it proposes pairs from the page and writes nothing (T-1375)
- `fill-worksheet`: ask "is this right?" about what agents assumed. An `assumption` field shows one sentence about the product as it is and how sure the agent is. Keep is one click, Change opens the likely alternatives and a free text, and Wrong question takes a reason. A kept one is recorded as `confirmed from a guess`; a change is a piece of work and is never written back as a value. For up to about 15 values the skill has written steps for the chat, and `reconcile.mjs --record` makes one record in the form the page copies (T-1379)

### Changed

- `explore-variants`: a small question now gets a short way. With two or three answers, nothing to operate and a wrong choice cheap to put back, you see them in one picture, answer with a letter and get a record of three lines. The page stays for everything else, and the reply says which way was taken and why. Both ways read the project's own rules and parts first, mark what an answer would need that the project forbids or does not have, and list every place the choice will reach, also those not shown. The example all answers share now holds ordinary content beside the hard case (T-1382)

## [0.28.0] - 2026-12-28

Released in marketplace 1.0.94.

### Added

- `ui-design-system`: compare what the guide and the running product show. One command opens the same controls on both sides, at rest, hovered, focused and pressed, in each theme and width, and prints every value that differs. It starts with up to five pairs on the command line, or reads the list your project already has. A difference you mean is accepted once with a reason, stays visible, and is reported when it no longer applies. The command also lists texts, values and formulas in the guide that could be loaded from the product (T-1371)
- `brand-system`: portable read-only authority and scoped identity manifest, discovery, logical-master lookup and provenance checks, with invented equal-bitmap-size examples and a public evidence projection (T-1392)

## [0.27.0] - 2026-12-28

Released in marketplace 1.0.93.

### Added

- `ui-geometry`: try a page when it is hard. `node scripts/conditions.mjs <address>` opens it narrow, in a narrow container, with text at 200 %, with labels twice as long and in a low window, and names each element that scrolls sideways, is cut, overlaps, cannot be reached or stands too close for a finger, with the smallest size that fails. Every line shows the size the page really had; a page that did not open or shows a login is never counted as fine. A project file turns conditions off, adds values and lists allowed exceptions. It needs Playwright from your project (T-1374)
- `fill-worksheet`: see what a paste will change before anything is written. `reconcile.mjs --table` lists notes and flags, then each field with its value today, your answer, and whether it will change, changed since you looked or needs a look first. The copied answers now hold each field's revision and a fingerprint, so a field that changed after the copy is held back, and a paste that was retyped or shortened is named and not applied. Answers copied from an older page still work (T-1377)
- `fill-worksheet`: see a value where it will appear. A field can name places with a width and a number of lines, shown in a plain frame or in a piece of your own markup, and the page says in words which part is cut off. Allowed values are choices now, also in worksheets that already had them. "Next unanswered" takes you to the next open field and says how many are left. After a changed or shortened paste the table asks for a fresh copy instead of saying "apply what was approved" (T-1378)

### Changed

- `explore-variants`: a choice now leaves with a record and a list of cases, and after the build the finished work is compared with that list. Your words stay unchanged, and "not judged" is kept apart from "rejected". The recommendation stays closed on the page until you open it, and every variant is one the agent would defend (T-1381)

## [0.26.0] - 2026-12-27

Released in marketplace 1.0.92.

### Added

- `ui-iconographer`: a proof can start with icons at real size beside your label in your own font. Add `typeSpecimen` to the catalogue. The page says when the font did not load, has switchable guides, compares two drawings in one slot and one drawing in two slots, and shows the drawings on a selected surface as a sample. Seven worked examples show when to keep, fill or redraw an icon. A catalogue without the setting gives the same proof as before (T-1344)
- `ui-iconographer`: one icon in a catalogue can have several drawings, each for exact sizes or a range, with an optional fallback. The proof takes the drawing for the asked size and names it with its limits. A gap, an overlap or a missing drawing stops it with a message. A small camera example shows two drawings (T-1345)
- `ui-geometry`: compare whole layouts of a control panel as measured drawings before one is built. The new reference goes from what is operated to one recommendation, with a worked example of two layouts and a script that checks sums and touch areas (T-1357)

### Changed

- `ui-iconographer`: decide what should change before drawing (the drawing, a filled version, the state of the control, the slot, the spacing or the type), with "keep the original" as a full answer. The review looks at the drawing and the type apart and asks what a symbol means before its name is shown. New guidance for letters inside icons and for a weak curve. The brief and the family record have fields for the decision, the correction and the checks still open (T-1343)

## [0.25.0] - 2026-12-25

### Added

- `ui-anatomy`: a guide to the structure of a component. It says which element to use, who owns each part and attribute, which element holds focus, role, name, label and value, and where the state lives, with seven mistakes as wrong and right HTML, and pages for shadow DOM and for React, Svelte and Solid (T-1325)
- `ui-anatomy`: `scripts/check-page.mjs` opens a page in a project's Playwright, as loaded and in each state you name, and reports structural mistakes: half-built comboboxes, references that lead nowhere, a role twice in one widget, popups without a name, labels tied to nothing, nested controls, extra tab stops and focus lost in a redraw. It also reads what is set through ElementInternals. The guide compares the rules with axe-core 4.14.1 (T-1326)
- `ui-anatomy`: a parts record describes the structure of a component as JSON: per part the element, owner, role, name source and allowed content, and for the whole its focus, label and form target. `scripts/compare-record.mjs` compares a record with a rendered page or with another record and names the first differing part and its owner; a map gives a project's own names and selectors. `scripts/draft-record.mjs` writes a first record from a page, state by state, and marks what the page cannot say as open. Records and pages for combobox (also on a text area), grid, tree, menu, labelled field and two-axis pad are in `examples/` (T-1327)
- `ui-frameworks`: `scripts/check-structure.mjs` compares every component of the kit with its parts record on a rendered page, and `scripts/move-structure.mjs` moves the structure of a kit made earlier into records. It writes only with `--write` (T-1328)

### Changed

- `ui-frameworks`: the structure of each kit component is a parts record, `<id>.parts.json`, in the format of `ui-anatomy`. The manifest (schema 2) names the record and no longer holds role, focus, tabindex, form association, element or the structure of its parts; `interaction` holds the states only a pointer or the keyboard brings about. The registry, the stylesheets, the props files and the React and Svelte targets are the same as before. `manifests.mjs` tells the owner of an older kit which command moves it (T-1328)
- `ui-anatomy`: the words root, part, author attribute and managed attribute have their home here, and `ui-frameworks` ships a generated copy (T-1328)

### Fixed

- `ui-geometry`: the Page row of `derive.mjs --containers` prints the preset's own page gutter where the preset sets one, as the `layout › grid` table does. The affine presets printed half the margin: 15px in place of 10px for `affine` at 14px text (T-1316)

## [0.24.0] - 2026-12-24

### Added

- `design-reviewer`: a read-only agent that critiques files and screenshots through one of the 17 designers and changes nothing. Name the designer and the work; it does not open a browser (T-1299)

## [0.23.1] - 2026-12-23

### Fixed

- ship-digest: a CI run with no conclusion no longer adds to the CI wall time, even when it has a finish time (T-1294)

## [0.23.0] - 2026-12-22

### Added

- `ui-content` reads a project's `voice.manifest.json`: its terms, casing and rules take the place of the wording defaults, and accessibility faults stay. Without the file nothing changes (T-1293)

### Changed

- `ui-content`: one short router and three guides, for values, labels and instructions. New rules for plurals, compact numbers, missing values, empty and loading states, and translation. `parseDraft` takes `min`, `max` and `step` (it no longer takes `maxTenths`), `formatNumber` prints a plain quantity without a plus sign, and `words.mjs` finds vague labels, "Please", "Click" and long words. It works without any other skill installed (T-1292)
- Compare headlines with their supporting copy. Check UI labels, instructions and recovery messages against the task and the actual control.

### Fixed

- Every design skill works from its own folder: `component-variants`, `ship-digest`, `ui-frameworks`, `ui-materials` and `wireframe-review` ship generated copies of the peer code they run, the inspector panel tests against its bundled calculator, and the rules that were links into a peer are stated in the skill. `ui-design-system` states its own contract rules; `context:agent-contracts` is optional, and without it the paired validation is reported as not checked. `ui-frameworks` no longer looks beside itself or in `~/.claude/skills`; set `SKILLS_DIR` to use other versions (T-1290)

## [0.22.0] - 2026-12-22

### Added

- New skill `ui-iconographer`: draw, audit and document custom UI icon families and Apple app icons, with a 32 × 32 construction grid, optical sizing, proof sheets and a reader that returns one section or record at a time (#587)

### Fixed

- `explore-variants`: a select the page hides (`hidden` or `display: none` on it) no longer leaves its label and caret in Compare's header. The copied label, select and caret now hide and show together, also while Compare is open. (T-1280, #649)
- `explore-variants`: every copied control in Compare now hides and shows with the page's own control, whatever its type: a range, number, checkbox, select or button group the page hides (`hidden`, `display: none` or `visibility: hidden`, on it or around it) leaves no label, gap or tab stop. (T-1284, #653)

## [0.21.0] - 2026-12-21

### Added

- `ui-design-system`: two short references with worked examples, one for documenting a product whose design is older than its guide and one for comparing peer guides and ending with an ordered plan (T-1268, #630).
- `ui-design-system`: the browser probe proves that a guide control and its product counterpart are the same component, part, data, variant and state before it compares them, names the property that differs, and reports a shared scale check apart from a matched comparison (T-1267, #629).
- `ui-design-system`: find a control in the generated guide by name, ID, alias or the words the product shows, with its host or parent beside it, and link to one exact state of the bundled example. Shared visible labels go in the new `labels` field; aliases stay unique and agent lookup is unchanged. `scripts/guide-probe.mjs` checks both in a browser (T-1266, #628, #625, #624).
- `ui-design-system`: pack a guide from a named commit, serve only its listed files below its real path and check every local link, fragment, example state and request there. `scripts/package.mjs` names missing files, root paths, HTML fallbacks and stale builds, checks a deployed copy against the same receipt, and publishes nothing (T-1274, #638).
- `ui-frameworks` has an optional Chromium probe, `probe-hosts.mjs`, that puts its real buttons on a page with conflicting CSS and reports what broke. It runs in the design browser suite (#640).
- `ui-design-system` can list every style rule in a project's stylesheets with its layer, weight, owner and tokens, and flag the ones that break the project's own policy. New guides cover principles, CSS layers and selectors (#641).

### Fixed

- `ui-design-system`: the same tokens give the same CSS on every Node version. Colour channels are written with ten decimals, so the check for a stale `generated.css` no longer fails after a Node change; regenerate the file once (T-1275)

## [0.20.0] - 2026-12-21

### Added

- `ui-design-system`: check that a product really uses the system, with a component and state matrix, rendered-behaviour probes and the evidence profile shared with `agent-contracts` (#617).
- `ui-design-system`: create, document, extend or audit a whole design system, with a taxonomy of 133 component types, sheet templates and a generator for an offline catalogue and its agent manifest (#612).
- `ui-style-frames`: silent loops for the six wide Element Capture artworks, and all twelve Element Capture portfolio boards as stills and loops in wide and square formats. The plugin download grows from 62 MB to 115 MB.

### Fixed

- `ui-design-system`: the generator refuses and names a repeated inventory key and a source path in another case than the file, on every host; `discovered` names in another case or with spaces are reported as differences; and the design gate runs the token fixture and the paired check with `context:agent-contracts` (T-1260, #614).
- `ship-digest`: a digest with a CI run in progress (null `conclusion` and `finished_at`) validates and builds; the tiles, clock, job times and links say "still running", and the CI wall time counts only finished runs (T-1252, #592).
- `explore-variants`: the dropdowns in the Compare header, copied page controls included, keep clear space between the value, the arrow and the field's edge, the same in Chromium and WebKit (T-1255, #605).
- `fill-worksheet`: autocomplete replaces a whole multi-line name or alias once whatever its line endings, an open index title stays whole after a resize and when it is one long word, and field labels sit inside their panels in WebKit (T-1253, #593).
- `ui-materials`: `check-paint.mjs edges` now fails when any one line of the forced-colours recipe is removed; it also reads the field's edge and focus ring colours, and needs Playwright's Firefox as well as Chromium (T-1249, #589).
- `fill-worksheet`: that title follows its button through a scroll instead of closing, so it stays readable when Tab scrolls the index; once dismissed, a scroll does not reopen it (T-1246, #583, #585).
- `fill-worksheet`: in the by-item index the full title of a cut item stays inside the window on hover and focus, near the bottom edge too (T-1246, #581, #585).
- `fill-worksheet`: in the by-item view a selected record whose title is one long word wraps across lines at 360 px and no longer widens the page (T-1247, #586, #581).
- `fill-worksheet`: Edit on a text with Windows line endings checks the text the reader sees, so an untouched edit no longer breaks a length limit it meets (T-1245, #584, #579).
- `fill-worksheet`: an edited or completed answer keeps its dictionary references when the source uses Windows line endings; an approved value is still copied exactly (T-1245, #584, #578).
- `fill-worksheet`: picking a dictionary name with a Windows line ending leaves the caret right after the name (T-1245, #584, #582).

## [0.19.0] - 2026-12-21

### Added

- New skill `ui-style-frames`: composes portfolio frames, still and animated square tiles, and motion direction from existing UI and brand artwork, with Element Capture, Maison and NOISE as reference sets of matching stills and silent loops, 22 of them square. The references hold 49 MB of images and video, so the plugin download grows from 12 MB to 62 MB.
- `fill-worksheet`: a field's `input` (`short` or `long`) sets the size of its editor apart from its kind, and `placeholder` puts a hint in it. A long answer grows to show all its text, and a text with line breaks keeps them in a one-line field; without the options the editors stay as they were (T-1243, #578).
- `fill-worksheet`: a record with `flags: false` has no whole-record controls. Feedback saved on it earlier stays in the draft, is named on the record and is not copied (T-1244, #580).
- `fill-worksheet`: `view: "by-item"` shows one record at a time beside an index that lists the records under their `group`, with the open fields answered per record and per group. Short fields share a row, and the flat page stays the default (T-1244, #581).

### Fixed

- `fill-worksheet`: in WebKit the page no longer scrolls sideways after the window narrows; the legends kept their old width (T-1244, #581).

### Changed

- `fill-worksheet`: the legend shows the field's label and the smallest length limit that applies ("≤ 80"), its own or a rule's. Fact or Copy shows only when the spec sets `showKind` (T-1243, #579).

## [0.18.0] - 2026-12-20

### Fixed

- `ui-frameworks`: the commands `SKILL.md` names now pass in a kit made for one target. `create-kit.mjs` writes the kit's registry, `manifests.mjs` asks only for the files of the target `kit/kit.json` names and keeps that target's `kit.css`, and `targets.mjs` no longer fails or writes another target's recipes there. A held Escape closes one layer: `dismiss` consumes the repeats of the press that closed it, so a dialog around a menu stays open until the next press. `verify-kit.py commands` and `verify-kit.py escape` check both (T-1239, #574)
- `ui-colors`: with `prefers-contrast: more`, every color variable keeps its contrast value on a Display P3 screen. The dark contrast rule in the P3 upgrade left out the variables whose contrast value fits sRGB, so the plain dark color won there; `check.mjs` and `check.mjs --browser-modes` now name a variable left out (T-1236, #571).

### Changed

- `scripts/check-design-browser.sh` runs the eight browser checks that were run by hand (`check-inputs.mjs`, `check-examples-browser.mjs`, `check-fit-browser.mjs`, `verify-kit.py`, `check-paint.mjs`, `check-build.mjs` with a project, `check-jig.mjs --fixtures` and ui-colors' `--browser-modes`), and the All pages line of `wireframe-review` names the letters its page rows have (T-1240, #575).

## [0.17.0] - 2026-12-20

### Fixed

- `make-figma-agent-connector`: it starts only in a session that can hold the live feed, and reports what it verified. The skill checks for a WebSocket `Monitor` in the current session before any setup and calls only an open feed there connected. `start-bridge.sh` picks the tunnel by upstream and requested host from one read and refuses another host with exit 4; keeps exit 2 and the signup steps for an explicit missing authtoken, with exit 3 for any other failed configuration check; checks npm before the steps that need it; and names a failed `npm ci` or `setup-tls` with the new exit 5. `scripts/bridge.test.mjs` checks it all offline and is a row of `scripts/check-design.sh` (T-1201, #536, #442, #443, #444, #445).
- `ui-kit-inspector`: both checkers now observe the state change they report. `check-jig.mjs` imports into a fresh, isolated page at its base, so an import that applies nothing fails `round-trip`; `view` tries every enabled option of a select and the return to the one it started on; a new `effects` check measures the consumers a jig declares in the optional `window.jig.probes` around the real edit and prints `unchecked` where nothing is declared. `check-token-inventory.mjs` compares a property at two token values, so a fixed 37px fails and a calculated padding passes. `check-jig.mjs --fixtures <round-trip|view|effects>` runs the defect cases (T-1204, #405, #406, #407, #416).
- `ui-colors`: a selector list in `scope` keeps its regions independent: markers and automatic exclusions go on every branch, and a malformed list exits 2. With `lightDark`, forced light and dark sections carry the `light-dark()` pairs themselves, so they paint their own palette inside a dim or contrast section, combined or split. The new `contrastPairs` request key adds your own foreground and background pairs, translucent roles included, to the contrast matrix and its failure totals. `check.mjs --browser-modes <playwright>` checks the rendered modes in Chromium (T-1209, #396, #397, #413).
- `explore-variants`: previews, checks and feedback agree with what the reviewer sees. In Compare a variant keeps the CSS scoped to its `data-variant` and the tokens, colour and type its section inherits; applying a held answer moves the moment's current winner as a click does, and a verdict given in Compare updates the other cards at once; the shared-controls check compares what is drawn in the stage, so a CSS-only theme counts and an unused attribute or a page that moves does not; ticked aspects without a verdict are read as partial feedback, not as an untouched form (T-1203, #410, #411, #412, #418).
- `ui-materials`: necessary edges stay visible and inspected artwork keeps its colours on the ground it is used on. An inactive shadow layer is transparent, never `none` inside a list (`references/lighting.md` › Layer slots); parts are reviewed at actual size on the page and in a panel (`references/composition.md`); a field or overlay edge drawn as a shadow gets a border or inset pseudo-element in forced colours, apart from the focus ring, and artwork under colour inspection is exempt from the mono filter with its ancestors (`references/line-and-mono.md`). The new `scripts/check-paint.mjs` checks all of it on rendered pixels (T-1210, #384, #393, #394).
- `ui-frameworks`: `SKILL.md` gives the step that copies the default icon sources and their license into a project, so `icons.mjs` runs there (T-1206, #387).
- `ui-frameworks`: regenerating `tokens.css` in a React or Svelte kit keeps the control heights, type size and other lengths its recipes read, and with `--tokens used` the colour `reset.css` reads in every target (T-1206, #386).
- `ui-geometry`: fitting agrees with rendered controls. The collector reads the label inset on a side that ends on text, in either direction, and resolves percentage radii on each box's own axes, as the observer now does; the fitter checks each host at its measured outer depth, accepts the documented superellipse opt-in and asks for visual review where a number cannot settle a corner; `references/fit.md` gains a compact fit on a fixed page grid, and `scripts/check-fit-browser.mjs` checks all of it in Chromium (T-1200, #383, #389, #390, #391, #392).
- `ui-content`: a signed value prints U+2212 after a locale's direction mark, and a field keeps either minus from draft to commit; dimension readouts name their pixel space, and copy and save labels say what the recipient gets. Worked examples in `scripts/values.mjs`, checked by `scripts/check.mjs` and, in Chromium, `scripts/check-examples-browser.mjs` (T-1205, #398, #399, #400, #414).
- `component-variants`: review feedback matches what the reviewer did and saw. The whole saved draft is restored before any field takes edits, so a note typed while a preview loads, or after one fails, no longer erases the others; an open export refreshes after the component has handled the action; `Set` and `Map` facts keep their contents, and an unsupported fact is named by variant and field without losing the note; and `checkPopupVisibility` measures rendering instead of trusting `hidden`. `scripts/check-build.mjs <project-with-playwright>` checks each in Chromium with a negative control (T-1202, #419, #420, #421, #437).
- `ui-interaction-dev`: `shadow.composed-target` resolves the pressed control inside the component that owns it instead of from `composedPath()[0]` at the host; the Escape rules give one physical press one dismissal or one reverted draft, repeats consumed; a Move menu is asked of drags to a destination, not of values (T-1199, #401, #402).
- `wireframe-review`: feedback stays tied to real proposals and saved comments, and acceptance reports what a reviewer sees. A note on a proposal its unit does not have is refused by the CLI, a saved review and an import; the header shows only project and revision; Add feedback always appends, and a dismissed edit resumes only from its own comment; the menu check sends Escape to the focused control and asserts dismissal and focus return separately; the contrast check reports hidden targets and opacity or filters on any ancestor as unsupported (T-1198, #422, #423, #424, #425, #439).
- `ship-digest`: tickets and issues the collector could not read show as unknown and make the totals partial, never "0 tickets" or "no issues"; a week's release rows and clock carry their dates; an answer held across rebuilds comes back when its learning does, and a newer one is never overwritten; a changed status sets a saved answer aside until confirmed; a ticket listed twice in one release is refused; `scripts/check.mjs` tests wrapping with a truly unbroken token in each theme, without the sdlc fixture (T-1196, #432, #433, #434, #435, #436, #441).
- `fill-worksheet`: worksheet answers stay the reader's own from choice to write-back. Blank custom text is pending, not a written answer; a dictionary pick replaces only the text it matched, wherever the caret is; two record and field ids never share a radio group or element id; progress counts open fields only and names answers to settled fields; and the new `scripts/reconcile.mjs` holds a pasted approval whose worksheet, round, field or option text changed since the copy (T-1197, #428, #429, #430, #431, #440).
- `ui-showcase-bento`: the final check rejects missing examples, scaled controls and moving faces, and names the specimen. Scale is measured on both axes, for `scale`, `transform` and `zoom` alike, under every axis combination; a standalone `data-face` is compared across invariant axes like any other part; a specimen with no slot, two slots or an unfilled one is a draft warning and a final error; and the scaffold treats a fragment file of only whitespace and comments as unfilled (T-1208, #408, #409, #417).

### Added

- `ui-frameworks`: `SKILL.md` shows how to render the kit in a shadow root, with the theme and default density on an outer wrapper and a density override inside it (T-1206, #388).
- `ui-frameworks`: an optional component sheet, `docs/specs/component-sheet.md` with `examples/component-sheet.mjs`, whose guide and sheet mount one composition of the shipped modules; `scripts/verify-kit.py sheet` operates each live example and reports a missing, empty, renamed or unsupported one by id and target, and `geometry`, `icons` and `shadow` check a copied kit (T-1206, #385).
- `ui-interaction-dev`: rules for who owns the Copy shortcut (`mode.copy-owner`), what a failed copy leaves to save (`async.prepared-result`) and the axis a drag did not move (`drag.untouched-axis`), a two-axis value section in `references/drag-and-drop.md`, and `scripts/check-inputs.mjs`, which proves these and the rules below with real browser input and broken variants that must fail (T-1199, #403, #404, #415).
- `design-crit`: three optional worked examples that separate visible evidence from behavior still to verify: Compare modes in `references/02-experience.md`, First-use handoff in the reverse integration pass of `SKILL.md`, and Live reading in `references/04-clarity.md`, with a signal change as an optional trace trigger (T-1207, #426, #427, #438).

## [0.16.0] - 2026-12-19

### Added

- `ship-digest`: a new skill that renders a period of releases as one page from the digest JSON of sdlc's `digest.py collect` (numbers, clock, releases compared, flow, every release, what we learned, reports, runs and issues) with a Ticket it or Not needed form per learning on the shared page kit; `references/digest.schema.json` is the input contract's home, copied byte for byte to `plugins/sdlc/scripts/fixtures/digest.schema.json` and checked by the `@digest-schema` row of `scripts/check-design.sh`; `scripts/check.mjs` is its check (T-1172).

### Fixed

- `ship-digest`: the learnings section stays readable on a real day: grouped by status and kind, 3 cards per group, with the count left out and the rest listed; evidence with `public: false` reads "not public"; a long unbroken token wraps at 390 px (`overflow-wrap: anywhere`); `scripts/check.mjs` checks the real 2026-12-19 fixture and a long-token input with every details open, each with a negative control (T-1173).

## [0.15.2] - 2026-12-19

### Changed

- `explore-variants` and `fill-worksheet`: the feedback code they share (the form styles, copy with a clipboard fallback, the two-press Clear) has one home in `shared/page-kit/`, generated into each skill's `assets/feedback.css` and `feedback.js` by `shared/page-kit/sync.mjs`, with a drift check as the `@page-kit` row of `scripts/check-design.sh` (T-1169).

## [0.15.1] - 2026-12-19

Marketplace [release 1.0.61](https://github.com/kimgranlund/nonoun-work/blob/main/docs/reports/2026-12-19-release-1-0-61.md). This entry was added on 2026-12-30 (T-1416).

### Changed

- `AGENTS.md` names the row of the design gate that tries the browser runner, and says about how long a whole gate takes. No skill changed.

## [0.15.0] - 2026-12-19

Marketplace [release 1.0.59](https://github.com/kimgranlund/nonoun-work/blob/main/docs/reports/2026-12-19-release-1-0-59.md). This entry was added on 2026-12-30 (T-1416).

### Added

- `ui-kit-inspector`: `scripts/check-jig.mjs` checks that a view control or a window resize changes the canvas and leaves the exported change set as it was (T-1119, #310).
- `ui-kit-inspector`: `scripts/check-token-inventory.mjs` compares a rendered token reference with its declarations in a browser, both ways, and finds a missing or duplicate token even when the counts agree (T-1120, #311).
- `scripts/check-design-browser.sh` runs the browser suite in calls of limited length, with `--list`, `--only`, `--window`, `--results` and `--summary` (T-1136, #336).

### Changed

- `ui-colors` links the token inventory check of `ui-kit-inspector` where a color system is delivered (T-1135, #335).

### Fixed

- `explore-variants` keeps the feedback draft of each exploration and round apart, and holds a draft whose variant changed (T-1116, #307).
- `fill-worksheet` holds a saved answer whose field changed, with Recover and Discard, in place of restoring it (T-1124, #323).

## [0.14.0] - 2026-12-18

### Added

- `ui-geometry`: a native select's caret in the trailing icon slot and icon export by display size and density, with `scripts/icons.test.mjs` (T-1089); narrow panels stable under long labels and changing feedback, with `scripts/check-narrow-panel.mjs` (T-1093); a measured opt-in for nested superellipse corners in section 5 (T-1094).
- `ui-colors`: Host contrast, checked on light, dark and overriding hosts, with two negative controls in `scripts/check.mjs` (T-1090).
- `ui-interaction-dev`: the `async` area, ownership guards for results and feedback timers, with `scripts/async-ownership.test.mjs` (T-1091).
- `explore-variants`: `references/combine.md`, a worked example for a `combine` request (T-1092).

## [0.13.3] - 2026-12-18

### Fixed

- `make-figma-agent-connector` is hidden from implicit invocation in Codex as it is in Claude Code (T-1085), and opens with a Codex host line for the plugin-root and arguments placeholders (T-1086).

## [0.13.2] - 2026-12-17

### Changed

- `wireframe-review`'s boundary contrast check polls until a border transition settles (up to 5 s) instead of a fixed 500 ms wait, which failed on Playwright 1.66.1's WebKit (T-1084).
- Every description opens with its trigger and main NOT neighbour, so design takes 3,492 characters of the skill listing instead of 9,215; `ui-materials` and `wireframe-review` run their scripts from their own folders (T-1064, T-1076).

## [0.13.1] - 2026-12-16

### Added

- `wireframe-review`: `check-review-patterns.mjs <scratch> [engines]` renders the four review-pattern families through Playwright in Chromium, Firefox and WebKit; the evidence lines in `review-patterns.md` and `contract.json` name all three (T-1046).

### Fixed

- `wireframe-review`: `compile-controls.mjs` no longer bans `menu__content`, which `class-naming.md`, `wireframe.css` and every menu recipe use (only `menu__root` and `menu__indicator` stay banned); the switch track's focus border drops `border-color` from its transition like every other control; `check-declarations`, `check-product-foundation`, `check-shell`, `check-focus-replacement` and `check-workflow-controller` had stale expectations and now pass (T-1050).
- `ui-geometry`: `--emit css --preset affine-editorial` writes its four nested corner rows (r_o, r_s, r_row and the hosted ring radius) exactly at 10 and 11px as clamp(r/2, max(r − M, M), r) through `var()`, where 1.0.50 marked them approximate, and `scripts/check-emit-browser.mjs` checks affine-editorial like the other presets; the other presets emit byte for byte as before (T-1049).

## [0.13.0] - 2026-12-15

### Changed

- `ui-geometry`: the four groups are strata (`STRATA`, `--stratum`, the row field `stratum`), so "tier" names only a space tier; `--tier` exits 2 with the new name. `ui-frameworks` manifests and `ui-materials` read `stratum`. Breaking for a reader of `tier` (#171).
- `ui-geometry`: the affine preset is held to `@affine-ui/tokens` 0.45.0 token for token, at 10 to 22px in its three space tiers, by a fixture evaluated in headless Chrome (`scripts/kit-fixture.mjs`, `references/affine-kit.json`) and `scripts/kit-parity.test.mjs`, with no gap left. The affine type roles are re-derived as label, body, title, subheading, heading and display at sm, md and lg (#171).
- `ui-geometry`: `--emit css` under the affine presets keeps `--unit-type-label` and `--unit-type-label-line` as aliases of label-md, so kit components that read them keep a value; `fit.mjs` refuses a `lengths.json` row that still names `tier` with exit 2 naming `stratum` (T-1044).

### Added

- `ui-geometry`: Affine's six type roles at sm, md and lg with their floors (`typeOrder`); the space tiers product, content and brand (`spaceTiers`, `--space`, the section gap); a button's end cell and empty end as shares of h (`ends`); the slider handle width and the compact page margin (#171).
- `ui-geometry`: Affine's theme inputs (`AFFINE_INPUTS`, `affineTheme()`) and the presets `affine-square-dense` and `affine-editorial`, each held to the package's build of that theme (#171).

### Fixed

- `ui-geometry`: `--emit` writes a non-terminating slope as its exact ratio, so the sm and lg range tracks are no longer dropped, and emits the border rows a kit reads (new rows in standard and ladder; no existing value changes); `check-emit-browser.mjs` launches Chrome as root with `--no-sandbox` and finds Playwright's browsers in `PLAYWRIGHT_BROWSERS_PATH` (#171).

## [0.12.3] - 2026-12-15

### Added

- `wireframe-review`: `scripts/check-review-patterns.mjs` renders the `evidence-comparison`, `interval-timeline`, `allocation` and `kbd` families from the html fences now in `references/review-patterns.md` with the skill's stylesheets in headless Chrome at 390 and 1100 px, and asserts no overflow and per-family geometry; the design gate runs it, and the contract evidence names the Chromium render (T-1042).
- `scripts/check-design-browser.sh <scratch>` runs the explore-variants and fill-worksheet Playwright checks and the ui-kit-inspector inspector-panel test against a scratch Playwright project; release CI runs it in a new `design-browser` job (T-1043).

## [0.12.2] - 2026-12-15

### Added

- `ui-geometry`: `scripts/check-emit-browser.mjs` resolves every `--emit css` variable in headless Chrome and compares it with `derive()` at every n for the three presets; the design gate runs it (T-1036).
- `wireframe-review`: `contract.json` lists the `evidence-comparison`, `interval-timeline`, `allocation` and `kbd` families again, each with anatomy, native, javascript and fallback guidance, and a new `references/review-patterns.md` (T-1039).

### Fixed

- `ui-colors`: `system.json` rounds fractional values to 6 decimals, so the default output is byte-identical across Node versions and host `pow` implementations (Node 22 and 24 differed in the last bit); a new check nudges Math results one ulp and asserts the same bytes (T-1041).
- `component-variants` `check-build.mjs` and three `wireframe-review` scripts make their scratch dirs under the system temp dir instead of the macOS-only `/private/tmp`, so they run on Linux (T-1040).
- `ui-geometry`: `--emit css` wraps a scaled snapped row in `calc()`; 1.0.47 emitted 117 `ladder` rows such as `2 * calc(round(...))` that browsers reject (T-1036).
- `ui-showcase-bento`: `check-fixtures.mjs` reads Chrome's dump instead of its exit status and retries once only on a timeout or empty dump, so a loaded host no longer turns a passing sheet red (T-1038).

## [0.12.1] - 2026-12-14

### Changed

- T-1030: `ui-geometry` affine preset gives the control row gap (`2n - 18`, floor 4px) and the gap between surfaces (`4n - 26`) as Affine UI 0.43.0's own rows.

### Fixed

- `wireframe-review`: `check-corpus-graph.mjs` and `check-implementation-ownership.mjs` pass again (three cited files restored, four unbacked component families removed from `contract.json`), and the design gate runs them (T-1033).
- `ui-geometry`: `--emit css` keeps every floored, capped and snapped row as an exact `max()`/`min()`/`clamp()`/`round()` form, so each emitted value equals `derive()` at every n; no row is dropped (T-1032).
- `ui-materials`: `check.mjs` pins every paint role's alpha in `references/paint-pin.json` and names a role that moved; `check.mjs --update-pin` records a deliberate change (T-1035).
- `ui-colors`: `system.mjs` refuses (exit 2) a `familyNames` value that is a role name, so a family's `--colors-<family>-on-solid` never collides with a role variable (T-1031).
- `ui-showcase-bento`: the authoring sheet keeps the no-paint-changes-a-box rule without forbidding a constant-width `border`, and a part's bevel follows ui-materials (T-1029).

## [0.12.0] - 2026-12-14

### Added

- T-1026: `ui-materials` `request.mjs --css` prints every paint role as `light-dark()` from a shade, face and ground (`--signal` for the lamp glow), so a system on another palette gets its paint roles without a ui-colors run (issue #138).
- T-1020: `ui-geometry` elevation gains an inset series for recesses, `--elevation inset-pressed|inset-recessed|inset-display`, in q with its own alpha budget per scheme (issue #142).
- T-1019: `ui-geometry` `--emit css --scope F` writes a registered `@property --F` scope length so a nested scope re-derives from its own font size; plain `--emit css` output is unchanged (issue #139).
- T-1027: `ui-colors` family files carry `--colors-<family>-on-solid` (css, json and dtcg), from the system's solid labels, with a `check.mjs` check (issue #137).

### Changed

- T-1021: `ui-geometry` affine preset refit to `@affine-ui/tokens@0.43.0` (card, dialog, list padding, button end and group gap rows), with popup widths in whole steps of h capped at 12h and an icon gap that scales with the mark (issue #133).
- T-1025: `ui-materials` recess, pressed, display and etch shadows come from ui-geometry's inset series with per-layer `--colors-paint-recess-<k>` roles; `check.mjs` fails a literal px length in them (issue #142).
- T-1018: `ui-geometry` focus ring width has a 2px floor in every preset, whole px under crisp; `--emit css` writes the ring rows as `round(max(2px, ...), 1px)` (issue #136).
- T-1017: `ui-geometry` nested corners floor at half the container radius, `clamp(R/2, max(R - inset, inset), R)` (Affine UI D167), for every nested chain; the kit tokens and the inspector runtime are regenerated (issue #132).

### Fixed

- `ui-materials`: nested preset regions use `@scope (...) to (...)` so the nearest material wins, before the inherited-toggle chain; the construction checklist renders a nested region in both orders (T-1024, issue #140).
- `ui-materials`: a part with a border width keeps it in every material and paints its bevel on that border; a `check.mjs` check refuses a setting block that changes a border width or padding (T-1023, issue #135).
- `ui-materials`: marks drawn as a background, gradient, mask, image or clip-path get a forced-colours answer (`currentcolor` with `preserve-parent-color`, or a system colour), with a `check.mjs` check (T-1022, issue #134).
- `ui-geometry` section 13 names `text-box: trim-both cap alphabetic` and a rendered cap-band check for label centring; the showcase asks for the measurement (T-1016, issue #141).

## [0.11.1] - 2026-12-10

### Fixed

- `ui-colors`: light alpha steps are solved over white, as Radix does, so light `a1` to `a8` stay translucent and rise step by step; dark steps keep their page. The default output digest changed (issue #117, T-0986). Released in marketplace 1.0.34.
- `ui-interaction-dev`, `ui-showcase-bento`, `ui-geometry`: the test command is `node --test`, which runs on Node 24 (T-0982).

## [0.11.0] - 2026-12-10

### Added

- `fill-worksheet`: a new skill that builds one self-contained worksheet page from a spec, for approving, editing or writing many facts and short copy fields, and copies back one feedback JSON object (issue #112, T-0971). Released in marketplace 1.0.33.
- `explore-variants`: the template page is up to 1280px wide for specimens, with prose at 66ch (issue #116, T-0967).

### Fixed

- `explore-variants`: every variant reads every shared control or names it in `data-fb-ignores`, checked by `check.mjs` and `check.mjs --page` (issue #113, T-0968); a base-size stress drives the system root and text size is measured (issue #114, T-0969); prototype CSS is scoped to its variant and an in-page check flags a restyled as-built specimen (issue #115, T-0970).

## [0.10.2] - 2026-11-28

### Added

- `ui-colors`: `families.mjs` writes `manifest.json › steps` (each step 1 to 12 with its group and use) and `manifest.json › pairings` (the four pairing and hover rules), and `USAGE.md` renders its pairing line and hover sentence from that data; `USAGE.md` text is unchanged (T-0896).

## [0.10.1] - 2026-11-27

### Fixed

- `ui-colors`: with `settings.pageTint` and an `ink` anchor, `dim` keeps its own tone (`darkTone` 14 by default): its page is the ink lifted to that tone at the same OKLCH hue and chroma, and its accents re-base on it, so `dim` no longer comes out the same as `dark`. Other modes and output without `pageTint` are unchanged (T-0894).

## [0.10.0] - 2026-11-27

### Added

- `ui-colors`: `settings.pageTint` (0 to 100, default 0 = off, settable per mode in `modes.<id>.settings`) re-bases accent ramps on an anchored page. With a `ground` or `ink` anchor and any value above 0, each accent's step 1 is the mode's page (the ground with `neutrals`), and steps 2 to 8 take the page's tint in OKLab a/b, scaled by the value and fading to none at step 9, at their own luminance. Steps 9 to 12 and APCA placement hold: no step's Lc on the page moved more than 0.20 in the measured runs. With the key on, accents are placed against the anchored page's tone (overriding `toneMax` and `darkTone`, including `dim`). Without it, the CLI prints a `WARNING` when an anchored page's tone differs from `toneMax` or `darkTone` by more than 0.5, and the output is unchanged. New term `page-tint` in `references/terms.json`; default output is byte-identical (T-0893).

## [0.9.0] - 2026-11-27

### Added

- `ui-colors`: `scripts/named.mjs` writes a named-color reference as DTCG (`named.dtcg.json`) and CSS (`named.css`). By default it uses the 148 CSS Color 4 named colors bundled in `scripts/system/named-colors.json`, with no network. `--from <file>` builds from a saved file (a `ColorItem` JSON array, or the saved Encycolorpedia named page in Markdown), and `--source encycolorpedia` fetches `GET /v1/colors/named/{lang}` with `ENCYCOLORPEDIA_TOKEN` into a local `--cache`. No Encycolorpedia data ships in the plugin. Each file records its provenance; `references/named.md` documents it. `families.mjs` now takes its DTCG value shape from the shared `scripts/system/dtcg.js` (output unchanged) (T-0892).

## [0.8.1] - 2026-11-27

### Fixed

- `explore-variants`: the skill description is 1018 characters, under the 1024 that claude.ai keeps, with its triggers and NOT list kept; recorded as differing from the MacBook source (T-0891).

## [0.8.0] - 2026-11-26

### Added

- Five data-visualization director agents, Claude Code only, imported unchanged from the MacBook share: `amanda-cox`, `edward-tufte`, `jacques-bertin`, `mike-bostock` and `tamara-munzner` (`model: opus`); listed in `AGENTS.md`.
- `ui-colors`: opt-in request key `hoverMin` (OKLab ΔE ×100, 0 to 100) moves step 10 of any solid, anchored or at the gamut cusp, until hover differs from step 9 by at least that much in every mode, keeping hue; unset, output is unchanged. The step-10 figures in the 2026-11-24 report came from an anchored run; at default settings dark yellow and lime hover sit near ΔE 3 (T-0884).
- `ui-colors`: P3 that uses P3. Anchors and family anchors take `p3: "exact" | "relative" | "edge"` (or one request-level `p3`), lifting a saturated step 9 toward the Display P3 edge at its own lightness and hue while muted ones scale; naming `p3` writes `modes.<id>.p3Usage` and prints `WARNING effectively sRGB` for a mode under 5% of swatches outside sRGB; `families.mjs --from-p3 <dir>` lays `colors-p3/` out from a P3 run. Default output is unchanged (T-0889).
- `ui-colors`: `scripts/system/radix-colors.json` bundles all 31 Radix scales (steps 1 to 12, light, dark, alpha, P3 and P3 alpha) from `@radix-ui/colors` 3.0.0 with its tarball sha256, and the opt-in request key `compare: "radix"` writes per-family, per-step ΔE, lightness, chroma and hue deltas to `system.json` and a preview column; unset, output is unchanged (T-0885).
- `ui-colors`: `familyAnchors` pins a family by name (`{ "<family>": { value, dark?, step?, darkStep?, reach?, name? } }`, step 9 by default) with a role anchor's semantics and no role, so one run pins all 25 Radix accent step-9 values. `scripts/families.mjs` lays a system out one file per family per gamut (`colors-p3/`, `colors/`) with `light-dark()` variables, `globals.css`, semantic files, `index.css`, `manifest.json` and a generated `README.md` and `USAGE.md`. `references/system.md` gains Family anchors, Plain-word requests and Family files. Evidence: `docs/reports/2026-11-24-ui-colors-radix-match.md` (T-0883).

### Fixed

- `ui-colors`: a pinned step 9 (role anchor or `familyAnchors`) that fails a contrast mode's raised solid floor now takes the least move at the anchor's hue, trying each label and keeping the nearer, and `anchorReport` records it as `solidMove`; pinned orange in `dark-contrast` is `#ffa16e` (ΔE 12.86 from the pin) instead of `#832a00` (ΔE 28.11). Default output is unchanged (T-0890).
- `ui-colors`: the Plain-word request "text looks brown" gives an exact request (`targetsLight` ending 75, 90) with the light orange 11 and 12 it produces, a variant for step 11 at Lc 75, and its side effect on the contrast mode's hover labels; defaults unchanged (T-0886).
- `ui-geometry`: under a preset whose inset is one line (`affine`, the default), a `--density` other than `default` prints a stderr note that density is a scope with another n there, and the header marks it `(no effect: ...)`; unit presets print as before (T-0887).
- `ui-geometry`: an unknown `--preset` exits 2 with `unknown preset "<name>"`, the built-in names and a "did you mean" hint, instead of a raw ENOENT (T-0888).
- `ui-colors`: an unknown `roles` key or anchor `role` exits 2 instead of being dropped silently, and the `brightHues` window is judged once, on the light mode's step 9, so a family no longer changes label treatment between modes (lime in dark at a deeper `keyDepth`). Default output is unchanged (T-0883).

## [0.7.2] - 2026-11-25

### Changed

- `massimo-vignelli` runs on `model: opus` like the other eleven agents, synced from its source on the MacBook share.

## [0.7.1] - 2026-11-24

### Added

- A twelfth designer agent, `massimo-vignelli`, Claude Code only, imported unchanged from the MacBook share. Its source has no `model:` line, so it runs on the session's model; listed in `AGENTS.md`.

## [0.7.0] - 2026-11-24

### Added

- `ui-geometry`: a length is a line a·n + b in the scope's font size, and a preset constant may be one (`{ "a": 2, "b": -8 }`) as well as a multiple of the unit q. An exact preset (`exact: true`, unit 1px) rounds nothing; `affine` is the one shipped (S = 2n − 8, I = n − 9, h = 4n − 26, r = n − 6), with 51 rows held to a measured kit's own lines by a test. `scripts/derive.mjs` gains `--lines` (each length's line), `--whole` (where each length is whole px with nothing snapped, exit 1 if any is not) and `--emit css|json` (custom properties with exact em fallbacks), and presets gain `cardRadius: 'level'`, `spacing.fieldGap`, `spacing.popover`, `spacing.dialog`, `grid`, `marks.sizes` (check box, switch and range at three sizes), `widths.header` (a shell's header, with the docking width), `reasons`, `source` and `fractional`. `scripts/fit.mjs --lines` recovers each length's line from lengths measured at two or more n and says whether one unit holds them. `references/equations.md` › 21 has the model, and the generated `references/lines.md` every row as a line for the standard, ladder and affine presets.
- Eleven designer agents in `agents/` (T-0882), Claude Code only, called as `design:<name>`: `dieter-rams`, `ive-newson`, `jan-tschichold`, `john-maeda`, `karl-gerstner`, `le-corbusier`, `max-bill`, `muller-brockmann`, `muriel-cooper`, `naoto-fukasawa`, `wim-crouwel`. Each is a design director formed by one designer's principles and method. Imported unchanged from the MacBook share; listed in `AGENTS.md`.

### Changed

- `ui-geometry`: `SKILL.md` states the line as the primitive and the unit as one way to give it. **The default preset is `affine`**, no longer `ladder`: `scripts/derive.mjs` with no `--preset` answers in the exact system, where q is 1px, so its q column and `--card <d>` are px. A unit preset named by `--preset` prints what it printed before. `ui-frameworks` `scripts/tokens.mjs` and `component-variants` `scripts/geometry.mjs` now name `--preset ladder`, so their output is unchanged. The message for a refused `cardRadius` names three values.

## [0.6.0] - 2026-11-22

### Changed

- `explore-variants`, formerly `ui-explore-variants`: renamed and synced from the MacBook copy at `8ab4c62`. The skill explores any open question with several answers, not only a UI layout: `SKILL.md` holds the method, and `references/` holds one recipe per subject (`ui.md` with the UI rules that were in `SKILL.md`, `architecture.md`, `strategy.md`, `creative.md`, `review.md`), each naming the specimen, the fixture and the stress. A variant that cannot be operated carries a fourth fact, Depends on, and its claims are marked measured, sourced, estimated or assumed. The feedback JSON's `skill` is `explore-variants`; a JSON from a page built before the rename is still read. The module's storage keys and fallback aspects changed with it.

### Fixed

- `explore-variants`: "Send feedback" is appended to the page's container, so it no longer hides with an earlier round's wrapper. `scripts/check.mjs` gains two checks, each with its control.

## [0.5.1] - 2026-11-20

### Changed

- `AGENTS.md` (T-0863): the Checks section names the Playwright scratch project and the commands for the two browser checks, `ui-explore-variants` `scripts/check.mjs` and the inspector panel's `examples/test.mjs`. Both ran green here (33/33 and 134/134).

### Fixed

- `ui-frameworks` (T-0862): `scripts/tokens.mjs` (and `scripts/panda.mjs`, which builds on it) find `ui-colors`, `ui-geometry` and `ui-materials` inside the plugin's own `skills/` folder, so they run without copies in `~/.claude/skills`. One helper, `scripts/siblings.mjs`, tries `SKILLS_DIR`, then the folder beside the skill, then `~/.claude/skills`, and names every place tried when none has the file. A deliberate difference from the MacBook source. Generated output is unchanged.

## [0.5.0] - 2026-11-19

### Changed

- `ui-geometry` (T-0856): synced from the MacBook copy at `ec93828`. The ladder preset is the default (30px controls at n = 14), `standard` keeps h = 32 (alias `standard-32`), and the dialog inset is a row, `containers.frame.dialog-inset`; the inspector panel's `geometry-runtime/derive.js` and `provenance.json` are rebuilt with `npm run build`.
- `ui-frameworks` (T-0856): synced from the MacBook copy at `97eee29`, the installed build of its source. Adds components (avatar, calendar, date field, file field, pagination, popover, progress, select, separator, skeleton, stepper, tag, toast and others) with React recipes; the build carries no `checks/`, so `checks/focus-on-top` leaves this copy. The 17 `ui-frameworks` rows in `docs/reports/broken-links-allowlist.md` are gone: those `docs/` links no longer break.
- `ui-explore-variants` (T-0856): synced from the MacBook copy at `406b2db` plus its uncommitted `assets/feedback.js` edit. The page uses plain language; internal names move under Technical details.
- `ui-materials` (T-0856): synced from the MacBook copy at `59d4f4b`. SKILL.md is shorter, and `scripts/check.mjs` checks that delineation writes a face's mark tokens.
- `ui-content` (T-0856): synced from the MacBook copy at `f0bf8a6`. Adds its own check, `scripts/check.mjs`, each rule with a planted fault it must catch.
- `ui-geometry` (T-0855): synced from the MacBook copy at `2b1500a`. The floor for a text line on the line grid is 1.15 again (`references/equations.md`, `scripts/derive.mjs` and its tests); the inspector panel's `geometry-runtime/derive.js` and `provenance.json` are rebuilt with `npm run build`.
- `ui-frameworks` (T-0855): synced from the MacBook copy at `2cf5ee1`. Adds `checks/focus-on-top`, a keyboard check of the focus ring over a joined neighbour, named in `docs/checks.md` and the CSS contract.
- `ui-explore-variants` (T-0855): synced from the MacBook copy at `6e5d784`. Pages can name their own verdicts (`data-verdicts`) and pick one variant per moment (`data-pick="one"`); adds its own check, `scripts/check.mjs` with `scripts/check.page.html`, which tests the feedback module in Chromium and WebKit.
- `ui-interaction-dev` (T-0855): synced from the MacBook copy at `ba2f4c4`. The rule spec cites the W3C WAI forms tutorial on placeholder text.

## [0.4.0] - 2026-11-15

### Added

- `ui-materials` (T-0853): paints UI parts in any material and builds components that render in all of them. Imported from the MacBook copy at `ec1743a`; checks run with `node scripts/check.mjs`.
- `ui-content` (T-0853): prints values and labels so they read and line up. Imported from the MacBook copy at `1aafd92`; ships no tests.
- `ui-interaction-dev` (T-0853): builds UI interactions that work for every input from a rule spec. Imported from the MacBook copy at `de8f3a9`; tests run with `node --test`.
- `ui-frameworks` (T-0853): creates a UI kit of light-DOM custom elements (or React) with plain CSS recipes. Imported from the MacBook copy (no git); checks run with `node scripts/manifests.mjs --check` and `node scripts/lint-recipes.mjs`.
- `ui-explore-variants` (T-0853): explores a UI problem as distinct live variants on one page with per-variant feedback. Imported from the MacBook copy at `c7d3ac9`; ships no tests.
- `ui-showcase-bento` (T-0853): generates bento showcases packed to fit, with an in-page checker. Imported from the MacBook copy at `f3fbd78`; tests run with `node --test`.

### Changed

- `ui-geometry` (T-0852): synced from the MacBook copy at `62d0cda`. Adds measured archetypes, dimensions and terms (`references/{archetypes,dimensions,terms}.json`) with their scripts and tests (`archetypes`, `dimensions`, `docs`, `observe`, `terms`, `knowledge.test.mjs`). The built-in preset `massimo` is now `standard` with the same values, so the inspector panel (`PRESETS.standard`, rebuilt `geometry-runtime/derive.js`) and `wireframe-review` (`generate-geometry.mjs` dial, regenerated `geometry.json` and its provenance hash) follow the new name.
- `ui-colors` (T-0852): synced from the MacBook copy at `e9ff385`. Adds `references/terms.json` and a pressed solid role, `-solid-active`, in every mode.
- `ui-colors` (T-0848): renamed from `hct-palettes`, the first of the ui-* skills. Invoke it as `$ui-colors`; the generator id `hct-palettes@4` in output manifests is unchanged.

## [0.3.0] - 2026-11-12

### Added

- `ui-geometry` (T-0841): derives every UI length from a root font size and one unit across four tiers (controls, collections, containers, layout) and fits an existing project to the nearest system. Imported from the MacBook working copy at `1d96fbc`, with a new `agents/openai.yaml`; tests run with `node --test`.

### Changed

- `component-variants` (T-0843): builds its review page from a trimmed kit it owns (`scripts/kit.mjs`, `assets/kit/`: colours, type and one IBM Plex Mono face copied from base-ui) with geometry generated at build time from `ui-geometry/scripts/derive.mjs` by `scripts/geometry.mjs`; it no longer needs base-ui or mathematical-design-system beside it. `ui-kit.lock.json` is removed from the skill and from build output, and `check-build.mjs` now removes `ui-geometry` and the vendored kit as its negative controls.
- `ui-kit-inspector` (T-0842): the `inspector-panel` example takes its geometry from `ui-geometry/scripts/derive.mjs` instead of the Differential Forms resolvers. `npm run build` writes a browser copy to `geometry-runtime/derive.js`, `panelGeometry()` takes `n` in place of `unit`, and `npm test` asserts ui-geometry identities. Control heights change to 28/32/36px with a 20px slot at n = 14.
- `hct-palettes` (T-0841): replaced with the MacBook working copy, which adds a light/dark color system generator (`scripts/system.mjs`, `scripts/system/`), presets (`scripts/preset.mjs`, `scripts/presets.json`), its check (`scripts/check.mjs`), `references/system.md`, `references/system-notice.md`, `references/showcase.md` and `evals/`.
- `wireframe-review` (T-0844): owns a trimmed UI kit and no longer needs `base-ui` or `mathematical-design-system` beside it. The mirrored kit files are its own source, `scripts/kit.mjs` vendors the base-ui modules its scripts call (fonts, runtime, catalog, browser resolver), and `ui-kit.lock.json`, `ui-compatibility.json`, `sync-ui-kit.mjs` and 48 forwarding checks are removed. Six checks the docs name moved in as real scripts. `scripts/generate-geometry.mjs` regenerates the Maison geometry from `ui-geometry` `derive.mjs --json` (product md/md: S 20, I 6, h 32). The review shell's intent disclosure now carries its contract classes, and artifact verification compares the embedded foundation with the full bundle, so `generate.mjs` builds the example manifest again.

### Removed

- `base-ui` and `mathematical-design-system` (T-0845): removed from the plugin. `component-variants`, `wireframe-review` and the `ui-kit-inspector` example own their kits and take geometry from `ui-geometry`.
