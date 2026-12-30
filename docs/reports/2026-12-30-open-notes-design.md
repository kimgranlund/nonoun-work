# Design and brand design notes, 30 December 2026

At `18815c632`, 82 notes met the selection rule. Verdict totals were still true (19), gone (33), a choice (19), cannot tell (11).

Each note belongs to the first plugin or repository path recognized below. SDLC includes its former name. Line numbers refer to `docs/work/NOTES.md` at that commit. Code locations refer to the same snapshot. A path beginning with a skill name is relative to plugins/design/skills or plugins/brand-design/skills. Other paths start at the repository root.

```bash
python3 - <<'PY'
import re
count = 0
for line in open('docs/work/NOTES.md'):
    if re.match('^- (fix-now|decide):', line):
        ref = re.search(r'plugins/[\w-]+|(?<![\w/])(?:scripts|docs|\.github)/', line)
        name = ref[0] if ref else ''
        group = 'sdlc' if name in ('plugins/sdlc','plugins/sdlc-lite') else 'design' if name in ('plugins/design','plugins/brand-design') else 'rest'
        count += group == 'design'
print(count)
PY
```

## Suggested tickets in order of user impact

| Line | Goal | Files |
|---:|---|---|
| 2023 | Report a contradiction on any named surface and reject identical opposing examples. | authoring-voice/scripts/author.mjs |
| 2021 | Check replacement advice against accessible wording before suggesting it. | authoring-voice/scripts/voice.mjs, authoring-voice/scripts/author.mjs |
| 2269 | Apply the same gutter rounding in the two reports. | ui-geometry/scripts/derive.mjs |
| 2573 | Explain the sentence exception where users choose the method. | explore-variants/SKILL.md |
| 514 | Pin the documented preset so readers can reproduce the grid. | ui-showcase-bento/sources/ui-geometry.json |
| 2022 | Distinguish safety warnings from ordinary prose when recommending contractions. | authoring-voice/scripts/voice.mjs, authoring-voice/references/check.md |
| 2574 | Specify where the decision record goes for published pictures. | explore-variants/references/short.md |
| 2396 | Distinguish illustrative neighbours from accepted production artwork. | ui-iconographer/references/examples/catalogue.json |
| 2673 | Align the overview with the current response choices and release sections. | plugins/design/AGENTS.md |
| 1840 | Register the guide probe or document its explicit exemption in the inventory. | scripts/check-design-browser.sh, scripts/test-design-browser.sh, plugins/design/AGENTS.md |

## Findings

| Line | Note | Verdict | Evidence or open question |
|---:|---|---|---|
| 2023 | Conflicting examples pass voice validation | still true | Voice probe returned [] despite identical examples and a ban on one surface. |
| 2021 | Voice guidance can recommend an inaccessible replacement | still true | Voice probe printed write "click" for press in a warning. |
| 2269 | Ladder gutter differs between container and grid reports | still true | Ran `node plugins/design/skills/ui-geometry/scripts/derive.mjs --n 14 --preset ladder --containers` and replaced --containers with --json. Page gave 12px. layout.grid.g gave 11.25px. |
| 2573 | Variant rule omits the short wording exception | still true | explore-variants/SKILL.md:199 forbids wording alone. references/short.md:11 allows it for a sentence. |
| 514 | Bento source command no longer selects the documented preset | still true | ui-showcase-bento/sources/ui-geometry.json:25 and 31 promise standard but omit the flag. ui-geometry/references/equations.md:590 names affine as default. |
| 2022 | The contraction checker flags warning text | still true | Voice probe printed use the contraction for Do not. |
| 2574 | Published pictures lack a clear handover destination | still true | explore-variants/references/short.md:42 says beside the picture without a local fallback for a URL. |
| 2396 | Example notes imply acceptance without explaining provenance | still true | ui-iconographer/references/examples/catalogue.json:24–25 call the drawings accepted. Line 35 credits them as examples made here. |
| 2673 | Digest overview omits the third response and new release details | still true | plugins/design/AGENTS.md:26 names two responses. ship-digest/SKILL.md:82–84 describes three and the additional details. |
| 1840 | Guide probe has no automatic browser inventory entry | still true | plugins/design/AGENTS.md:118 documents guide-probe.mjs. `grep -c guide-probe scripts/check-design-browser.sh` printed 0. |
| 2414 | Specimen captions omit drawing limits | still true | ui-iconographer/scripts/type-specimen.mjs:85 includes the ID and height without the selected drawing range. |
| 2378 | Bowl comparison lacks a reference curve | still true | ui-iconographer/references/drawing.md:73 refers to the expected bowl without defining it. |
| 2575 | Overlapping structure and plan questions lack a tie-break | still true | explore-variants/SKILL.md:49–50 lists both with no ordering rule. |
| 1975 | Dynamic peer imports escape literal path inspection | still true | ui-design-system/scripts/style-proof.mjs:13 and 70 resolve two argument directories. From the repository root, `grep -n "await import" plugins/design/skills/ui-design-system/scripts/style-proof.mjs` printed resolve(contracts, …) and resolve(frameworks, …). |
| 2599 | Plugin descriptions omit SVG figure authoring | still true | plugins/design/.claude-plugin/plugin.json:4 lists topics without SVG figures. |
| 952 | Evidence gap example has an expired review date | still true | brand-rubrics/references/rubric-visual-identity.md:143 still gives August 14, 2026. |
| 2197 | Radio citation lacks a source line anchor | still true | ui-anatomy/references/element.md:62 links the complete Chromium source file. |
| 2198 | Double combobox mistake has no paired HTML example | still true | ui-anatomy/references/mistakes.md:49 gives prose only. |
| 2398 | Placement controls hide the font warning instead of moving it | still true | ui-iconographer/scripts/check-type-specimen.mjs:111 and 122 set display:none. |
| 91 | Test command treated a directory as a file | gone | ui-interaction-dev/SKILL.md:69 and ui-showcase-bento/SKILL.md:64 now use node --test. |
| 476 | Mixed corners guidance lost a measurement reminder | a choice | ui-geometry/SKILL.md:69 keeps the constraint. Decide whether to repeat measurement advice. |
| 477 | Geometry divergence needed recording | gone | plugins/design/AGENTS.md:11 records T-1017. |
| 508 | Small type examples disagreed with the token kit | gone | ui-geometry/references/equations.md:590 names the new fit and 651–653 give 14, 16 and 20. |
| 510 | Affine page gutter disagreed with grid | gone | ui-geometry/scripts/derive.mjs:822 uses the preset gutter. The container report gave 10px at 14. |
| 511 | Control and surface gaps lacked source lines | gone | ui-geometry/scripts/derive.mjs:152 distinguishes both lengths. |
| 643 | Stack description had inconsistent skill typography | gone | make-brand-stack/SKILL.md:4 now backticks the corpus skill. |
| 662 | Brand maintenance omitted discovery restrictions | gone | plugins/brand-design/AGENTS.md:32 records invocation policy. |
| 663 | Maker references left hidden skills hard to find | gone | plugins/brand-design/AGENTS.md:32 documents explicit file routes. |
| 759 | Corner example ignored the lower radius bound | gone | ui-geometry/references/equations.md:205 replaces the old comparison. |
| 779 | Incomplete verification remained current after adding entries | gone | plugins/brand-design/scripts/guidelines_ledger.py:296 applies covers_rule after filtering. |
| 780 | Calibration replay required stamped executables | gone | make-brand-guidelines/assets/calibration/replay.py:35 falls back to plugin scripts. |
| 960 | Recognition test divergence needed recording | gone | plugins/brand-design/AGENTS.md:38 records T-1109. |
| 1196 | Browser stub suite had no gate | gone | scripts/check-design.sh:97 registers the repository job. |
| 1589 | Shadow read could precede component creation | gone | ui-frameworks/scripts/verify-kit.py:391 now checks rendered content before reading. Timing on real engines remains unverified. |
| 1590 | Manifest validation expected all targets in single-target kits | gone | ui-frameworks/scripts/manifests.mjs:80 reads kit.json and 133 checks target availability. With the skill scripts and references beside a fresh React kit, `node scripts/manifests.mjs --check` reported 60 matching manifests. |
| 1620 | Conveners lacked a minimum report count | gone | plugins/brand-design/agents/design-convener.md:86 requires two valid reports. |
| 1621 | Calibration used an obsolete local matcher | gone | check-brand-council/assets/calibration/check-muse.py:4 delegates to the shared matcher. |
| 1637 | Advertising example claimed identical headlines | gone | brand-advertising-facts/references/canonical-tests.md:51 distinguishes pair C. |
| 1715 | Worksheet tests lacked lone carriage returns | gone | fill-worksheet/scripts/check.mjs:757 includes lone CR. |
| 1716 | Equivalent name substitution stayed green | a choice | The original mutation preserves caret math. Decide whether to retain this control. |
| 1735 | Punctuation change lacked a recorded version | gone | brand-corpus/references/stamping.md:72 now contains the colon in the committed file. |
| 1736 | Older stamps lack hashes to establish ownership | a choice | plugins/brand-design/scripts/brand_stamp.py:728. Choose a migration policy for unverifiable edits. |
| 1751 | Bundled corpus can differ from the open project | a choice | Decide whether to retain the binding warning for intentionally shared corpora. |
| 1772 | Undeclared responses lose implicit change credit | a choice | Decide whether the matcher should infer a move from unchanged wording. |
| 1814 | Chair has access to identity mappings | a choice | Choose the point at which the chair may consult ownership data. |
| 1819 | Roster contract omitted host selection | gone | council-rules/references/roster-file-contract.md:128 documents --hosts. |
| 1821 | Equivalent roster guards differ only in diagnostic | a choice | Decide whether to preserve the earlier error for specificity. |
| 1822 | Duplicate missing-file guard has equivalent behavior | a choice | Choose whether to consolidate errors in the loader. |
| 1848 | Probe engine coverage unverified | cannot tell | Need Firefox and WebKit runs on the current probe. |
| 1860 | Maintenance gave inconsistent script counts | gone | plugins/design/AGENTS.md:82 describes the gate without the obsolete count. |
| 1909 | Mirrored controls disagreed about visibility | gone | explore-variants/assets/feedback.js:443 applies a shared visibility rule to all copies. |
| 1992 | Short rubric lacks a separate release verdict | a choice | Decide whether blocker guidance suffices for the shorter report. |
| 1995 | Orientation contradicted the short resolution ladder | gone | check-brand-orientation/SKILL.md:25 now restates it briefly. |
| 1999 | Real digest day is optional in browser runs | a choice | plugins/design/AGENTS.md:112 separates automatic Node coverage from browser input. Decide whether to require both. |
| 2079 | Reviewer inherits the calling model | a choice | plugins/design/agents/design-reviewer.md front matter. Decide whether inheritance is desirable. |
| 2080 | Reviewer launch and plugin variable expansion unverified | cannot tell | Requires a live agent host with the plugin installed. |
| 2196 | Native radio keyboard handling was sourced for one engine | cannot tell | Need real Firefox and WebKit keyboard observations. |
| 2245 | Legacy table summary might supply the accessible name | cannot tell | Requires accessibility tree inspection in the target engines. |
| 2248 | Fully covered rules sit below the comparison table | a choice | ui-anatomy/references/page-check.md:92. Decide whether each deserves a row. |
| 2301 | Anatomy record check lacked protection | gone | AGENTS.md:93 includes the glob **/check*.mjs. |
| 2315 | Release note omits individual component states | a choice | plugins/design/CHANGELOG.md:76 describes structure at component level. Decide whether to enumerate states. |
| 2377 | One drawing decision spans multiple size reviews | a choice | ui-iconographer/references/family.template.json:88 and 106. Choose per-size or per-drawing decisions. |
| 2397 | Later specimen rows may lose the font warning | cannot tell | Need a browser scroll through all seven rows. |
| 2406 | Panel chains accepted shifted measures | gone | ui-geometry/scripts/panel-layout.mjs:69 checks each start against the preceding end. |
| 2408 | Slider zero marks lacked a length record | gone | ui-geometry/references/examples/panel-layouts.html:231 defines p3 and 86 uses it. |
| 2421 | Broken paste still suggested applying answers | gone | fill-worksheet/scripts/reconcile.mjs:149 now requests another copy. |
| 2434 | Review instructions conflicted with excluding bad options | gone | explore-variants/references/review.md:14 explicitly covers completed work. |
| 2437 | Seven reader remarks are absent from the guide | cannot tell | Need the original reader report to compare each remark. |
| 2438 | Slider examples sample distinct states | a choice | explore-variants/references/handover.md:49 lists extrema and changes. Decide whether every intermediate value matters. |
| 2483 | A named form control may hide the replacement method | cannot tell | Need the rendered worksheet and frame load events in a real browser. |
| 2484 | Template checks missed resource references | gone | fill-worksheet/references/places.md:20–24 lists checked forms and limitations. scripts/build.mjs:35 covers image sets. |
| 2485 | Existing worksheets may shift after keyboard focus | cannot tell | Need matched viewport and browser scroll measurements. |
| 2501 | Sampling can miss a narrow responsive failure | cannot tell | Need a real browser sweep with intermediate widths on the stated fixture. |
| 2565 | Symlink invocation silently skipped neighbour validation | gone | ui-geometry/scripts/neighbours.mjs:198 resolves the real entry path. |
| 2572 | Review shows both sides even if one seems wrong | a choice | explore-variants/references/review.md:14. Decide whether past work should always remain visible. |
| 2598 | Dangling output links could redirect a render | gone | svg-figure-authoring/scripts/figure.mjs:59 uses exclusive creation. |
| 2600 | Unknown allowance keys are reported as findings | a choice | svg-figure-authoring/scripts/rules.mjs:94. Decide whether malformed exceptions should prevent output. |
| 2613 | Nonfinite rounding increments passed validation | gone | ui-geometry/scripts/rule.mjs:68 now requires a finite number. |
| 2633 | WebKit worker networking may bypass the page check | cannot tell | Need WebKit and a local request counter. |
| 2670 | Unreadable verification text cannot reliably determine a failure | a choice | ship-digest/scripts/build.mjs:97 labels a null check unrecorded. Choose whether to flag ambiguity separately. |
| 2671 | Older renderers may reject new digest fields | cannot tell | Need the exact older renderer paired with newer collector JSON. Current schema accepts not_tested at line 74. |
| 2672 | Outstanding learnings depend on the collected window | a choice | Decide whether the collector should expand the date range for unresolved work. |

## Reproduction

Voice probes use in-memory rules. The combined card covers two surfaces and only the warning surface bans “press”.

```bash
node --input-type=module <<'JS'
import { checkText } from './plugins/brand-design/skills/authoring-voice/scripts/voice.mjs'
import { testManifest } from './plugins/brand-design/skills/authoring-voice/scripts/author.mjs'
const m = { surfaces:{warning:{},label:{}}, terms:[], inferred:[], examples:[], casing:{},
  contractions:{warning:'use'}, banned:[{surfaces:['warning'],phrase:'press',instead:'click'}],
  rules:[{id:'one',surfaces:['warning','label'],check:{by:'reader'},do:['press'],dont:['press']}] }
console.log(checkText(m,'warning','Do not press').map(x=>x.say))
console.log(testManifest(m).faults)
JS
```
