---
doc-type: report
date: 2026-12-31
---

# What a release check repeats after a repair

I recommend testing reuse of one passing command, `@repo`, only on resumes of the same release. [U] On the two 1.0.100 repeats that could have saved **152 and 150 seconds** on a four-job Mac running Bash 3.2. This needs the maintainer's approval. Nothing about the checks changes here.

## Where the time went

[V] The [three macOS runs](https://github.com/kimgranlund/nonoun-work/issues/824#issuecomment-8261674624) took 403, 390 and 442 seconds in the design gate. The table below gives all command times. The longest command tests the browser **runner** with stubs. Reusing real browser passes later cannot shorten it.

[V] At `7f48ea210`, [the gate](../../scripts/check-design.sh) launches four rows in order by default. Without `wait -n`, it waits for all four. Row 47 shares its batch with rows 45, 46 and 48. Row 48 is the second-longest command in that batch in all three runs. The [release runner](../../scripts/release-check-local.py) runs the gates in sequence.

[U] Replace row 47 with a zero-time hit **in its existing slot**. Keep every other duration fixed. The following replay uses integer seconds, ignoring contention changes and lookup cost.

| Run and commit | Observed gate | Sum of jobs | Sum of four-row maxima | Batch 45 to 48 before / after | Projected gate |
|---|---:|---:|---:|---:|---:|
| A `4e752b9fa` | 403 | 512 | 402 | 180 / 180 | 403 |
| B `a3905578b` | 390 | 486 | 388 | 176 / 24 | 238 |
| C `cfd40f74d` | 442 | 569 | 440 | 176 / 26 | 292 |

The projection subtracts the batch difference from the observed wall time. B and C together fall from 832 to 530 seconds, saving 302 seconds before overhead. A always runs. If only C qualifies, count 150 seconds. If neither qualifies, count zero. Removing the row and regrouping would need a different calculation.

[U] The timing source gives no shell version or launch timestamps. Assigning each next job to the earliest free worker models a successful `wait -n` instead. With four workers B goes from 212 to 99 seconds and C from 225 to 143. Those totals fit the observations poorly. Neither model measures a speedup.

[V] `git diff --name-only 4e752b9fa a3905578b` shows work records and changes under brand-design and dev-tools. `git diff --name-only a3905578b cfd40f74d` is empty. Neither diff touches the row 47 source set below. [U] Git cannot establish unchanged tools or a usable earlier pass.

## What a resume actually repeats

[V] This follows `prepared`, `release` and `verify` in [release-check-local.py](../../scripts/release-check-local.py). A failed step stops the release. The separate batch mode with `--changed` has different rules.

| Step | Work on every resume | Evidence needed to trust a result | How reuse could hide a fault |
|---|---|---|---|
| Prepare | Read the release workflow, compare Node, print CI-only steps and probe Python and its child. Prepare a temporary environment on macOS. | Fresh workflow, executable resolution, version and bytecode checks. CI currently asks for Node 22. | A changed PATH may select another interpreter. A matching major version allows different patches. |
| Admit | Require clean tracked files, read HEAD and require a full record. | Current SHA, full tier and usable history. | A fast record omits jobs. A clean tracked diff misses new files. |
| Full check | Run `check.sh --rerun`. [Selection](../../plugins/sdlc/scripts/check_select.py) retains affected, missing, failed and previously unrun jobs. | Ancestor commit, available saved tree, current snapshot including nonignored untracked paths, complete selection rules and stable tools. | An undeclared reader or changed picture interpreter can escape a path diff. |
| Verify full coverage | Match SHA and tree, inventory and integer zero results. Report `not_run` separately. | Rebuild expected names and compare with the combined full record. Older passing jobs can have older SHAs. | A count can hide a missing job. A zero with a skip proves no execution. |
| Design | Repeat script coverage, entry-path scan, execution audit and all 54 commands. Check the commit again afterward. | Current inventory and actual test execution traces, every input and tool, an explicit pass. No per-command reuse today. | New tests, silent skips, a missing browser or a changed helper can invalidate an old pass. |
| Browser suite | Run the [browser runner](../../scripts/check-design-browser.sh) with three workers. With a new results folder, `--reuse` seeds matching passes and runs pending IDs. | One valid pass per reusable ID. Compare runner, Node, Playwright and core versions, browser manifest and path, OS and architecture, inventory row, skill and reviewed peer or day hashes. | A replaced browser binary at the same path can escape these comparisons. Unclassified launchers lack reusable keys. |
| Summary and close | Run `--summary` even on zero launches. Check totals and repeat full verification after success. | Current run inputs, inventory audit, one pass per ID, positive total equal to ran plus reused, stable SHA, tree and full coverage. | A duplicate, interruption, changed input or late edit can make a successful launch misleading. |

[V] [Ticket #1233](https://github.com/kimgranlund/nonoun-work/issues/1233) reports 9 then 1 full-check jobs repeated and 54 of 61 browser passes reused. The [release guide](../references/release.md) calls for `--fresh` every fifth release, including 1.0.100, and without trusted prior results. That prevents seeding from a previous run. The ticket's repeat counts alone cannot establish the first run's flags. No browser savings enter the estimate.

## What the gate knows about the 54 commands

[V] Rows follow `CHECKS` in [check-design.sh](../../scripts/check-design.sh). The command order matches A through C. A, B and C are the [reported seconds](https://github.com/kimgranlund/nonoun-work/issues/824#issuecomment-8261674624). Zero is a whole-second reading. It does not establish a skip.

The command column gives the gate's explicit entry file or discovery command. The next column gives additional paths or groups known to its `--changed` selector. **Own** means the whole named folder under `plugins/design/skills`. The gate also looks one hop for JS readers of changed skills. Neither mechanism enumerates individual reads.

[V] The last column comes from reading each entry point, discovered tests and their helpers at `7f48ea210`. Names refer to files within the skill unless qualified. Include imported modules, spawned scripts, copied trees and directory membership where listed. Generated temporary outputs are omitted. [U] This source inventory groups files by function. It cannot prove every dynamic or host read.

| Row | Check | A | B | C | Selector | Files found in the check |
|---:|---|---:|---:|---:|---|---|
| 1 | `ui-colors: node scripts/check.mjs` | 100 | 99 | 143 | Own | copied scripts tree, system.mjs, system JS and JSON tables, fixtures, pack/live/seed/system cases, SKILL.md and showcase checker |
| 2 | `brand-system: node --test scripts/brand-system.test.mjs` | 4 | 4 | 13 | Own | brand-system.mjs and examples/fixture including brand-system.manifest.json and PNGs |
| 3 | `creative-team: node --test scripts/reconcile.test.mjs` | 0 | 1 | 3 | Own | reconcile.mjs and its linked CLI, temporary JSON cases |
| 4 | `ui-design-system: node --test` | 4 | 4 | 15 | Own and agent-contracts | tests/*.test.mjs, drift, package, press, probe, matrix, example and generation scripts, assets, outside-list.md, gate and companion presence |
| 5 | `ui-design-system: node scripts/check-packages.mjs fixture` | 2 | 2 | 3 | Own and agent-contracts | skill copy, package and lock files, style-fixture.mjs, example system.json and installed packages |
| 6 | `ui-design-system: node scripts/check-packages.mjs pair` | 4 | 4 | 5 | Own and agent-contracts | both skill copies, package and lock files, cli.mjs, exercise-contracts.mjs, style-proof.mjs and slider.css |
| 7 | `ui-geometry: node --test` | 3 | 3 | 3 | Own | scripts/*.test.mjs, derive, fit, observe, terms, docs, conditions, rule and panel helpers, references including affine-kit JSON and fixtures |
| 8 | `ui-geometry: node scripts/docs.mjs --check` | 0 | 0 | 0 | Own | derive.mjs, fit.mjs, archetypes.mjs, archetypes.json, fit.md, equations.md and lines.md |
| 9 | `ui-geometry: node scripts/terms.mjs --check` | 0 | 0 | 0 | Own | derive.mjs, fit.mjs, terms.json, SKILL.md, equations.md, fit.md, showcase.md and presets.md |
| 10 | `ui-geometry: node scripts/check-emit-browser.mjs` | 8 | 3 | 4 | Own | derive.mjs and Chrome for generated HTML |
| 11 | `ui-geometry: node scripts/check-narrow-panel.mjs` | 7 | 2 | 3 | Own | check-emit-browser.mjs, its derive import and Chrome |
| 12 | `ui-materials: node scripts/check.mjs` | 1 | 1 | 1 | Own | nonhidden skill tree, request.mjs, paint and terms JSON, SKILL.md and reference Markdown |
| 13 | `ui-content: node scripts/check.mjs` | 2 | 2 | 2 | Own | skill Markdown, JS, MJS, JSON, CSS and HTML including values.mjs, words.mjs and voice.mjs |
| 14 | `ui-interaction-dev: node --test` | 1 | 0 | 0 | Own | async-ownership and spec test modules, spec.mjs, spec.md, SKILL.md and check-inputs.mjs |
| 15 | `ui-anatomy: node scripts/check-arguments.mjs` | 2 | 1 | 2 | Own | page-rules.mjs, check-page.mjs, check-rules.mjs, HTML fixtures and page-check.md |
| 16 | `ui-anatomy: node scripts/check-records.mjs` | 2 | 1 | 1 | Own | page-check, parts-page, parts-record, compare-record and draft-record modules, example HTML and JSON, parts-record.md |
| 17 | `ui-showcase-bento: node --test` | 17 | 15 | 17 | Own | bento.test.mjs, lib, pack, scaffold, terms and fixture helpers, layouts, catalogues, sources, references, SKILL.md, trigger data, sibling showcase.md briefs, ui-colors terms.json and Chrome |
| 18 | `ui-docs-site: node scripts/test.mjs --no-browser` | 3 | 2 | 3 | Own | record and Markdown libraries, adapters, build, audit, skin, check-page and compare-forms scripts, neutral examples |
| 19 | `ui-iconographer: node --test evals/proof.test.mjs` | 9 | 8 | 10 | Own | test-font.mjs, proof, grid-study, read and specimen scripts, family template, catalogues, examples, SVG and guides |
| 20 | `ui-iconographer: node --test tests/decisions.test.mjs` | 0 | 0 | 0 | Own | decisions.mjs, read.mjs, loop.json, family.template.json and family.example.json |
| 21 | `ui-style-frames: node --test evals/boards.test.mjs` | 0 | 0 | 0 | Own | reference index files, PNG contact sheets, WebP board directories and image headers |
| 22 | `ui-showcase-bento: node scripts/check-fixtures.mjs` | 8 | 8 | 8 | Own | lib.mjs, scaffold.mjs, check.js and Chrome |
| 23 | `ui-showcase-bento: node scripts/terms.mjs --check` | 0 | 0 | 0 | Own | lib.mjs, scaffold.mjs, terms.json, catalogues and geometry, color and material source specs |
| 24 | `ui-frameworks: node scripts/tokens.mjs --check` | 5 | 5 | 5 | Own | kit.config.json, recipe CSS, tokens.css, trim-tokens.mjs and peers for colors, fills and geometry |
| 25 | `ui-frameworks: node scripts/manifests.mjs --check` | 0 | 0 | 0 | Own | manifest schema, states.json, kit manifests, parts, target files, registry and CSS |
| 26 | `ui-frameworks: node scripts/lint-recipes.mjs` | 0 | 0 | 0 | Own | manifests.mjs, states.json, tokens.css, icons.css and component CSS |
| 27 | `ui-frameworks: node scripts/check-structure.mjs` | 1 | 1 | 1 | Own | create-kit, manifests, structure, structure-pages, move-structure and props modules, kit, references and anatomy peers |
| 28 | `ui-frameworks: python3 scripts/verify-kit.py icons` | 1 | 1 | 1 | Own | SKILL.md restyle steps, icons.mjs, kit styles, icon library and copied kit files |
| 29 | `ui-frameworks: python3 scripts/verify-kit.py commands` | 54 | 53 | 55 | Own | SKILL.md commands, create-kit.mjs, kit tree, scripts and references copied for each command |
| 30 | `ui-kit-inspector/examples/inspector-panel: node --test examples/geometry.test.mjs` | 0 | 0 | 0 | Own | panel-geometry.js and geometry-runtime derive.js |
| 31 | `wireframe-review: node scripts/generate-geometry.mjs --check` | 1 | 0 | 0 | Own | local derive.mjs and maison geometry.json and geometry.css |
| 32 | `wireframe-review: node scripts/selftest.mjs` | 1 | 2 | 1 | Own | model.mjs, example manifest, manifest and feedback schemas, build.mjs and bundled assets |
| 33 | `wireframe-review: node scripts/check-no-legacy.mjs` | 0 | 0 | 0 | Own | compile-controls.mjs, control-markup.mjs, app.mjs, prototype-runtime.js, wireframe.css and shell.css |
| 34 | `wireframe-review: python3 -B scripts/check-source-submission.py` | 1 | 1 | 1 | Own | source_submission.py and run-eval-attempt.py with a stub executable |
| 35 | `wireframe-review: node scripts/check-token-membership.mjs` | 8 | 7 | 9 | Own | token-index, token-inspection, compile-controls, build, standalone token and artifact verification scripts, example manifest and assets |
| 36 | `wireframe-review: node scripts/check-context-reader.mjs` | 1 | 0 | 1 | Own | read-context.mjs and generated Markdown cases |
| 37 | `wireframe-review: node scripts/check-experimental-boundary.mjs` | 0 | 1 | 0 | Own | assets tree of HTML, CSS, MJS and JS files |
| 38 | `wireframe-review: node scripts/check-review-ids.mjs` | 0 | 1 | 0 | Own | model.mjs, manifest.schema.json and minimal.manifest.json |
| 39 | `wireframe-review: node scripts/check-corpus-graph.mjs` | 0 | 1 | 0 | Own | whole skill directory listing, contract.json files, Markdown and local link targets |
| 40 | `wireframe-review: node scripts/check-implementation-ownership.mjs` | 0 | 1 | 0 | Own | components, select and navigation-menu contracts, referenced implementation files and evidence guides |
| 41 | `wireframe-review: node scripts/check-review-patterns.mjs` | 2 | 1 | 2 | Own | chrome.mjs, review-patterns.md, style contract and Chrome when available |
| 42 | `component-variants: node scripts/check-build.mjs` | 1 | 0 | 0 | Own | review, derive and build modules, copied scripts and assets including review-support.mjs and shell.css |
| 43 | `fill-worksheet: node --test scripts/reconcile.test.mjs` | 1 | 0 | 1 | Own | build, marks, reconcile, schema, places and assumption case modules, demo and feedback JSON, assets and SKILL.md |
| 44 | `ship-digest: node scripts/check.mjs` | 4 | 4 | 4 | Own | scripts, references, assets and SKILL.md including schema, build, sample and one-release digest files |
| 45 | `svg-figure-authoring: node --test` | 5 | 4 | 5 | Own | figure and geom tests, geom, style, layout, spec, rules and figure modules, expected geometry JSON, example sources and SVGs, authoring guide |
| 46 | `make-figma-agent-connector: node --test scripts/bridge.test.mjs` | 21 | 21 | 22 | Own | start-bridge.sh, SKILL.md and the skill's JSON test cases |
| 47 | `@repo: bash scripts/test-design-browser.sh` | 180 | 176 | 176 | Browser shell scripts | check-skill-tests.py, plugin-tests.py, wireframe-review check-*.mjs names, digest day, Git state and stub trees (details below) |
| 48 | `@linked-commands: node plugins/design/skills/ui-geometry/scripts/linked-commands.mjs` | 25 | 24 | 26 | Design script MJS | linked-commands.mjs cases and transitive inputs across eight skills including kit, geometry and bento data |
| 49 | `@page-kit: node plugins/design/shared/page-kit/sync.mjs --check --skills plugins/design/skills` | 0 | 0 | 0 | Page kit and feedback assets | sync.mjs mapping of feedback.css and feedback.js to explore-variants, fill-worksheet and ship-digest |
| 50 | `@voice-copy: node plugins/brand-design/skills/authoring-voice/scripts/copy-voice.mjs --check --and-skill` | 3 | 3 | 3 | Authoring voice and ui-content | voice.mjs at both ends, check.mjs, author.mjs, SKILL.md, references and example voice guides |
| 51 | `@digest-schema: node plugins/design/skills/ship-digest/scripts/schema-copy.mjs --check --skills plugins/design/skills` | 0 | 0 | 0 | Home, copy and copier | schema-copy.mjs comparison of the two digest.schema.json files |
| 52 | `@digest-day: node plugins/design/skills/ship-digest/scripts/check.mjs --input plugins/sdlc/scripts/fixtures/digest-2026-12-19.json` | 4 | 4 | 4 | ship-digest and day JSON | row 44 inputs plus the recorded day |
| 53 | `@worksheet-bundle: node scripts/worksheet-bundle.mjs selftest --skills plugins/design/skills` | 12 | 11 | 12 | fill-worksheet, builder and release guide | plugin manifest, gate, worksheet source tree including scripts, schemas, assets and demo data |
| 54 | `@peer-copies: node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs --check --skills plugins/design/skills` | 4 | 4 | 4 | Design skills and two dev-tools skills | peer-copies.mjs mappings, material request and color system scripts, generated.json files, source and destination trees including framework peers, inspector runtime and extension examples |

[V] Two additional paths matter for interpreting that table. Row 53 copies `plugins/design/.claude-plugin/plugin.json`. Row 54 reads trees in `plugins/dev-tools/skills/chrome-extension` and `plugins/dev-tools/skills/browser-extension-verify`. The selector names those two skill folders but misses the manifest for row 53. Overrides such as `AGENT_CONTRACTS` and `SKILLS_DIR` can redirect reads.

## Two ways to reuse a wrong pass

[V] I used disposable copies from `7f48ea210` on Linux. I compared exit codes and file digests across each pair of runs. Matching digests would return that old zero. These are tests of proposed shortcuts. The current design gate always executes the commands.

1. **An input missing from the selector.** Copy the four shell and Python files below plus `scripts/plugin-tests.py` and the wireframe-review skill into a scratch tree. Run `bash scripts/test-design-browser.sh --output` there. It exited 0. Append `raise RuntimeError("planted")` on its own line to the copied `scripts/plugin-tests.py`. The following command gave identical output before and after the edit.

   ```sh
   sha256sum scripts/{check-design.sh,check-design-browser.sh,check-skill-tests.py,test-design-browser.sh}
   ```

   The rerun exited 5 with `RuntimeError: planted`. The [stub test](../../scripts/test-design-browser.sh) copies this helper in `removed_row` and the audit loads it. No design selection rule names it for row 47. This exercised the output subset that the full command also runs.

2. **A tool update.** In the copied wireframe-review skill, append `import imghdr` to `check-source-submission.py` in its scripts folder **before both runs**. Run `python3 -B scripts/check-source-submission.py` with Python 3.12.14. It exited 0 with a deprecation warning. Repeat with Python 3.13.5. The script's SHA-256 stayed identical. The second run printed its normal PASS line, then exited 1 with `ModuleNotFoundError`. This models removal of a standard library dependency. A file comparison or a search for PASS would miss it.

## What needs approval

[U] The maintainer would have to approve skipping a new execution of **row 47 only** on a matching `--resume`. Keep every first run, every other design command, both inventory checks, full coverage verification and browser policy intact. A repeat would lose a fresh chance to catch intermittent scheduler, timeout and local server failures.

I would restrict a trial to one trusted checkout and release, starting from a complete, unskipped row 47 pass. Require the same command, working directory, gate and audit scripts, both browser shell scripts and `scripts/plugin-tests.py`. Include the wireframe-review script listing, day fixture, browser inventory and absence of conflicting results inside the checkout. Compare file names, modes and bytes. Reject missing inputs, unexpected links and unreviewed changes. Row 47 runs at the repository root outside the per-skill execution trace. Reusing a skill row would also require proving test coverage without a new trace.

The stub test reads HEAD to check provenance against the revision it just recorded. Require a clean descendant and functioning Git on each attempt. Keep the original pass revision visible. Recheck any changed revision dependence before allowing a hit.

Compare resolved tools and versions including Bash, Git, Node, Python, curl and shell utilities, OS, execution settings and temporary-directory permissions. Rerun on any uncertainty, skip, failure, interruption or change during verification. Before reducing frequency, compare proposed hits with fresh executions, including the two faults above. Measure elapsed time with lookup costs and record any disagreement.
