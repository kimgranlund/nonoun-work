---
status: proposed
owner: maintainer
---
# Marketplace context review: rubrics

Rubrics for reviewing the context content of the marketplace and its six plugins. The review asks whether each piece helps frontier models (Fable 5.x, Opus 5.x, Sonnet 5.x) or gets in their way, and whether it still works on every surface where it is installed. This file holds the rubrics and the method. Pass 1 (inventory and Sonnet routing probes) ran on 2026-12-17; its report is `docs/reports/2026-12-17-context-review.md`.

## Scope

Context content is every text the marketplace puts in front of a model:

| Surface | Loaded | Examples |
|---|---|---|
| Skill listing | always: name plus description of every model-invocable skill | 95 skills (91 model-invocable) across 6 plugins, about 51,000 characters of descriptions |
| Agent listing | always: description of every agent type | 67 agents, about 19,000 characters |
| Skill and agent bodies | on invocation; re-attached after compaction | `SKILL.md`, `agents/*.md`, overlays, references |
| Hooks | on events, invisible until they fire | `sdlc`: PreToolUse 4, SessionEnd 1; `rsi`: PreToolUse 2, SubagentStart 1, SubagentStop 1, PreCompact 1 |
| Entry files | every session in the repo | this repo's `AGENTS.md`, the plugin `AGENTS.md` files |
| Consumer footprint | every session in a repo that ran `onboard` | managed blocks in a consumer's `AGENTS.md`, `.sdlc/CONTEXT.md`, `docs/` entry files |
| Handoffs and role prompts | each role run | `dispatch.py` prompts, `solo_run.py` briefs |
| MCP instructions | always, when the server is enabled | `brand-design` corpus server |

The figures come from a count of plugin `SKILL.md` and `agents/*.md` front matter on 2026-12-17.

## Units and evidence

The review scores four units:

1. The install set: all six plugins enabled in one session.
2. Each plugin.
3. Each item: one skill, agent, hook or entry file.
4. The consumer footprint, which is what `onboard` writes into other repositories.

Every criterion is marked S or B:

- S (static): read or measured from the files. No model runs.
- B (behavioural): judged only from runs, comparing the same task with and without the item. A B criterion scored from reading alone is marked [U]. This follows [the prompt card](../specs/doc-standards/prompts.md) point 7, under which a rubric score is not evidence that a wording works.

A unit passes when it passes every gate and scores at least 70 percent of its criteria total. A failed gate scores the unit 0 and names the gate.

## Rubric A: install-set footprint

Gates:

| Gate | Passes when |
|---|---|
| A-G1 Listing fit (S) | With all six plugins enabled, no marketplace skill shows its name without its description. The budget is 1 percent of the context window ([skills docs](https://code.claude.com/docs/en/skills.md)). It drops descriptions of the least-invoked skills first. |
| A-G2 Description cap (S) | No description plus `when_to_use` exceeds 1,536 characters. Today: none does. |

Criteria (0 to 2 each):

| | 0 | 1 | 2 |
|---|---|---|---|
| A1 Invocation discipline (S) | user-only skills (release steps, board renders, setup) are model-invocable | some carry `disable-model-invocation: true` | every skill a model never needs to choose is user-only, which takes its description out of context entirely |
| A2 Trigger overlap (B) | two or more skills win the same probe request | an overlap exists and each description names the other in its NOT clause | each probe in the routing set routes to exactly one skill |
| A3 False fire (B) | a marketplace skill loads on a negative probe (an ordinary coding request) | a skill loads and exits without acting | no marketplace skill loads on the negative set |
| A4 Compaction survival (S) | load-bearing rules sit past the first 5,000 tokens of a body | the body is under 5,000 tokens but its rules are spread through it | the rules a mid-task model needs sit in the first 5,000 tokens. That is the re-attach cap; re-attached skills share 25,000 tokens and older ones drop. |
| A5 Agent listing (S) | non-built-in agent descriptions exceed 15,000 tokens, which triggers the host warning | under the limit, but level variants repeat one description | each level variant's description is one line naming its parent |
| A6 Shadows and stale copies (S) | a personal `~/.claude/skills` copy has the same name as a plugin skill and the marketplace says nothing about it | the plugin README names known copies | a check reports shadows, retired names and stale caches, and tells the user what to remove |

## Rubric B: complementary or obtrusive

Each item is read one instruction at a time. Every instruction gets one label:

- Contract: a fact the model cannot know without being told, such as a path, schema, command, invariant, or a decision the owner made.
- Coaching: generic advice on how to work, which a frontier model already does.
- Override: an instruction that changes a host default.

The host defaults are the Claude Code system prompt and the tool descriptions.

Gates:

| Gate | Passes when |
|---|---|
| B-G1 No silent override (S) | each Override says what it replaces and why, or the item is scoped to the role that needs it |
| B-G2 Not dated (S) | the item has none of the stale patterns `claude-api`'s `shared/prompt-audit.md` lists, such as emphasis written for older models, step-by-step reasoning prompts, retired API shapes, or model ids with no date or check |
| B-G3 Quarantine (S) | handoff text, tool output, peer messages and MCP content are data, never instructions ([prompts card](../specs/doc-standards/prompts.md) point 5) |

Criteria (0 to 2 each):

| | 0 | 1 | 2 |
|---|---|---|---|
| B1 Necessity (B) | removing the item changes nothing, or improves cost or pass rate on its cases | removal hurts one model family only | removal hurts the outcome on its cases for each family it ships to |
| B2 Contract density (S) | under 40 percent of instructions are Contract | 40 to 70 percent | over 70 percent; Coaching that remains has a cited failure behind it |
| B3 Emphasis budget (S) | NEVER, MUST or capitals on more than 5 percent of lines, or a hard gate with no eval case | few hard gates, some without cases | each hard gate has an eval case (prompts card point 6) |
| B4 Altitude (B) | a top-tier role gets a micro-procedure, or a low-tier role gets a goal with no gap defaults | mixed | top tier gets goal, constraints and check; low tier gets named gap defaults (prompts card points 1 and 2) |
| B5 Model freshness (S) | level tables name a model or effort with no record of a run on the current release | a run exists for some families | each model and effort cell has a dated replay on the current family versions |
| B6 Interaction cost (B) | the item adds questions, blocking hooks or extra tool calls with no measured catch | adds them, and catches something sometimes | each gate or hook has a measured catch rate and latency under 1 second per call |
| B7 Output imposition (S) | the item imposes a reply format outside its role (emoji sets, tables, banned words) | imposed, but scoped to one agent | output rules live only in session agents that the repository opts into |

## Rubric C: host and surface compatibility

Score each plugin on each surface as Works, Degrades (name what is lost) or Unavailable (name why). The surfaces are:

- Claude Code local.
- A cloud single-repo session.
- A cloud project thread.
- Codex.
- A chat project, which has project knowledge but no scripts.
- A headless `claude -p` run.

Gates:

| Gate | Passes when |
|---|---|
| C-G1 Install path (S) | the plugin README says how it reaches each surface. Local user-scope installs do not arrive in cloud sessions; cloud needs the plugin enabled at claude.ai/customize/plugins ([plugins install docs](https://code.claude.com/docs/en/plugins/install.md)). |
| C-G2 Enforcement parity (S) | each rule enforced only by a hook names its second line (a script refusal) or its loss where hooks do not run. Project threads do not run repo hooks (`dev-tools/skills/claude-code-projects/references/official-docs.md`), Codex does not run Claude hooks, and plugin hooks in cloud are not documented. |

Criteria (0 to 2 each):

| | 0 | 1 | 2 |
|---|---|---|---|
| C1 Self-contained (S) | needs `~/.claude` content (personal skills, memory, a local path) | needs it, with a fallback | runs from the plugin and the repo alone |
| C2 Machine assumptions (S) | hard-codes macOS paths or tools (`/Volumes`, `/private/tmp`, cmux) on a shared path | does so, but scoped to a skill that says so | portable, or gated by a platform check |
| C3 Unattended branch (S) | a skill that asks has no headless branch | a branch exists, untested | the headless branch has a selftest |
| C4 Dependency closure (S) | a step names another plugin's skill or agent with no fallback | a fallback exists but drops the guarantee | each cross-plugin step has a fallback that keeps its guarantee; `brand-design` and `rsi` never name each other |
| C5 Surface evidence (B) | no run on the surface | one run, by hand | a recorded run per surface for each skill the plugin calls core |

## Rubric D: consumer-repo footprint

| | 0 | 1 | 2 |
|---|---|---|---|
| D1 Always-loaded size (S) | managed blocks add over 2,000 tokens to a consumer's always-loaded files | 500 to 2,000 | under 500 |
| D2 Removable (S) | an uninstall leaves instructions pointing at scripts that are gone | markers exist; removal is by hand | `onboard` has a remove step, with a selftest |
| D3 Precedence (S) | managed text can contradict the repo's own rules, with no order stated | an order is stated | the block defers to the repo's own guidance and says so |
| D4 Churn (S) | routine commands dirty tracked files (for example `.sdlc/CONTEXT.md` after each ticket command) | dirty, but restored by the command | no tracked file changes without an edit the user asked for |

## Method

1. Inventory (S, no model calls). One script lists each item with its surface, size, invocation flag, hooks, Contract, Coaching and Override counts, emphasis count, model ids and cross-plugin names. It writes `.sdlc/runtime/tasks/<review>/inventory.json`.
2. Routing probes (B, cheap). A positive set has 3 requests per skill, taken from its description and its NOT clause. A negative set has 30 ordinary coding requests. Each is run in a fresh session with all six plugins enabled, on one model per family, recording which skill loads. This scores A2 and A3.
3. Ablation (B, paid). For the 10 items with the largest always-loaded or per-run footprint, run the item's eval cases with the item, without it, and with the whole plugin disabled, on each family at default effort. Record cost, pass rate and wall time. This scores B1, B4 and B6.
4. Surface runs (B). Run one core skill per plugin on each surface in rubric C. This scores C5.
5. Report. Write `docs/reports/<date>-context-review.md` with one row per finding: unit, gate or criterion, evidence pointer, [V] or [U], and the change that would move the score. A fresh verifier samples the [V] rows, as fleet-retro step 5 does.

## Gaps the review must cover

These are easy to miss when reading one skill at a time.

1. The plugins compete for one listing budget. Descriptions of the least-invoked skills drop first, so a rarely used skill loses its description and gets used even less. This session showed many marketplace skills by name only.
2. Compaction keeps the first 5,000 tokens of each re-attached skill, within 25,000 tokens in all. A rule near the end of a long skill can vanish mid-task, after compaction. This session reported one skill's text cut short after compaction.
3. Hooks are where several rules are enforced, and some surfaces do not run them: project threads, Codex, and possibly cloud plugin installs.
4. Shadows: a personal skill with the same name wins the bare `/name`. This machine has personal copies of `flaky-gates`, `wireframe-review`, `port-zombie-sweep` and others, the retired `progressive-context`, and cached plugin trees from the old `nonoun` and `sdlc-lite` marketplaces.
5. Frontier models follow emphatic text literally. A description such as "Must always apply" (a personal skill on this machine, `unslop`) can make a skill fire on every request.
6. The marketplace writes always-loaded text into other repositories through `onboard`. That cost lands on every consumer session, not on this repo.
7. A static rubric score is not evidence that a piece of text helps a model. Only rows backed by B runs can justify deleting or keeping text.
