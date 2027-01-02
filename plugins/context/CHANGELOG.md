# Changelog

The context plugin (formerly Progressive Context), newest first. Releases before 0.2.0 are recorded only in git history.

## [Unreleased]

## [0.20.0] - 2027-01-02

Released in marketplace 1.0.103.

### Changed

- Agent contract commands now explain how to upgrade when Node.js is too old. (T-1652)

### Fixed

- Cross-repo review now reports missing files and trees without downloading them, even with Git 2.34. (T-1640)
- Session discovery reads timestamps consistently across Python versions. Separate the date and time with T or a space. (T-1653)
- icm-architect checks for naming conflicts before approval and verifies links before removing originals. (T-1657)
- Council authors can start with a flat roster and see what a seat may read on its first pass and retry. (T-1658)
- Corpus-kit explains how to verify a first export and preview an upgrade without changing files. (T-1663)
- Generative systems now shows how to report a missing source value and hold the affected letter. (T-1664)
- The public front door guide links directly to the npm documentation for package pages and publishing. (T-1673)
- System Atlas shows which rules a hook blocks and which remain unenforced, with a matrix that builds as documented. (T-1681)
- The offline classifier walkthrough shows how to check disputed answers before changing a target and count variants separately. (T-1682)
- The classify-and-resolve walkthrough shows how to leave an unmatched message with a person and out of evaluation cases. (T-1683)
- The agent-contracts walkthrough shows which shop agent may refund, the inclusive limit and when to stop for a manager. (T-1687)
- Context Fog-of-War shows how to identify a missing rule file and check conflicting guidance without assuming why the omission happened. (T-1688)
- Follow both names and outdated rules to their sources with working review commands and the right vocabulary file. (T-1733)

## [0.19.1] - 2026-12-31

Released in marketplace 1.0.101.

### Changed

- Cross-repository review limits search patterns and controls to 800 characters each so Python versions agree on deeply nested groups. (T-1596)

### Fixed

- Pipeline and suite checks now require YYYY-MM-DD on newer Python too. Session discovery reads the same timestamps on both versions. (T-1607)

## [0.19.0] - 2026-12-31

Released in marketplace 1.0.100.

### Added

- The new skill `cross-repo-review` compares two or more repositories on one topic: the same questions for each, sources checked at a fixed commit, and advice with its cost. (T-1558)

### Changed

- New context-system requirement templates use MUST. Existing projects keep the word in their own rules.json. (T-1582)

### Fixed

- The unclassified report and question compiler refuse to overwrite any input, even through a symbolic or hard link. (T-1521)

## [0.18.1] - 2026-12-29

Released in marketplace 1.0.98.

### Fixed

- Route trials flag questions that reveal a one-word answer. The skill now names checks for stale wording and rule enforcement (T-1471).

## [0.18.0] - 2026-12-29

Released in marketplace 1.0.97.

### Added

- Compare a shortened guide with its source and find rules that may have been lost or moved (T-1411).

### Fixed

- The guide comparison shows words dropped from otherwise matching rules and accepts reordered wording (T-1446).

## [0.15.0] - 2026-12-21

Released in marketplace 1.0.84.

### Added

- `agent-contracts` can answer which style rule a component uses, or which components a design token reaches. The lookup is read-only and refuses stale records, unclear questions and claims that something shipped without proof (#639).

### Fixed

- `context-system`: the link check no longer reports false stale paths after an installer adds agents to a repository. `check_links.py` leaves out files Git ignores, in every rule, `--routes` and `--fragments`, and its last line says how many. A hand-written agent beside them and a tracked generated file are still checked; outside Git nothing changes (T-1265, #627).

## [0.14.0] - 2026-12-21

Released in marketplace 1.0.83.

### Added

- `agent-contracts`: check a release's pinned files, versions and capabilities, and the evidence for each target, in an optional conformance profile (#616).
- `agent-contracts`: design, check and resolve the manifests and registries an agent reads at run time, with a validator and a worked example (#613).

## [0.13.0] - 2026-12-21

### Fixed

- `decision-questions` growth guide asks for a promotion run the evaluator can pass: run the `min_coverage` gate with `--split all` for its dev calibration, and require the holdout-only run (`--split holdout`, whose gate fails for lack of calibration) to clear the threshold too; the example gate and `role_evidence` are built as a suite and checked by a test (T-1241; #576).

## [0.12.0] - 2026-12-20

### Fixed

- Four guidance paths now rest on evidence the reader can check: `generative-systems` points to `context-system`'s evidence and capability-contract guides instead of a retired skill and qualifies reuse per host; `icm-architect` checks a disagreeing index and card against the source at a named revision, repairs only the wrong one and marks unverifiable claims stale; `council-system` defines the isolated retry that keeps a seat blind and what the verdict says when isolation is unproven; `corpus-kit` adds a consumer visibility check (verify, checklist K5.6 and a three-marker selftest) that fails on exposed private material or a dangling public citation (T-1216; #476, #477, #478, #479).
- `system-atlas`: `atlas_build.py` takes an optional six-cell `capabilities` list and prints it in the inventory section with ids, tags and both evidence paths, adds the seven-tag key once whenever a tag appears (a tagged diagram alone included), and refuses a malformed row; `atlas_check.py` fails a page that misses a root token `DESIGN.md` declares, sets `--corner` to anything but `superellipse(1.8)`, or uses a `var()` name the page never declares (T-1215; #474, #475).
- `evaluation-system`: `run_suite.py` fails a gate when a direction its cases represent has no answers, naming that direction, and when `min_coverage` is set but the run has no dev calibration, so a run the validator rejects as `uncalibrated-gate` no longer passes; a direction with no cases is still skipped, and a holdout-only run cannot pass a `min_coverage` gate (T-1214; #469, #470).
- `decision-questions` `validate_questions.py` qualifies a `suggester` or `voter` only on owner-only gates with matching `role_evidence` (a holdout result at the decision's band or margin to suggest, a favorable hard-case comparison to vote), tells incompatible from unverified evidence, and rejects a promoted set whose decisions read nothing. Promoted sets must add `role_evidence` (T-1213; #473).
- `classify-and-resolve` `validate_pipeline.py` checks each resolver's `accepts` against the active classes and every route, the unclassified fallback included (`unknown-class`, `class-not-accepted`), and counts a passed gate only for the one class its `slice` names (`gate-scope`), so a gate on another class, on `all` or with no slice no longer permits a promotion (T-1213; #471, #472).
- `context-fog-of-war`: `scripts/generated_reads.py` measures and flags only a ledger whose `readsComplete` is the literal `true`; any other value gives a gap, no detour finding and null `not-measurable` totals on either side of a comparison. `scripts/delivery.py` ties a `head`, `tail`, `cut` or `sed -n` bound to the source its reader names, so a comment or a bounded read of another file no longer fails a complete read, `tail -n` counts as a bound, and a bound it cannot attribute is a coverage gap with state `unknown` (T-1212; #467, #468).
- `context-system`: strict checks accept only usable evidence. `check_links.py --routes` ignores links inside backtick or tilde fences, inline code and HTML comments, on one line or several, and keeps a live link beside them; `refresh_inventory.py` escapes Markdown syntax in labels and percent-encodes each path segment, and the link, route, fragment and unreferenced-file checks cut fragment and query first and decode the path once, so an inventory with raw special characters reads as stale until refreshed; `--fragments` takes only a file, not a directory, as a page's runtime check, and its note says to run that check separately (T-1211; #464, #465, #466).

## [0.11.0] - 2026-12-19

### Added

- `context-system` adds `scripts/refresh_inventory.py INDEX [--check]`: it rewrites only the delimited generated block of an opted-in index from its declared source glob, keeps authored text and line endings byte for byte, reports a stale block without writing, and refuses authored, undeclared or malformed indexes (T-1123; #266).
- `system-atlas` adds `references/capability-maturity.md`: record maturity (planned, experimental, implemented, shipped, retired) apart from execution evidence, tag each capability with a monochrome-safe text label carried by stable id through inventory, diagram and findings, and keep only the strongest supported claim when release proof is missing (T-1104; #269).
- `context-fog-of-war` adds `scripts/generated_reads.py` and `references/generated-reads.md`: classify each read artifact (editable source, generated derivative, distribution artifact, fixture, opaque payload, historical reference) apart from the reason for reading it, flag a detour through a generated bundle only when the task and trace justify it, count returned bytes before the first source event, and abstain on ambiguous intent or missing telemetry (T-1103; #268).
- `context-system` `entry-files.md` adds a lean repository profile (folder contracts only where a reader needs them, no implicit migration) with authored and generated index roles, a synthetic `fixtures/lean-repo` tree and `tests/test_lean_profile.py`; `icm-architect` points to it (T-1102; #265, #266).
- `context-system` `check_links.py --fragments` checks local Markdown and HTML fragment links (GitHub-style heading slugs, explicit HTML ids, duplicate ids), drops query strings before path resolution, and marks dynamic targets unverified instead of running scripts, with `tests/test_check_fragments.py` (T-1101; #267).
- `context-system` `check_links.py --routes [ENTRY]` checks every declared guidance file is reachable from the canonical entry by full path, ends on cycles and reports detached ones, with `tests/test_check_routes.py` (T-1100; #264).

### Fixed

- `system-atlas`: the capability-maturity example's removed-evidence row cites only evidence its inventory lists (T-1141; #341).

Released in marketplace 1.0.59.

## [0.10.7] - 2026-12-17

### Changed

- Every description opens with its trigger and its main NOT neighbour, so context takes 2,947 characters of the skill listing instead of 8,189; `council-system` and `corpus-kit` name their brand-design neighbours near the front (T-1069, T-1077).

## [0.10.6] - 2026-12-17

### Added

- `corpus-kit`: area 3 names an optional controlled-statements lint for a layer of governed statements (requirements, policies, decision questions), carried by `context-system`'s `rules.json`, `vocabulary.json` and `lint_cnl.py`, with a vendored copy as the dependency-closure fallback; review-checklist item K3.4a flags a governed layer with no lint; the Boundaries row names controlled statements (T-1051). Released in marketplace 1.0.52.

## [0.10.5] - 2026-12-12

### Added

- `context-system` and `context-fog-of-war`: the typed folder files `INDEX.md`, `INSTRUCTIONS.md` and `CONTRIBUTING.md` count as guidance next to `CONTEXT.md`; `check_links.py` and the entry-files reference name them (T-0996). Released in marketplace 1.0.38.

## [0.10.4] - 2026-12-10

### Fixed

- `council-system`: the dissent record names the `capped` and `split` verdicts, the enforcement matrix names its "Check that refuses" column, and the roster template is called a filled example (T-0961). Released in marketplace 1.0.33.

## [0.10.3] - 2026-12-10

### Fixed

- This changelog gains its missing 0.9.0 section (T-0958). Released in marketplace 1.0.32.

## [0.10.2] - 2026-12-10

### Added

- Manifests carry `homepage` and `repository` (https://github.com/kimgranlund/nonoun-work) (T-0955). Released in marketplace 1.0.31.

## [0.10.1] - 2026-12-10

### Added

- `context-system`: the public front door reference gains `## Where it renders`, how npmjs.com and GitHub each show a README and package page, each rule linked to its docs page, plus an npm row in its checks (T-0954). Released in marketplace 1.0.30.

## [0.10.0] - 2026-12-10

### Added

- `context-system`: the `public-front-door` reference for what a published repository shows people and agents (README, `llms.txt`, the agent entry, the repo page, release wording) and the checks that keep it true, synced from the MacBook copy; `profile.json` hashes refreshed (T-0953). Released in marketplace 1.0.29. Context 0.9.0 is recorded below.

## [0.9.0] - 2026-12-03

### Added

- New `council-system` skill for authoring a council system: intake, seats, the roster as data, protocols, convergence, dissent, the trust boundary, enforcement, calibration, hosts and workflows, with roster and council templates (T-0912).
- New `corpus-kit` kit-authoring skill for plugins that build, evaluate and export a managed corpus: intake, the corpus model, the kit's jobs, the result home, stamping with provenance, hosts, upgrades and a review checklist (T-0916).
- `context-system`: `entry-files.md` states the Full ICM folder-contract rule once: one root entry, a `CONTEXT.md` per working and hub folder, no nested entry files except plugin roots, and a route row to every `CONTEXT.md`; `icm-architect` cites it (T-0914).

### Changed

- `context-fog-of-war` counts a `CONTEXT.md` folder contract as guidance in its static audit and routing diagnostics, and its skill-internal notes are `CONTEXT.md` files (T-0927, T-0928). Released in marketplace 1.0.23.

## [0.8.1] - 2026-11-27

### Fixed

- `classify-and-resolve`: the skill description is 963 characters, under the 1024 that claude.ai keeps; the tool list it dropped stays in the body (T-0891).

## [0.8.0] - 2026-11-15

### Added

- `context-system` (T-0849): imported from `/Volumes/kimba/.claude/skills/context-system`. One skill for vocabulary, domain modeling, manifests and registries, entry files and routing, fresh-agent route review and controlled statements, merged from `progressive-context`, `context-routing-review`, `knowledge-modeling`, `knowledge-organization-system` and `controlled-natural-language`, all five retired below (T-0850, T-0851). Its tests run with `python3 -B -m unittest discover -s tests`.

### Changed

- `context-system` (T-0854): synced from `/Volumes/kimba/.claude/skills/context-system` (2026-11-15). Fixtures and templates moved from YAML to JSON (`vocabulary.json`, `rules.json`, `decision-question.rules.json`, read through `scripts/datafile.py`), the registry became a profile (`profile.json`, `schemas/profile.schema.json`, `templates/profile.md`), new `check.py`, `check_links.py`, `check_move.py`, `package.py` and `refresh_profile.py` scripts, and the earlier routing references moved to `references/routing/earlier/` with a Claude Code adapter in `references/routing/hosts/`. `decision-questions` now lints with `templates/decision-question.rules.json` and its tests compile `templates/vocabulary.json`; `evaluation-system` names `vocabulary.json`; three spec links point into `earlier/`.
- `context-system` (T-0851) carries two features its source copies lacked: the vocabulary layer's `excludes` field (T-0836: `validate_kos.py` `excludes-neighbor` and `excludes-statement` errors, fixtures, reference text) and the statements layer's decision-question doc type (T-0837: `templates/decision-question.rules.yaml`, fixtures, the patterns section), each with its tests. `decision-questions`, `evaluation-system` and `classify-and-resolve` now point at `context-system` in their scripts' messages, tests and references; `decision-questions` lints with `context-system`'s `lint_cnl.py` and its tests resolve `validate_kos.py` there.

### Removed

- `progressive-context` (T-0850): retired; its routing references and `validate.py` and `replay.py` live on in `context-system` under `references/routing/` and `scripts/`.
- `context-routing-review` (T-0850): retired; fresh-agent route review is `context-system`'s `references/review/`.
- `knowledge-modeling` (T-0850): retired; domain modeling is `context-system`'s `references/modeling/`.
- `knowledge-organization-system` and `controlled-natural-language` (T-0851): retired into `context-system`'s vocabulary and statements layers. Their history is in git under their old paths.

## [0.7.0] - 2026-11-12

### Added

- `decision-questions` (T-0839): designs bounded questions for a decision model (a choice, a score or a yes/no proposition whose answer is branched on) and acts on the answers only as far as evidence allows. It publishes the DecisionModel, Question, OptionDescription, Answer, Decision and QuestionSet spine (`references/model.md`): threshold bands for choices and scores, compare mode with a rival and a margin for propositions, joint labels combined by a named `assemble` validator, a pinned model version, and a checker, suggester, voter role ladder promoted one question at a time behind `evaluation-system` gates read by `question_id` and `pinned_target_version`. It ships `scripts/validate_questions.py` (threshold on a proposition, compare without rival or margin, unpinned model, a role above checker without a passed gate, decisions naming missing questions, joint labels without `assemble`, and CNL lint of instructions and options through `controlled-natural-language`'s `lint_cnl.py` with the decision-question rules), `scripts/compile_questions.py` (options compiled verbatim from a `knowledge-organization-system` scheme's definitions and authored `excludes`, never generated), `scripts/make_eval_cases.py` (evaluation-system cases with `basis`, option-order invariance and boundary-pair negation variants, balanced splits) and `adapters/fixture.py`, which replays recorded answers as a `run_suite.py` target. References cover the model, six shapes, the evidence base with how to re-measure each finding, adapter guidance and growth with a Stage 0 to Stage 1 walkthrough; `evals/trigger-activation.suite.yaml` is its own trigger suite.

### Changed

- `classify-and-resolve` cascades take observed evidence and `decision-questions` question sets (T-0840). Steps gain kind `observed`, and every `model` step names a `question_set` whose bands decide abstention; Classifications gain `level` (exact, broader), typed `evidence` (`{kind: rule|observed|answer, ref, value}`), an optional `rationale` and `model_version`; Pipelines gain `fallback` (`broader` before `unclassified`) and `rule_repair_route` for model disagreements with rules. `validate_pipeline.py` takes `--question-set`, runs `decision-questions`' `validate_questions.py` as a subprocess by path, and adds four errors: `model-question-set`, `question-set-role` (`suggester` before a routed resolver suggests), `broader-fallback` and `missing-rule-repair-route`; a final model step falls through by its question set's review band. Log records now require `level`. SKILL.md, the references, the template and the broken fixtures (with two question-set companions) cover them.
- `evaluation-system` (T-0838): gold has provenance and gates track the target version. Cases gain `basis` (owner, judgment, convention, agent), `kind` (standard, invariance, negation) and `variant_of`; gates gain `question_id`, a `basis` filter, `min_coverage`, a required `pinned_target_version` and the `stale` status. `run_suite.py` reports coverage, accuracy per direction (a gate fails when either direction is below its threshold), results by basis with an owner row, and calibration (per-band accuracy and ECE on dev) when the target returns `confidence`, and marks a gate `stale` when `--target-version` differs from its pin. `validate_suite.py` adds `missing-variant`, `convention-in-judgment-gate`, `uncalibrated-gate` (`--runs`) and `stale-gate` (`--target-version`) errors and `missing-basis` and `convention-in-judgment-suite` warnings; `missing-basis` stays a warning while `classify-and-resolve`'s `logs_to_cases.py` writes no basis. New `templates/LESSONS.md` ledger. A gate registry without `pinned_target_version` now fails validation.
- `controlled-natural-language` governs a decision-question doc type (T-0837): question instructions, option descriptions, score levels, propositions and boundary cases for a decision model, in its own rules file `templates/decision-question.rules.yaml` with a clean and a violating fixture. Banned words catch conjunctions, negations, counting and date comparison; alignment and missing boundary cases are checked by eye (`references/patterns.md`). The description and trigger suite cover writing questions for a decision model.
- `knowledge-organization-system` concepts take an optional, hand-written `excludes` list of `{neighbor, statement}` entries saying what a concept is not and which concept it gets confused with, added only after an observed confusion (T-0836). `validate_kos.py` adds two errors, `excludes-neighbor` (the neighbor is not a concept id) and `excludes-statement` (an empty statement, the concept itself as neighbor, or a statement that only restates its `prefLabel`); `references/model.md`, `references/growth.md`, the template comment and `fixtures/broken.yaml` cover them.

## [0.6.0] - 2026-11-01

### Added

- `classify-and-resolve` (T-0835): designs and grows classify-and-dispatch workflows (triage, routing, intake, router agents, review queues): a closed class set from a `knowledge-organization-system` scheme with an explicit `unclassified` route, a cascade of rule, model and human steps that abstain rather than guess, resolver contracts whose `side_effects` and `autonomy` follow a matrix guarded by `evaluation-system` gates, and four evidence-gated stages (manual, rules, model, automate). It publishes the Item, Classification, EntityMatch, Resolver, Resolution and Pipeline spine (`references/model.md`) and a JSONL log schema, and ships `scripts/validate_pipeline.py` (unrouted classes, unknown resolvers, unresolved or deprecated route keys, a missing or auto unclassified route, a cascade with no fallthrough, autonomy-matrix violations, unknown or unpassed gates, thresholds outside [0, 1], plus log-volume warnings), `scripts/logs_to_cases.py` (logs to production evaluation cases, split by item-id hash) and `scripts/unclassified_report.py` (deterministic candidate concepts with evidence ids for a KOS change). References cover the model, resolvers and escalation, and growth with a Stage 0 to Stage 1 walkthrough; `evals/trigger-activation.suite.yaml` is its own trigger suite.
- `evaluation-system` (T-0833): decides whether a prompt, agent, classifier, skill trigger or human review process is good enough, using evidence. It owns the Case, Grader, Suite, Run and Gate schemas (`references/model.md`, field names stable for `classify-and-resolve`), grows a suite through four evidence-gated stages (seed, regression, measure, gate), and ships `scripts/validate_suite.py` (duplicate ids, cases without evidence, unknown graders, broken gate references, unvalidated judges backing gates, holdout cases in tuning, expected labels missing from the `knowledge-organization-system` vocabulary) and `scripts/run_suite.py`, which runs any target through a JSON stdin and stdout adapter, reads human outcomes from a results file, and writes `run.json` and `report.md` with per-slice Wilson intervals and gate statuses, `insufficient_n` below `min_n`. References cover the model, graders with a human-agreement procedure, and growth with a Stage 0 to Stage 1 walkthrough; `evals/trigger-activation.suite.yaml` is its own trigger suite.
- `controlled-natural-language` (T-0832): governs sentence patterns in high-stakes docs (requirements, ADRs, runbooks, policies, prompts, research findings) after the STE, EARS and Attempto traditions. A Stage 0 rule set (`templates/rules.yaml`) holds typed-slot patterns for one doc type, four evidence-gated stages (seed, enforce, extend patterns, extend doc types) govern growth, and `scripts/lint_cnl.py` (standard library plus PyYAML) reports retired labels, sentences that fit no pattern, unresolved concept slots, banned words and rules naming missing concepts, resolving slots against the `knowledge-organization-system` vocabulary without defining terms. References cover the rules file and a pattern catalog, growth with a Stage 0 to Stage 1 walkthrough, and trigger tests.
- `knowledge-organization-system` (T-0831): keeps a corpus's vocabulary consistent through a lightweight SKOS model (`templates/vocabulary.yaml`), four evidence-gated growth stages (seed, synonyms, hierarchy, schemes) and `scripts/validate_kos.py` (standard library plus PyYAML), which checks labels, definitions, links, hierarchy cycles, schemes and stage gates and, given `--corpus`, unreferenced concepts and retired-label use. The vocabulary field names are a stable contract for `controlled-natural-language`. References cover the model, growth with a Stage 0 to Stage 1 walkthrough, and trigger tests.

### Changed

- `knowledge-organization-system` and `controlled-natural-language` carry their trigger tests as `evals/trigger-activation.suite.yaml` in the `evaluation-system` suite format (T-0834): the same 10 activating and 5 non-activating prompts, each with `expected`, `added_because` and a `human` grader; `references/trigger-tests.md` is gone from both.

## [0.5.1] - 2026-10-31

### Changed

- `progressive-context` takes the MacBook edits made after the T-0829 import (T-0830), so the skill reads less: start from the task and its authoritative context, open a reference only for an unresolved context mechanism, and treat evaluation, semantic handoff and gap-analysis templates as optional when local checks or formats suffice. `SKILL.md` and the `evaluation`, `semantic-handoff`, `review-rubric` and `tier-model` references change; the SKILL.md line linking the earlier references stays.

## [0.5.0] - 2026-10-31

### Added

- `knowledge-modeling` moves in from the MacBook working copy (T-0828): define and evolve domain concepts, typed relationships, evidence-backed mappings and interpretation rules. Its content is unchanged; `.DS_Store` was left out.

### Changed

- `progressive-context` is replaced by the MacBook rewrite (T-0829): context-system design through traversal, a tier model, a review rubric, semantic handoff to `knowledge-modeling` and route evaluation, with JSON schemas, `scripts/validate.py`, `scripts/replay.py`, tests, templates and a worked corpus. `references/contracts.md` now holds the optional JSON contract; the earlier capability-contract guide moves unchanged to `references/capability-contracts.md`. It and the six references the rewrite drops (`evidence`, `sdlc`, `a2ui`, `browser-harness`, `workflow-stages`, `performance-contract`) stay unchanged and are linked from one SKILL.md line. `.DS_Store` and `__pycache__` were left out.

### Upgrade

- Update the plugin, then remove a hand-copied `knowledge-modeling` from `~/.claude/skills` or `~/.codex/skills` so each host loads one version.

## [0.4.0] - 2026-10-30

### Added

- `context-fog-of-war` gains explicit delivery diagnostics from the MacBook working copy (T-0824): `scripts/delivery.py`, a `--delivery-contract` option in `engineer.py`, delivery keys in `session.schema.json`, two new test files, Claude adapter 1.1.0, scoped read requests and a persisted-output preview in truncation. Project-specific front matter was left out.

### Upgrade

- Update the plugin. A machine that keeps a hand-copied `context-fog-of-war` in `~/.claude/skills` or `~/.codex/skills` should remove it so each host loads one version.

## [0.3.0] - 2026-10-25

### Added

- Five context skills move in from the user-level skill folders (T-0790): `context-fog-of-war`, `context-routing-review`, `generative-systems`, `system-atlas` and `icm-architect`. Their content is unchanged except that links into evidence left out of the package (`generative-systems/resources/reports/`, two design skills' reports, a local download) became code spans. `progressive-context` is unchanged.

### Upgrade

- Update the plugin, then remove the user-level copies of the five skills (`~/.claude/skills/<name>`, `~/.codex/skills/<name>`) so each host loads one version. Start a fresh chat after the change.

## [0.2.0] - 2026-10-25

### Changed

- The plugin is renamed from `progressive-context` to `context` and now lives in `plugins/context/` (T-0793). Its skill keeps the name `progressive-context`, so it is invoked as `/context:progressive-context` in Claude Code and still as `$progressive-context` in Codex. Skill behavior is unchanged.

### Upgrade

- The install id changed. Claude Code: run `/plugin install context@sdlc-lite`, then `/plugin uninstall progressive-context@sdlc-lite` and remove any `progressive-context@sdlc-lite` entry left in `enabledPlugins` in your settings. Codex: refresh the marketplace, enable `context`, and remove `progressive-context`.
- Start a fresh chat after the change.
