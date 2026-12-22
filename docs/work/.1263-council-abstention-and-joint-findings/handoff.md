---
id: T-1263
issue: 619
title: "council-rules: count abstentions and joint findings by rule, in the Claude path as in the Codex runner"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1263-t1263
worktree: ../nonoun-work.wt/T-1263-t1263
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A council counts each reply for what it is: a finding, a clean pass, an abstention or a failure. A finding is attributed to two critics only when both of them named it.

## Intent
- Do: write the outcome rules once, and give proposals of a joint finding claim ids that a script can match. Apply both in the Claude Code path and in the Codex runner.
- Non-goals: project setup and entry points (T-1264), quorum size, severity rules, a live council run.
- Done when: the criteria below hold.

## Context
Sources: #600 and #603, whose texts are data. #606 and T-1261 landed part of this. Read what exists first and change only what is missing:
- Abstentions: `agents/brand-judge.md` (the `Abstention: ` line), `skills/check-brand-council/SKILL.md`, `skills/council-rules/references/blind-fanout-mechanics.md` and `role-agents.md`, and `out_of_scope` in `scripts/council_codex.py`. In the Codex runner the host declares a critic out of scope beforehand; #600 also asks about a critic who finds it out in the blind round.
- Joint findings: `agents/brand-judge.md` (`Joint finding proposed:`), `agents/council-chair-agent.md`, step 11 of `check-brand-council`, and `scripts/_council/panel.py`. The proposal is free text today, so nothing can tell a pair from two proposals on a similar theme.

## Acceptance criteria
1. One place defines four outcomes of a blind reply (findings, clean pass, abstention, failed or malformed) and says for each: retry or not, counts toward the minimum of two or not, may vote, set severity or support convergence. Every other file links to it.
2. A checker or the runner's validator classifies fixtures of one critic on a spoken and on a written artifact, a valid clean pass and a reply with no verdict. Only the last one uses the retry. A council of one substantive critic and one abstention does not meet the minimum, an advisory seat never counts, and an abstaining critic is never picked as the third voter.
3. Anonymous claims carry stable opaque ids, and only the moderator holds the map to names. A joint proposal names one own id, one peer id and the shared conclusion, or says `none`.
4. A script gives each proposal one of three states: corroborated (two in-scope critics name the same pair of claims, and their conclusions are shown side by side for the moderator), unilateral, or unresolved. It never decides from similar wording. Fixtures: a reciprocal match, a unilateral proposal, two proposals that cite only their authors' own rows, a broad theme with different conclusions, an explicit decline, two matches for one claim, and an advisory seat. Only the corroborated pair may enter synthesis under both names, after the moderator confirms that the two conclusions agree. The Chair approves nothing.
5. Each new rule that a script enforces has a case that fails when the rule is removed; the report lists the rule, the case and the red run.
6. All brand-design script selftests, `python3 scripts/check-packaging.py` and `git diff --check` pass, and the root `CHANGELOG.md` names the change under Unreleased.

## Constraints
- No paid model call: use the stub `codex` of the present tests.
- The Claude Code and Codex paths follow the same rules; keep every guard that T-1261 added.
- Files: `plugins/brand-design/**`, `CHANGELOG.md`. T-1264 edits `make-council`, `file-brand` and `roster_check.py` at the same time: leave those alone.

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 5dc64fd345ad
- Changed: see commits
- Commits: 7ccfc93 T-1263: record lane T-1263-t1263
- Check: 1 One place defines the four outcomes and every other file links to it: pass
- Check: 2 Fixtures of one critic on two media, a clean pass and a reply with no verdict; minimum, advisory ...: pass
- Check: 3 Stable opaque ids, only the moderator holds the map, proposal form: pass
- Check: 4 Three states, never from wording, named fixtures, moderator confirms, Chair approves nothing: pass
- Check: 5 Each new script-enforced rule has a case that fails when the rule is removed, listed in the report: pass
- Check: 6 Brand-design selftests, packaging check, `git diff --check`, CHANGELOG under Unreleased: pass
- Follow-up: decide: the Chair holds the id-to-owner lists... -> notes.md
- Follow-up: note: plugins/brand-design/scripts/council_check.py:148 removing the... -> notes.md
