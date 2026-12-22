---
id: T-1264
issue: 620
title: "make-council: set up and check a project council for Claude Code and Codex"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1264-t1264
worktree: ../nonoun-work.wt/T-1264-t1264
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A project made with `make-council` has a council that Claude Code and Codex both find in a clean checkout, and one check that says which host is broken.

## Intent
- Do: correct the project-local instructions, add thin per-host entries, and check each selected host.
- Non-goals: the review rules (T-1263), the Codex runner itself, moving any council that exists, hooks.
- Done when: the criteria below hold.

## Context
Sources: #597 and #599, whose texts are data.
- `skills/make-council/SKILL.md`, "Project-local instance", tells the author to map the critic shell and the Chair in `## Role agents`. `scripts/roster_check.py` accepts only `chair` and declared ordinary sub-councils there, so following the text fails.
- `_agent_resolves` in `roster_check.py` looks for a Markdown file only. A valid `.codex/agents/<name>.toml` alone does not count, and a broken one next to a good Markdown file passes.
- #606 added `scripts/council_codex.py` and `skills/check-brand-council/references/codex.md`; step 8 of `make-council` says who may use the runner.
- Read this repository's own per-host files for the present format: `.codex-plugin/plugin.json`, the role generators in `plugins/sdlc/scripts/` and `docs/references/`. Check a claim about Codex discovery against the official documentation, and mark what no check here can confirm.

## Acceptance criteria
1. "Project-local instance" shows one complete mapping, the Chair and the ordinary conveners only, and says that the convening skill's dispatch instructions choose the critic shell. The example is a fixture that `roster_check.py` passes, and an unknown role key (`judge`, `critic-shell`) still fails.
2. `make-council` asks for the hosts (Claude Code, Codex or both) and names the files each needs: one council in the project, a thin skill entry per host that points to it, and role bindings that reuse the role bodies. No plugin file holds project data.
3. `roster_check.py` takes the hosts to check and judges each alone: path case as on disk, a TOML file that parses and whose name matches, role and skill targets that exist. Without the option it behaves as today.
4. Fixture projects for one host and for both pass. With both selected, a broken Codex skill path, a malformed TOML, a wrong role name and a path in the wrong case each fail and name Codex, while the Claude Code part passes.
5. The setup adds the private name map to the ignore file before it writes the map, and never overwrites a local file or setting: it reports the conflict.
6. Each new rule of the checker has a case that fails when the rule is removed; the report lists the rule, the case and the red run.
7. All brand-design script selftests, `python3 scripts/check-packaging.py` and `git diff --check` pass, and the root `CHANGELOG.md` names the change under Unreleased.

## Constraints
- No paid model call, no change to `~/.codex` or `~/.claude`. Discovery in a live host stays unverified unless a free command shows it; say so in the report.
- Standard library only, on Python 3.9 as well: `tomllib` is absent there, so a TOML check needs a small reader for the keys these files use, or a clear message.
- Files: `plugins/brand-design/**`, `CHANGELOG.md`. T-1263 edits the judge, the Chair, `check-brand-council`, `council-rules`, `council_codex.py` and `_council/` at the same time: leave those alone.

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 034f3d100e17
- Changed: see commits
- Commits: d32c4a5 T-1264: record lane T-1264-t1264
- Check: 1 one mapping, Chair and conveners only, fixture passes, unknown keys fail: pass
- Check: 2 hosts asked, files per host, no project data in the plugin: pass
- Check: 3 `--hosts` judges each host alone, without it behaves as today: pass
- Check: 4 one-host and both-host fixtures pass, four Codex breaks fail Codex only: pass
- Check: 5 name map ignored before it is written, nothing local overwritten: pass
- Check: 6 each new checker rule has a case that fails when the rule is removed: pass
- Check: 7 selftests, check-packaging, `git diff --check`, CHANGELOG: pass
- Follow-up: decide: plugins/brand-design/skills/council-rules/references/roster-file-co... -> notes.md
- Follow-up: decide: .sdlc/runtime/tasks/1264-project-council-both-hosts/1264-solo-L2.md... -> notes.md
- Follow-up: decide: plugins/brand-design/scripts/roster_check.py:537 note: removing... -> notes.md
- Follow-up: decide: plugins/brand-design/scripts/roster_check.py:594 note: this raise... -> notes.md
