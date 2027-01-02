---
doc-type: report
---

# Design and brand guide review

**At review time I recommended holding the release for two broken wireframe instructions.** Both mismatches were already present in `v1.0.102`. [Version 1.0.103 subsequently shipped and CI passed](https://github.com/kimgranlund/nonoun-work/issues/824#issuecomment-8314383667). The findings below describe the reviewed snapshot.

## Release blockers at the reviewed commit

1. **A reader cannot build reference sheets.** Follow wireframe-review/references/workflows/reference-sheets.md:10-15 with a fresh output directory and Playwright. The index loads, but `node scripts/build-sheets.mjs OUTPUT PLAYWRIGHT` stops with “Specimen registry must match family IDs”. See scripts/lib/specimen-extraction.mjs:8. Under references/style/components, specimens.json:4 registers 22 families. contract.json:1984,2017,2052,2080 adds evidence-comparison, interval-timeline, allocation and kbd, for 26. The failure precedes browser measurements. Require a fresh build and its sheet checks before relying on their evidence.
2. **The demonstration list works but its entries cannot be read.** In wireframe-review run `node scripts/demonstration-context.mjs --list`, then replace `--list` with `checkbox`. The second call exits 1 on stylesheet-0 at scripts/demonstration-context.mjs:9. All 47 records depend on it. In references/style/components/demonstrations.json:2085-2088 the expected digest starts with `9ab7c869`. The digest of the installed stylesheet begins with `73b27878`. Twelve source bindings differ. Recheck all bindings and every lookup after regeneration. The adjacent README.md:5 still says 44.

I reviewed `c376a3fb85dc794c67bd85c3ba527713b80414ee` against `v1.0.102` for T-1749 in a fresh session. I checked the changed guides for conflicting instructions, independently of their authors. The line numbers below refer to that commit. Skill names start under the corresponding plugin's skills directory.

## Six decisions on one project

| Question | Who decides | How to use the other guide |
| --- | --- | --- |
| Colour | **ui-colors** assigns interface roles and checks pairs (SKILL.md:3,51-57). | Take the approved signature from brand-guidelines/references/the-loop.md:157-164. Keep artwork separate per ui-design-system/references/foundations.md:30. ui-materials/SKILL.md:10,163 uses those roles for paint. |
| Length | **ui-geometry** defines the profile, units and equations (SKILL.md:48,58 and references/equations.md:695-712). | ui-frameworks/docs/specs/foundation.md:375-379 implements them. Inspect the chosen basis per ui-kit-inspector/references/change-set.md:172. Compare like profiles per ui-design-system/references/drift.md:173 and ui-docs-site/examples/linked/index.md:5-15. |
| Wording | **ui-content** decides the label, instruction and order of information (SKILL.md:20-30,54-59). | authoring-voice/SKILL.md:23-32,52 checks the words against an approved voice on a declared surface. ui-design-system/SKILL.md:64 carries that copy into the guide. |
| Icons | **ui-iconographer** owns the drawing and catalogue (SKILL.md:8-10, references/icon-rules.md:73 and references/icon-lifecycle.md:3). | Look up approved exports and rights first per brand-system/SKILL.md:25-41,91-96. ui-anatomy/references/parts-record.md:78 records the part. ui-frameworks/docs/specs/icons.md:45-47 sets its box. |
| Brand idea | **make-brand** (SKILL.md:4,88-107) and **brand-system** (SKILL.md:30-40,54-75) both draft the idea. | brand-system uses the make-brand method when available. Otherwise it drafts provisionally. Both preserve owner decisions. check-brand-orientation/SKILL.md:58-64,84-86 checks evidence. creative-team/SKILL.md:66 and brand-expression/SKILL.md:34-40 apply the direction. |
| Released files | **file-brand** stamps and verifies the approved brand distribution (SKILL.md:29-37,53-55,67-70,93-99). | brand-corpus/SKILL.md:99-114 delegates that stamp. file-brand-corpus/SKILL.md:4-6,71-87 makes a reader. Serving its root exposes raw and hidden files. Copy approved pages into a clean tree first. ui-design-system/references/verification.md:29-49 covers the separate guide package. |

For example, the signature ink in the colour exercise measured 4.27:1 against white. The separate action colour measured 4.55:1. Moving the signature straight into a button would miss the 4.5:1 target.

### Two more findings

- **The CSS contract gives two tests for a correct kit.** ui-frameworks/docs/specs/css-contract.md:41,43 says geometry emits no CSS and requires literal lengths. Lines 266-271 describe live expressions. ui-geometry/SKILL.md:32 and references/presets.md:58 offer CSS output. A generated linked kit passes `tokens.mjs --check` with a calculated control part gap. Scope the literal rule to the profiles it actually covers. This does not change who owns the equation.
- **Historical framework checks cannot be reproduced from the plugin.** ui-frameworks/docs/checks.md:364-400 invokes missing platform, forms, recipes, focus-on-top and Panda programs. Both Panda configurations and the executable were unavailable. docs/specs/foundation.md:279-291 and docs/specs/css-contract.md:242 reference absent run, mutate and size programs. The foundation directory yielded no runnable test. Separate those historical instructions from current kit verification.

## What ran

I used disposable copies, fictional content, local repositories, Node 24, Python 3 and Chromium on Linux. I substituted paths, sample names and local dependencies for placeholders. I counted rejected inputs separately from successful examples.

### Brand and identity

- Checked the brand test manifests, Python self-tests, voice checker and proposal from the supplied answers. An article and warning ran. The resulting voice refused an undeclared title with exit 2. A voice declaring that surface accepted the title and fed the interface wording check.
- Exercised the bakery council roster, both host checks, blind collection, claims, chair and joint outputs with simulated responses. The collector counted two responses without a retry. These checks cover wiring and scoring only.
- Ran the guideline ledger, schema, coherence, coverage, card, preview, assembly and provenance checks. Ran corpus conversion in both directions, upgrade and lint. Tested stamping, verification and export, including a source fault that stopped export and a selective copy.
- Ran alpha, knockout and standalone mark checks on SVG and PNG examples. Both palette substitutions preserved the poster and panel geometry. Moving a mark changed 182 of 4,096 samples and failed the comparison.
- Discovered and validated the brand-system fixture. A 16 logical pixel request at double density found the toolbar export. Supplying only 32 bitmap pixels exited 4. The brand-system suite passed 25 tests.
- The Codex prompt preview found the local bakery council. The corpus reader opened the position page from both the sample and the selective handoff on loopback. With external scripts blocked, both displayed the script probe as text without an alert.

### Design examples

- Rendered library-loan, point-on-a-curve and weather-station in a separate figures directory. Build and check passed there. Writing into the skill itself was refused. Built a three-choice component shell, ran the critique handoff doctest and built the week digest.
- Ran icon reading, decisions, authoring with and without the field reply, pickup, rules, lifecycle, lookup and proof examples. Used loop, field signs, curves, camera, pickup, Noise and the font catalogue with a local sans font. Compared the camera at 19 and 20 pixels and overlaid the split curve and pickup pairs.
- At a 16px base, the default control measured 38px in the calculator and linked gave 32px. Ten steps and three part units gave 40px and 15px. The fit marked an 8px gap at ten steps short by 2px. The rule rejected it until I chose the step basis. Generated React and Svelte kits separately.
- Ran material request, merge, CSS, paint, shadow and contrast examples. Ran the inspector geometry tests and demo over loopback. Built a page and site from the custom element sample and skin. Refreshed the linked comparison from the supplied records and checked it again.
- Ran wireframe starter, icons, assembly, token index, revision preparation, context, manifest and feedback examples. A family lookup for choices worked. A combined choices and actions request crossed the size limit. Invalid feedback failed and feedback from the review constructor passed. The demonstration and sheet failures above have different causes.
- Ran the worksheet reconciliation table on the demo with one approval. It reported one proposed change, warned about missing revision evidence and wrote nothing.

- Served the minimal system jig locally. Its change set validated. Editing the unit from 4 to 5 moved both button heights from 32 to 40. A changed base and a wrong original value were both refused. The conditions and neighbours examples ran on loopback, including nine pairs in the latter.

### Reproducing linked measurements

Run the two fixture commands in ui-geometry/references/linked-kit-parity.md:8-9 with fresh output paths. I unpacked the published Affine kit and tokens at 0.56.0 and Nowind core at 1.12.0. I also built clean source archives at Affine `a0556f8791ef51ffb7d32a35797ea3badada2010` and Nowind `1794e7a81d25ab4f7865fd0d333b224899d27672`.

All package digests and all 42 measurement rows matched the checked-in records. Each kit has two published cases and nineteen candidate cases. Only the browser version differed, Chromium 156.0.8078.79 here and 159.0.8154.6 in the records. Published defaults and local candidates share version numbers. Identify the build by its source and digest.

The inspector demo passed 135 checks. For the linked documentation example I changed the test harness to open the same pages over loopback and resolve link checks against that local directory. The 320px and 960px runs passed in light and dark, including the deliberately broken reference and colour checks.

I also served the spacing example over loopback. The original passed all four comparisons. Fixing the large product gap at 8px exposed exactly one difference against the expected 10px. The five-step journey passed with keyboard and pointer at 390px and 1280px. Dropping the edition on the return link broke that step.

### Guide production

- Rebuilt the neutral, Nowind and Affine button pages from their adapters and skins. For these older examples I built the documented sources at Nowind d5a8eb6 and Affine 49d8883. The custom element sample passed at six widths with two code samples.
- The neutral button page passed at six widths. Nowind initially lacked Google Fonts. Mapping its bundled fonts and Phosphor locally gave a clean six-width check of 1,080 samples. Its recipe and utility styles matched in all 432 comparisons. All 16 applicable plain HTML comparisons matched visually.
- With Inter and Inter Tight from the local Nowind build and IBM Plex Mono from Fontsource, Affine passed at six widths across 720 samples. The CDN font request remained untested. Affine matched HTML in 120 cases each for React, Vue, Svelte and JSX and three for A2UI.
- Ran the geometry calculator, fit, line, archetype, observation, panel, CSS, documentation and terms examples. Without a local rule, the two-size example returned a proposal and exit 1. A declared rule is needed for a verdict.
- Ran the kit manifest, migration preview, recipe lint, prop, icon, target and Panda generators. Built the bakery layout and combined showcase scaffold after generating the materials request and colours. The scaffold opened with ten groups and 28 empty slots. It tests assembly only. ui-showcase-bento/references/sources.md:26 discloses the grid background and preset switches where the material brief asks for stripes and separate settings.
- Built the design system twice and compared the output directories. They matched. Ran the shared-label example, inspection queries, CSS audits and fixtures, contract build, check, resolution and paired exercise. The ten-target template correctly returned 70 unknown checks and exit 2. The packaged guide passed with 27 files, 32 local links and two states. Three external links were left unopened.
- The paired Save selectors exposed nine differences without the project configuration. The configured drift example found zero differences and flagged two copies. A reader needs to supply the theme setup as well as selectors.
- The style check caught eight slider mutations across two simulated hosts. The host probe passed twelve checks. It caught 24 broken controls and refused eleven bad fixtures. The press example flagged an inert Show button and a disabled Undo button without a visible difference.
- The anatomy grid example produced a parts record and matched its stored record with zero differences. The broader page checker also asked for controls absent from that grid. I counted those rules as untested.
- Ran the interactive tile example on loopback. A sampled pixel changed halfway through the motion and returned to its initial value at one full cycle.
- Chromium passed the compact geometry fit, component review guards, draft and dimension examples, input cases and material layers. The draft and dimension checks also caught all eleven deliberately broken controls.

The standalone control and guide probes also needed loopback URLs in disposable copies of their test harnesses. The control probe ran 20 negative controls. The guide probe checked eight rules against 26 broken copies with zero failures.

The simulated Figma bridge passed 40 tests. Ship digest and both static content and material checks passed. I generated the primary colour example with #9C4527 and a single hue palette at 230.

The framework command, Escape, icon, shadow and sheet checks passed. The geometry command timed out at 110 seconds. The independent two-kit measurements above cover the linked values.

All 115 icon tests, 25 design system tests and 13 interaction tests passed. One of 262 geometry tests failed when a directory scan reached my temporary Playwright link. After removing that link, all 16 tests in the affected file passed.

## Limits and unrun steps

- **Sheets.** With no generated catalog, the following reference-sheets checks lack their required input. These include sheets, page rhythm, static select, context coverage, component static fallback, demonstration guidance, component review routing, evidence attachment and checking, token rhythm, composition source, choice parity, font observation, semantic colours, index chain and link switching. Blank-frame regression, catalog comparison and boundary comparison also need a baseline. The work-register build, register check, history and gaps delivery need a real register or history. I did not manufacture evidence.
- **Installation and delivery.** Used the reviewed tree directly. Adding the stable marketplace or installing a plugin would exercise another revision and change host settings. I used the installed browser and local assets instead of downloading browsers, opening unrestricted network access or publishing the results.
- **Live services.** I ran the Figma bridge tests against simulated services only, as instructed. No configured Figma bridge, ngrok account, model session, real critic replies, private project data or publication target was used. Host checks and synthetic transcripts cannot confirm live dispatch or evaluate a real council. A supplemental controller self-test timed out. The optional brand-decomposer card lint needs its separate tool.
- **Environment.** Chromium blocked direct file navigation. The wireframe generator stopped at runtime startup on both the minimal example and the preserved revision. This also prevented checking a generated revision in the browser. The jig fixtures, tile exporter and linked guide's original browser harness hit the same policy. The anatomy record suite hit the navigation policy on a data URL.
- **Variant and worksheet pages.** Built both examples. File navigation was blocked for the inlined variant page and all 60 unexpected results in the variant suite. The worksheet browser suite also encountered blocked navigation and timed out.
- **Time limits.** The full kit structure comparison, package mutation probe and colour suite timed out after 110 seconds each. Their completed subchecks do not establish an overall pass.
- **Other browser checks.** The standalone geometry CSS and narrow-panel probes timed out. I could not verify Firefox or WebKit behaviour. The control boundary contrast check and material edges require Firefox. The monochrome check passed its first pixel comparison but timed out.

The [Mac batch result](https://github.com/kimgranlund/nonoun-work/issues/824#issuecomment-8311999550) reports 119 design checks passing at the same commit. I used that result for repeated suite coverage instead of rerunning the aggregate showcase tests, showcase fixture runner, worksheet reconciliation suite and documentation site test suite. I exercised their examples directly. The aggregate result does not establish that either wireframe workflow ran.

## Guide inventory

I read both plugin READMEs, 45 skill guides and 92 other changed Markdown files. Each row includes SKILL.md. Other names are relative to that skill. The comparison excludes contributor instructions and changelog fragments.

### brand-design

Read plugins/brand-design/README.md and the following guides.

| Skill | Additional reading |
| --- | --- |
| authoring-voice | references/check.md, references/propose.md |
| brand-advertising-facts | references/canonical-tests.md |
| brand-corpus | references/corpus-architecture.md |
| brand-expression | None |
| brand-guidelines | references/exemplars.md, references/the-loop.md |
| brand-identity-facts | references/canonical-tests.md, references/failure-modes.md, references/lenses.md |
| brand-methodology-rules | references/creative-collaboration.md |
| brand-rubrics | references/editorial-review.md, references/evaluation-posture.md, references/rubric-brand-strategy.md |
| brand-strategy-facts | None |
| brand-voice-facts | None |
| check-brand-council | references/council-check.md |
| check-brand-orientation | references/project-evidence.md |
| check-brand-rubric | references/short-rubrics.md |
| council-rules | references/blind-fanout-mechanics.md, references/role-agents.md, references/roster-and-personas.md, references/roster-file-contract.md, references/severity-and-voting.md, references/two-phase-model.md |
| file-brand-corpus | None |
| file-brand | assets/calibration/README.md |
| make-brand-guidelines | references/guided-round.md |
| make-brand-muse | None |
| make-brand-stack | references/brand-stack-one-pager.md |
| make-brand | None |
| make-council | references/calibration-worked-example.md, references/domain-intake.md, references/project-council.md, references/roster-and-chair-wiring.md |
| make-critic | references/name-map-convention.md, references/persona-template.md |

### design

Read plugins/design/README.md and the following guides.

| Skill | Additional reading |
| --- | --- |
| brand-system | None |
| component-variants | references/template-contract.md |
| creative-team | None |
| design-crit | references/04-clarity.md, tests/handoff.md |
| explore-variants | references/combine.md, references/handover.md |
| fill-worksheet | None |
| make-figma-agent-connector | None |
| ship-digest | None |
| svg-figure-authoring | None |
| ui-anatomy | references/parts-record.md |
| ui-colors | None |
| ui-content | references/values.md |
| ui-design-system | references/anatomy-journeys.md, references/conformance.md, references/contracts.md, references/drift.md, references/foundations.md, references/sheets.md, references/style-audit.md, references/tokens.md, references/verification.md |
| ui-docs-site | examples/README.md, examples/linked/index.md, references/page-record.md, references/skin.md, references/variants-and-geometry.md |
| ui-frameworks | docs/checks.md, docs/specs/css-contract.md, docs/specs/foundation.md, docs/specs/icons.md, scripts/peers/ui-anatomy/references/structure.md |
| ui-geometry | references/equations.md, references/fit.md, references/lines.md, references/linked-kit-parity.md, references/presets.md |
| ui-iconographer | references/author.md, references/drawing.md, references/family.md, references/icon-axes.md, references/icon-curves.md, references/icon-drift.md, references/icon-geometry.md, references/icon-lifecycle.md, references/icon-lookup.md, references/icon-rules.md, references/pickup.md, references/proof.md, references/workflow.md |
| ui-interaction-dev | references/spec.md |
| ui-kit-inspector | references/change-set.md, references/component-jig.md, references/layout-jig.md, references/prior-art.md, references/system-jig.md, references/theme-jig.md |
| ui-materials | references/construction.md, references/lighting.md, references/transmission.md |
| ui-showcase-bento | references/authoring.md, references/sources.md |
| ui-style-frames | references/tiles.md |
| wireframe-review | references/feedback-workflow.md, references/style/components/README.md, references/workflows/build-core.md, references/workflows/reference-sheets.md |
