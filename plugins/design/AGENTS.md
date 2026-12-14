# Design maintenance

Read [repository guidance](../../AGENTS.md) first. This plugin ships design skills for Claude Code and Codex, and designer agents for Claude Code only. It has no hooks, MCP services, model mapping, or SDLC dependency.

## Skills

| Skill | Owns |
|---|---|
| `ui-colors` | HCT source palettes, ramps, Primes and balanced color sets, and a full light/dark color system (APCA-placed ramps, roles including a pressed solid, presets). Synced from the MacBook copy at `e9ff385`; differs from source: `familyAnchors`, role names checked (exit 2), the bright-hue verdict taken once from the light mode, `scripts/families.mjs` (with `--from-p3`), the anchors' `p3` option and the P3 usage report (`p3Usage`, `WARNING effectively sRGB`) (T-0889), the `hoverMin` key (T-0884), the "text looks brown" request (T-0886), the bundled Radix data and `compare: "radix"` (T-0885), a step-9 pin that fails a contrast mode's floor moving the least visible distance with `anchorReport.solidMove` (T-0890), the named-color reference `scripts/named.mjs` with the bundled CSS Color 4 data `scripts/system/named-colors.json`, `scripts/system/hct.js` and the DTCG value shape moved to `scripts/system/dtcg.js` (T-0892), `settings.pageTint` re-basing the accent ramps on an anchored page (`rebaseOnPage`) with the tone-gap `WARNING` (T-0893), `dim` keeping its own tone under `pageTint` (T-0894), `manifest.json › steps` and `pairings` from `families.mjs` (T-0896), light alpha steps solved over white (T-0986), `--colors-<family>-on-solid` in each family's `.css`, `.json` and `.dtcg.json` from `families.mjs` (T-1027), with their checks (keep them on the next sync) |
| `ui-geometry` | UI geometry as lines in one font size (a multiple of one unit, or exact lines with nothing rounded) across four tiers, measured archetypes with dials, and fitting an existing project to the nearest system and archetype. Synced from the MacBook copy at `ec93828`; differs from source: lines, exact presets, the `affine` default, `--lines`, `--whole` and `--emit`, the `--density` note under a one-line inset (T-0887), the unknown `--preset` error (T-0888), the plain `node --test` command (T-0982), `text-box: trim-both cap alphabetic` and the rendered cap-band check in section 13 of `references/equations.md` and in `references/showcase.md` (T-1016), the nested-corner floor, r_child = 0 at inset 0 else clamp(R/2, max(R − inset, inset), R), in `inward` of `scripts/derive.mjs` with its identity test, the affine `r_s` source line n − 9, and the inward rule in section 5 of `references/equations.md` and in `SKILL.md` (T-1017), the focus ring's px floor, w = max(focus.minWidth, ½q) with minWidth 2px in every preset and w and o whole px under crisp (half up), in `crisp` of `scripts/derive.mjs` with its "focus ring meets its px floor" test, the ring rows of `--emit css` as `round(max(2px, line), 1px)` (`ringEmit`) with their test, in axiom 7 and the `w, o` row of `SKILL.md`, and in section 10 of `references/equations.md` with its row for a control with no inline padding (T-1018), `--emit css --scope F [--scope-selector <sel>]` (`scopeCss` in `scripts/derive.mjs`: `@property --F` as a `<length>`, `--F: 1em` and every line in `var(--F)` on the scope selector) with its negative-control test, in the 'What a kit reads' paragraph of `references/equations.md` and the emit row of `SKILL.md` (T-1019), the inset elevation series for recesses (`elevation.inset` in `PRESETS.standard`: L_i 2 layers, budget B_i 0.12 light and 0.30 dark, levels pressed 1, recessed 2 and display 3; `--elevation inset-<level>` and `--elevation inset` in `scripts/derive.mjs`) with its "inset elevation" test and negative control, the Inset series part of section 9 of `references/equations.md`, the `inset-elevation` concept in `references/terms.json`, and axiom 8, the `L_i, B_i` row and the elevation identity of `SKILL.md`, with the shorter wording of axiom 4, procedure step 3, the fitting paragraph and the observe and dimensions file lines that made room for them (T-1020) (keep them on the next sync); `agents/openai.yaml` is repo-only |
| `ui-materials` | Painting UI parts in any material (flat, physical, frosted glass, glass, outline or a mix) from layer, relief and face, and components that render in all of them. Synced from the MacBook copy at `59d4f4b`; differs from source: forced-colour marks, T-1022 (`references/line-and-mono.md` rule and `construction.md` checklist line for marks drawn as a background, gradient, mask, image or clip-path, and the `forcedMarks` check with its fixtures in `scripts/check.mjs`; keep it on the next sync); bevel on a border, T-1023 (`SKILL.md` box invariant: a border width is the same in every material and only its colour changes; the border bevel form in `references/lighting.md`, the reworded border lines in `lighting.md` and `references/fills.md`, the `construction.md` checklist line, and the `boxes` check with its controls in `scripts/check.mjs`; keep it on the next sync); nested presets, T-1024 (`references/composition.md` 'Nesting presets' paragraph with the `@scope` form before the toggle chain, and the `construction.md` checklist line for a part in a preset region nested in another; keep it on the next sync); inset series, T-1025 (`references/lighting.md` recessed, pressed, display, etched and hole shadows written from ui-geometry's inset series with only the rings and lips as fixed lines (named exemptions: the lamp glow and the etch edge), `references/paint.json` recess roles per layer at ui-geometry's alpha with `pressed-1` and `display-1` retired, the recess alphas in `scripts/request.mjs`, the `SKILL.md` no-lengths rule, and the `insetLengths` check with its controls in `scripts/check.mjs`; keep it on the next sync) |
| `ui-content` | Printing values and labels so they read and line up: tabular figures, true minus, units, fixed value widths, time formats, terse labels. Synced from the MacBook copy at `f0bf8a6` |
| `ui-interaction-dev` | UI interactions that work for every input: drag and drop, keyboard alternatives, live regions, focus, target sizes, dialogs and popups, from a rule spec with tests. Synced from the MacBook copy at `ba2f4c4`; differs from source: the test command written as plain `node --test`, because Node 24 rejects a directory argument (T-0982) (keep it on the next sync) |
| `ui-frameworks` | Creating a UI kit in a project: light-DOM custom elements (or React) with plain CSS recipes over the WAI-ARIA APG patterns, tokens from ui-colors, ui-geometry and ui-materials. Synced from the MacBook copy at `97eee29`; differs from source: sibling lookup, T-0862 (`scripts/siblings.mjs` tries `SKILLS_DIR`, then the plugin's `skills/`, then `~/.claude/skills`; keep it on the next sync) |
| `explore-variants` | One published page of answers that differ in kind to one open question (a UI layout, an architecture, a strategy, a creative direction, a review of what was built), each shown as the thing itself under a shared fixture and stress, with a comparison, a recommendation and per-variant feedback; `references/` holds one recipe per subject. Formerly `ui-explore-variants`. Synced from the MacBook copy at `8ab4c62`; differs from source: the `description` shortened to 1024 characters or fewer for claude.ai (T-0891), and the Compare fix of issue #110 (copied controls redraw the cards, Close as an X icon, a shared Notes field under each stage; T-0951), which the MacBook source holds uncommitted; and the fixes of issues #113 to #116 (every later-round variant reads every shared control or names it in `data-fb-ignores`, with `check.mjs --page`, T-0968; a base-size stress driven through the system root with text size measured, T-0969; prototype CSS scoped to its variant and an in-page as-built check on `data-fb-system` and `data-fb-built`, T-0970; a page up to 1280px wide with prose at 66ch and a template-width case in `check.mjs`, T-0967); keep both on the next sync |
| `ui-showcase-bento` | Bento showcases: a fixed canvas of labelled groups and specimens packed to fit, from UI skills, frameworks or brands, with an in-page checker. Imported from the MacBook copy at `f3fbd78`; differs from source: the test command written as plain `node --test`, because Node 24 rejects a directory argument (T-0982) (keep it on the next sync) |
| `ui-kit-inspector` | Jigs: live panels that tune a UI system's constants and export a change set; `examples/inspector-panel/` holds the former `inspector-panels` skill |
| `component-variants` | Interactive comparison pages for component implementation alternatives |
| `wireframe-review` | Interactive wireframes with alternatives, annotations and JSON feedback |
| `design-crit` | Four-reviewer critique of interfaces, workflows and wireframes |
| `fill-worksheet` | One self-contained worksheet page, built by `scripts/build.mjs` from a spec the project exports, where a reader approves, edits or writes many small values (facts from sourced candidates, short copy from up to three drafts) with dictionaries, autocomplete and rules checked live, and copies back one feedback JSON; rounds rebuild with only the open fields. Its feedback module is adapted from `explore-variants/assets/` and kept as a separate copy |
| `make-figma-agent-connector` | Claude Code only: brings up the local figma-bridge and its Figma connector values |

## Agents

Claude Code only: Claude Code finds them in `agents/` and names them `design:<name>`; Codex has no design agents. Each is a design director formed by one designer's principles, method and context: it sets direction, makes and reviews visual artifacts (websites, documents, reports, dashboards, decks, interfaces, demos) and critiques work through that designer's thinking. Imported unchanged from the MacBook share (`~/.claude/agents/`, files dated 2026-11-23, `massimo-vignelli` 2026-11-24); keep them identical to the source on the next sync. Their `model: opus` line is a user decision.

| Agent | Use when the user wants work directed through |
|---|---|
| `dieter-rams` | Dieter Rams |
| `ive-newson` | Jony Ive and Marc Newson |
| `jan-tschichold` | Jan Tschichold |
| `john-maeda` | John Maeda |
| `karl-gerstner` | Karl Gerstner |
| `le-corbusier` | Le Corbusier |
| `massimo-vignelli` | Massimo Vignelli |
| `max-bill` | Max Bill |
| `muller-brockmann` | Josef Müller-Brockmann |
| `muriel-cooper` | Muriel Cooper |
| `naoto-fukasawa` | Naoto Fukasawa |
| `wim-crouwel` | Wim Crouwel |

Data-visualization directors, the same shape for charts, data stories, dashboards and interactive visualizations, each naming the other four as its crew. Imported unchanged from the MacBook share (`Downloads/dataviz-director-agents/.claude/agents/`, files dated 2026-11-25); their generator (`tools/design-agents/`) stays on the share. They read the `dataviz` and `artifact-design` skills when the host has them.

| Agent | Use when the user wants data work directed through |
|---|---|
| `amanda-cox` | Amanda Cox: storytelling and annotation |
| `edward-tufte` | Edward Tufte: evidence and integrity |
| `jacques-bertin` | Jacques Bertin: encoding theory |
| `mike-bostock` | Mike Bostock: building for the web |
| `tamara-munzner` | Tamara Munzner: task analysis and interaction |

## Rules

- Skills reach each other by relative paths inside `skills/`, so the plugin ships them together. `component-variants`, `wireframe-review` (`scripts/generate-geometry.mjs`) and the inspector panel read `ui-geometry/scripts/derive.mjs`; moving a skill breaks them.
- A skill in another plugin is named, never linked: write `dev-tools:closed-loop-run` and the page inside it, not a `../` path that leaves this plugin.
- `component-variants` (`assets/kit/`) and `wireframe-review` (`scripts/kit.mjs`) ship their own trimmed kits and have no lock.
- Keep `make-figma-agent-connector` script paths under `${CLAUDE_PLUGIN_ROOT}`, never a user-level skills folder.
- Dated evidence trees (`resources/reports/`) stay out of the plugin; record new evidence in `docs/reports/`.
- Model, effort and permission lines in the skills are user decisions; keep them as they are.

## Checks

From the repository root: `python3 scripts/check-packaging.py` (catalogs, manifests, skill names and sizes, cross-skill links). Inside `skills/ui-colors`: `node scripts/check.mjs`. Inside `skills/ui-geometry`: `node --test`. Inside `skills/ui-materials` and `skills/ui-content`: `node scripts/check.mjs`. Inside `skills/ui-interaction-dev` and `skills/ui-showcase-bento`: `node --test`. Inside `skills/ui-frameworks`: `node scripts/manifests.mjs --check` and `node scripts/lint-recipes.mjs`. Inside `skills/wireframe-review`: `node scripts/generate-geometry.mjs --check` and `node scripts/selftest.mjs`. Inside `skills/ui-kit-inspector/examples/inspector-panel`: `npm test` (Node 24 or later).

The two browser checks need Playwright, which the repository does not track. Make a throwaway project outside the repository (`mkdir <scratch> && cd <scratch> && npm init -y && npm i playwright && npx playwright install chromium webkit`; this needs the network). Inside `skills/explore-variants`: `node scripts/check.mjs <scratch>` (Chromium and WebKit; pass `chromium` as a second argument for one engine). Inside `skills/ui-kit-inspector/examples/inspector-panel`: serve the folder (`python3 -m http.server 8000`), then `PLAYWRIGHT_MODULE=<scratch>/node_modules/playwright-core/index.mjs node examples/test.mjs http://localhost:8000/examples/demo.html <scratch>/out`.

A third browser check uses the same scratch project: inside `skills/fill-worksheet`, `node scripts/check.mjs <scratch>` (Chromium and WebKit; it also builds the demo spec and checks the build's refusals in Node).

Run `git diff --check` for doc edits.
