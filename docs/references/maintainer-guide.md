# Repository maintainer guide

Maintainer reference, moved whole from the root [AGENTS.md](../../AGENTS.md), which links each section here. It applies to every change in this repository. Paths and shell commands in the text are relative to the repository root; links are relative to this file.

## Purpose and ownership

- **Context** (formerly Progressive Context) owns durable intent, capability contracts, context navigation, context routing, system mapping, evidence, and qualification for reuse.
- **SDLC** owns work execution: tickets, plans, roles, runs, verification, escalation, and closure.
- **design** owns UI construction, geometry, palettes, and design review.
- **dev-tools** owns machine, repo, and harness care.
- **brand-design** owns brand strategy, identity and voice work, and its named-critic council (`council-rules`, `check-brand-council`), which critiques an artifact that already exists.
- **rsi** owns verified multi-agent deliberation for problems with no cheap verifier (Council: blind relay, scripted convergence, Minority Report), which deliberates an open problem.
- **code-projects** owns setting up and running a Claude Code project: standing instructions, memory homes, and in-repo context; a repository's own process (for example SDLC) wins where they differ.
- The brand-design council and rsi Council are two separate engines. They stay strictly separate and never reference each other: no shared code, no handoff, no name or link of one in the other's shipped files. Which ask goes where: [councils](councils.md).
- Integrate through links to authoritative records. Keep execution status and capability qualification distinct.
- Repository maintenance instructions are not automatically shipped as consumer skill context.

## Map and how work is done here

- `plugins/` holds the plugins; `docs/` holds contracts, designs, and dated evidence ([docs entry](../CONTEXT.md)); `scripts/` holds repo-level checks; `docs/work/` holds tickets and task plans ([its entry](../work/CONTEXT.md)); `.sdlc/` holds run records and the mailbox of one machine, and git ignores it; the project settings are the last block of the root `AGENTS.md`.
- Do not read unless asked: closed `.NNNN-*` ticket folders, `docs/reports/` evidence, and `docs/other/`.
- Standing maintainer rulings (what was decided, declined or deferred) live in [docs/work/DECISIONS.md](../work/DECISIONS.md); read it before reopening a settled question. Per-ticket follow-ups are in `docs/work/NOTES.md`.
- Philosophy: "Done is better than perfect. Trust that modern, advanced models are very capable if given useful context and instruction." Give each role a clear brief and the files it needs; do not add steps or checks for doubt the evidence does not support. Improvements are judged against [the four pillars](../specs/sdlc/pillars.md): performance, cost, quality, resilience.
- Pick the route first with `steps.py lane <task dir>`. It prints `solo`, `lean`, or `full`. Ticket levels L1 and L2 default to `solo` (a ticket's `size:` is its level, L1 to L5). Run `/sdlc:fix` only when the user asks. The full chain needs a stated reason (an L4 or L5 step, a merge step, or cross-cutting scope). One independent verifier per ticket.
- Worktrees: lanes live in `.worktrees/`, which git ignores (`worktree_root:` in the root `AGENTS.md`; `plugins/sdlc/scripts/wtroot.py root` prints it; the default for other repositories is in the [Lanes section](../../plugins/sdlc/AGENTS.md#lanes)). Lane open, the solo and verifier runs in a lane, land and close write `.git` or the lane tree outside the checkout, so under Codex run them with full access, not the `workspace-write` sandbox.
- A new idea becomes a new ticket, not a larger one. Freeze a handoff once a role reads it, replan at most once, then ask.

## Read for the task

| Task | Read next |
|---|---|
| Context plugin (formerly progressive-context) skill or references | [Plugin guidance](../../plugins/context/AGENTS.md) |
| SDLC roles, skills, runner, or checks | [Plugin guidance](../../plugins/sdlc/AGENTS.md) |
| design skills (UI, geometry, palettes, inspectors, wireframes, critique) | [Plugin guidance](../../plugins/design/AGENTS.md) |
| dev-tools skills or references | [Plugin guidance](../../plugins/dev-tools/AGENTS.md) |
| brand-design skills, agents, scripts or the `brand-corpus` MCP | [Plugin guidance](../../plugins/brand-design/AGENTS.md) |
| rsi (Council) skills, agents, scripts or hooks | [Plugin guidance](../../plugins/rsi/AGENTS.md) |
| code-projects skills or references | [Plugin guidance](../../plugins/code-projects/AGENTS.md) |
| Codex execution or generated agents | [Codex execution guide](codex-role-execution.md) |
| Claude hook behavior | [Hook maintenance](claude-hooks.md) |
| Cut a release | [Release runbook](release.md) |
| Marketplace or host packaging | [Compatibility report](plugin-compatibility.md) and `scripts/check-packaging.py` |
| Design rationale and runtime proposals | [Documentation index](../README.md) |

Read only the linked details needed for the change. Keep scope-specific instructions in their owning plugin; keep implementation explanations in references.

## Authoritative sources

| Concern | Source |
|---|---|
| Shared role and output contracts | `plugins/sdlc/agents/*.md` (pipeline roles plus the `factory` and `messenger` session agents) |
| Claude role models and efforts | `plugins/sdlc/adapters/claude/levels.json`; `run.sh` and the level rubric are checked against it, and `scripts/claude_roles.py` generates one agent definition per row |
| Codex models and efforts | `plugins/sdlc/adapters/codex/models.json` |
| Codex agent generation | `plugins/sdlc/scripts/codex_roles.py`; generated TOML files are not edited directly |
| Skill behavior and conditional references | Each plugin's `skills/` directory |
| Host manifests | Each plugin's `.claude-plugin/plugin.json` and `.codex-plugin/plugin.json` |
| Marketplace membership | `.claude-plugin/marketplace.json` and `.agents/plugins/marketplace.json`; preserve parity |
| Current task ordering | `docs/work/ROADMAP.md`, when present; regenerate through the ticket workflow |

## Skill independence

A skill does its whole job from its own folder (T-1289, #656). A peer may add something, and its absence never breaks a step or silently lowers the result.

1. A rule or fact the skill needs: state the short version in the skill, and name the peer for more depth without a path ("for focus order, use `ui-interaction-dev` if it is installed").
2. Code the skill needs: ship a generated copy in the skill's own `scripts/`, from one source, marked as generated, with a check that fails when it drifts.
3. Work a peer does better: name it as optional, and say what this skill does without it and what the result then lacks.
4. A test that needs a peer's fixture: ship a small fixture, or move the test to the repository's own suite.

`python3 scripts/check_skill_independence.py` reports every relative link, code import, plugin-root path and versioned cache path that leaves a skill; `scripts/check-packaging.py` runs it, and `check.sh --changed` runs that for every changed file. `--run <skill>` runs one skill's own checks in place and alone in an empty folder, and compares them.
`scripts/skill-independence.json` holds the exceptions (`units`: a plugin or a named set of skills, with a reason) and accepted failures (`known`, empty since 2026-12-22). Never add to `known`: fix the reference. A skill's use of its own plugin's `scripts/` or `agents/` is counted, not failed.

## Plugin tests

Every test command of `context`, `dev-tools`, `brand-design`, `rsi` and `code-projects` is a fast job of `check.sh` (T-1350). `scripts/plugin-tests.json` names each one with the files it reads, and `check.sh --changed` starts a job when one of them changes. The docstring of `scripts/plugin-tests.py` holds the format and the rule for what counts as a test script.

- A new test that a listed command finds by itself (`unittest discover`, `scripts/*.test.mjs`) needs no edit.
- Any other new test script turns the job `plugin-tests` red until a command starts it, or `not_started` gives the reason why none does.
- A skill can name its own commands in a `plugin-tests.json` in its folder. The command runs in that folder, and nothing under `scripts/` changes:

```json
{
  "tests": [{"name": "my-skill", "run": ["python3", "-B", "-m", "unittest", "discover", "-s", "tests"]}],
  "not_started": {"scripts/verify.mjs": "a browser check: it needs Playwright with Chromium"}
}
```

`python3 scripts/plugin-tests.py check` checks the lists, and `python3 scripts/plugin-tests.py run <name>` runs one command. The jobs of `classify-and-resolve`, `decision-questions` and `evaluation-system` need PyYAML for the `python3` on `PATH`, and are red without it.

## Agent access

`scripts/agent-access.json` lists every `plugins/*/agents/*.md` as `reader` or `writer`, with a reason of one line (T-1299). A new agent gets its entry in the same change. A reader's tool line must leave out Edit, NotebookEdit and Write; the `sdlc` readers keep Write, because a hook limits it to their report, and they must match `SDLC_READONLY_ROLES` in `plugins/sdlc/hooks/_role.sh`. This check does not inspect shell commands. For changes during a reader run, see [the dispatch attempt’s `tree_changed` record](sdlc-internals.md#scriptsdispatchpy).
`python3 scripts/check_agent_access.py` checks the list, and `selftest` runs its cases; `scripts/check-packaging.py` runs both.

## Validation proportional to the change

For one guide, run `python3 scripts/check-packaging.py --sizes plugins/sdlc/skills/onboard/SKILL.md` with the path you edited. The guide must stay below the printed limit. The full packaging check warns when fewer than 300 characters remain, so leave room for changes on other branches.

Run commands from the repository root. Select checks for the affected behavior; passing a structural validator alone does not establish runtime correctness.

| Change | Required validation |
|---|---|
| Documentation or reference-only edits | Inspect local links, run `git diff --check`; validate changed skills and run packaging checks when plugin files or routes change |
| Skill frontmatter or packaging | `python3 scripts/check-packaging.py`, available host/skill validators, and inspection of discovery routes |
| SDLC role or execution behavior | Relevant regression checks, generated-agent parity, and a focused live run in a throwaway project |
| Shared runner, cross-workflow behavior, or release | `bash plugins/sdlc/scripts/check.sh` and packaging checks; live evidence for changed host behavior |
| Skill independence: a link, import or path in a skill, or a peer it uses | `python3 scripts/check_skill_independence.py`, and `--run <skill>` when its code changed ([rule](#skill-independence)) |
| Design plugin (`plugins/design/`) | The design gate, `bash scripts/check-design.sh --changed <base>` (a release runs it whole), and packaging checks; `check.sh` runs no design check |
| A script or test of `context`, `dev-tools`, `brand-design`, `rsi` or `code-projects` | `bash plugins/sdlc/scripts/check.sh --changed <base>`, which starts its test commands ([rule](#plugin-tests)) |
| New or changed check/gate | A positive case and an observed negative control proving the gate rejects the defect |

### Before handover

As the last step before handing over a trusted change, run `python3 scripts/check-handover.py [<base>]` from the repository root. It compares the working tree, including untracked files, with `origin/main` by default. It runs the relevant quick checks in parallel in a temporary copy, including headless checks for changed design skills. Browser checks and the full gates stay with the maintainer.

On Linux, the check also runs changed Python tests in `scripts/` and plugin `scripts/` or `tests/` folders. It matches `test.py`, `test_*.py`, `test-*.py` and `*_test.py`, excluding fixtures and templates. Each test file gets a temporary home. Python can write bytecode under `HOME/Library/Caches`, and bare `mktemp -d` ignores `TMPDIR`. This simulation cannot prove that a test passes on a Mac.

Each line gives the time and command. Fix any reported faults and run it again. Exit 1 means a check failed. Exit 2 means the result is incomplete, including when another check failed. Install missing tools or add `--slow` for checks known to take over 60 seconds and for any that hit that limit here. Report any remaining gaps with the handover.

### What a landing leaves to the release

The single-ticket land gate is the `land_gate:` line in the root `AGENTS.md`: `check.sh --fast --changed main` and `check-design.sh --changed main`, run on the merge that would become main (T-1351). It starts the fast jobs known to read what the lane changed. A file it does not know, a file of the `sdlc` plugin, a script that judges other files, a deleted or renamed file and an error while selecting each start every fast job. So does a new file, except in `docs/`, `changelog.d/`, `plugins/design/changelog.d/` and `plugins/design/skills/`. There it starts its own jobs and those that list the whole repository, unless it is a symbolic link, a skill's `plugin-tests.json` or a file whose name starts with `.git`.

- A green landing does not say that the whole tree is green. Every job the selection did not start is left to [the release](release.md), and so are the `full` jobs of `check.sh`, which the single-ticket gate skips.
- The output names the jobs that ran (`changed: ...`), counts the rest (`skipped: N jobs`) and gives the reason when every fast job ran (`every fast job: <path>`).
- The rules come from a trace of what each fast job reads and lists, made on 2026-12-27. When a new or changed job reads a file or lists a folder outside `plugins/sdlc/`, add it to the rules in `plugins/sdlc/scripts/check_select.py`, whose docstring holds them. No check reminds you, and until then only a release runs that job for it.

Scoped plugin guidance names the relevant checks. For a documentation-only change, do not run unrelated role and hook suites. Broaden testing when changes or failures justify it.
If a required check cannot run, report it as unverified and explain the limitation. Do not silently substitute offline fixtures for live host validation.

## Work with other agent sessions

Issue [#824](https://github.com/kimgranlund/nonoun-work/issues/824) is the one place where the sessions agree on who does what. Its description says how to claim a ticket, work, hand over and report there, and which labels (`agent:`, `next:`) every active issue and pull request carries. Read it before you take a ticket, and follow it.

### Join checked pull requests for one trial

For trusted, reviewed heads only, update local `main` first and run `python3 scripts/join-prs.py trial 123@abcdef0 124@abcdef1` from the repository. Use the reviewed commits, preferably full hashes. The command checks the heads at origin, puts dependencies first and makes branch `trial` in `.worktrees/trial` from local `main`. It runs the trial's agent generators and their checks. It publishes nothing.

To append more reviewed heads to a clean, finished trial, run `python3 scripts/join-prs.py trial --add 125@abcdef2`. If the clean trial has advanced from its saved tip, `--add` lists the extra commits and continues from the current head. The command checks the new heads at origin and joins any newer local `main` before them. Finish an interrupted join with `--continue` first.

After the quick checks (including spelling) pass, the command reads the PR titles with `gh` and prints the path of a fresh JSON draft for `settle-prs.py` in the trial's Git directory. It lists all joined PRs and full commits. If a title lacks a unique ticket, the command names the PR and leaves its ticket blank. Copy the draft outside the repository before removing the trial. Check the tickets and supply each verdict and sentence as described below.

For conflicts outside generated agents, repair and stage the named files in that worktree without committing. Run `python3 scripts/join-prs.py trial --continue` from the original checkout. Read the suggested changelog moves in the trial, or pass `--move-entries` from the start to include them in each join. In the clean trial, export `DESIGN_PLAYWRIGHT` with the path of a local Playwright project with browsers installed. Use the [release](release.md#check-on-the-release-sha) Node version on PATH or append `--node <folder>` to the first command. Require success before landing.

Use the commands printed by `join-prs.py`. Here `$base` stands for the full commit of local `main` when the trial started. Both `--add` and `--continue` keep it even when a newer `main` joins the trial.

```bash
python3 plugins/sdlc/scripts/gate_lock.py run --need compute_units=6 --nice -- python3 scripts/release-check-local.py --changed "${base:?}"
```

After committing a repair, put the same Node version on PATH. Reuse passing jobs with the same base and run the design gate again. If the trial reports a new base or the rerun refuses the record, run the whole batch check above.

```bash
python3 plugins/sdlc/scripts/gate_lock.py run --need compute_units=6 --nice -- bash plugins/sdlc/scripts/check.sh --changed "${base:?}" --rerun
python3 plugins/sdlc/scripts/gate_lock.py run --need compute_units=6 --nice -- bash scripts/check-design.sh --changed "${base:?}"
```

The batch runs all jobs selected since that commit, including ticket issue tests that the single-ticket fast gate skips. Even if a job fails, the design gate follows with browser checks for affected skills. A browser skip leaves the batch incomplete. Read the final report for the commit, base, counts, times and failures.

### Preview and land a checked batch

From clean `main`, run `python3 scripts/land-batch.py trial --local LOG --draft DRAFT` with the successful batch report and settlement draft.
The preview checks the proposed merge with `loosened.py` from `main`. It prints each sign and stops if any lacks approval.

Only with the person's written approval, append `--approved "WHO: WHY"` and one `--sign "LINE"` per approved line.
Quote each line literally for your shell. Preserve the order, counts and spaces.
A missing, extra or changed line stops the command. All other checks still apply.

Only the maintainer session may append `--go` after separate authorization to land and push.
That run prints the approval and saves it with the lines in `land-<checked-commit>.json` in the trial's Git directory.
After an interruption, repeat the command with the same inputs. You can omit both approval options once saved.
The command checks the lines again and refuses a different approval.

### Settle an accepted batch

Only the maintainer session uses this after the reviewed commits reach `main`. Update the checkout first. Use a private JSON file outside the repository with one record per accepted pull request. Supply the complete head, the reviewer's decision and sentence, and optionally a reason to leave the ticket open.

```json
[
  {"pr": 123, "ticket": "T-0123", "head": "0123456789abcdef0123456789abcdef01234567", "verdict": "pass", "sentence": "The checked output matches the agreed contract.", "keep_open": "Collect the remaining measurements."}
]
```

Run `python3 scripts/settle-prs.py batch.json` for the read-only plan. Review every line. Only after the person authorizes the writes, append `--go`. Neither a label nor a comment supplies that authority. The command checks GitHub's current head and ancestry against main, matches the local numbered ticket to its issue and answers the newest valid review request on that head. It accepts only explicit pass decisions. It removes `next:claude`, runs `tickets.py close --reason` unless the ticket stays open, and closes any still-open stacked pull request with the commit named in the verdict. Inspect the resulting local ticket changes separately.

An incomplete row returns exit 1 after processing the others. Reuse the same file and account after an interruption. The command reads the posted answer, labels and open states again. Conflicting answers need manual review. The command never merges or publishes a branch.

## Changelog entries

A change that users notice adds one entry file, so two lanes never edit the same changelog: `python3 plugins/sdlc/scripts/changelog.py add T-NNNN --group Fixed "<text> (T-NNNN)"` writes `changelog.d/T-NNNN.md`. Add `--changelog plugins/<name>/CHANGELOG.md` for a plugin with its own changelog. `changelog.py check` checks and lists the pending entries, and [the release](release.md) joins them. An entry already under Unreleased stays valid.

## Completion

Summarize the change, checks actually run, and remaining limitations. Update affected guidance, not every document that mentions the subsystem.
Commit completed maintenance work with `Co-Authored-By: Codex <noreply@openai.com>` when authored by Codex, or the current agent's appropriate attribution. Push only when the user has asked for it.
Record historical benchmark results and validation evidence in dated reports, not the root `AGENTS.md` or this guide. Git history retains earlier operating decisions.
