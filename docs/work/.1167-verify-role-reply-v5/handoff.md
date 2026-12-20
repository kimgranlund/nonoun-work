---
id: T-1167
issue: 367
title: "chore: sdlc: verify role reports and replies under template 5"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1167-t1167
worktree: ../nonoun-work.worktrees/T-1167-t1167
from: T-1163
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Close #363 criterion 4 with evidence from a Claude verifier that read the template 5 root instructions.

## Context
The [original handoff](https://github.com/kimgranlund/nonoun-work/blob/v1.0.64/docs/work/.1163-talk-block-onboard/handoff.md#L32-L51) records a passing verifier and criteria 1–3, 5 and 6. The missing entry does not prove a failure. [Dispatch](https://github.com/kimgranlund/nonoun-work/blob/v1.0.64/plugins/sdlc/scripts/dispatch.py#L1971-L1978) can consume the result file without reading the final message. A recorded verdict alone cannot establish [the reply contract](https://github.com/kimgranlund/nonoun-work/blob/v1.0.64/plugins/sdlc/agents/verifier-L2.md#L49).

The two things to verify are the report accepted by the validator and the separate one-line reply delivered to the parent.

## Acceptance criteria
- [ ] One real run establishes the template version and a valid report.
- [ ] The parent receives precisely one matching verifier line.
- [ ] Both invalid samples are rejected and the issue records the evidence.

## Implementation plan

### Step 1: Bind the report, validator result and final reply to one run
level: L2

#### Do
1. On the build machine, locate the original run with `python3 plugins/sdlc/scripts/order.py records-dir docs/work/1163-talk-block-onboard`. Check retained lane records if available. Identify the exact verifier attempt, source SHA and report-file brief. Confirm the root already had template 5, the main-session scope and the canonical talk block when the role ran.
2. If either artifact is missing, repeat one ordinary Claude verifier run with a `Report file:` brief in a disposable typed checkout of `v1.0.64` or a recorded descendant. Confirm `python3 plugins/sdlc/scripts/onboard.py check` and `python3 plugins/sdlc/scripts/check.py` pass first. Capture the actual reply received by the parent before any formatting.
3. Validate the same run’s recorded file with `python3 plugins/sdlc/scripts/results.py validate "$report" --role verifier`. Use `--headerless` only for the original pre-record file. Compare the returned status and path to that report. Publish the source SHA, template version, run identifier, report digest, validation command and exit code, reply line count and redacted reply.

#### Verification
- The evidence ties the active template 5 root, report-file brief, validator exit 0 and final reply to the same real Claude verifier attempt. Label original and replacement evidence accurately.
- The entire reply is one line matching `verifier <status> <path>` with the correct verdict and report location. A prefixed or extra line fails the comparison.
- An empty disposable report fails `results.py validate`. Record both negative controls separately. Keep the criterion open if original evidence is incomplete and no live replacement run is possible.

## Constraints
Evidence only. Preserve original records and archived outcomes. Do not alter validators, weaken the role contract or publish raw reports, transcripts or private paths. A synthetic report cannot substitute for live evidence. Codex behavior is outside scope.

## Outcome

2026-12-19 · lane: full L2 · verdict: pass · verifier: verifier-L2 (sonnet) · base: 97d3835179ed
- Changed: see commits
- Commits: b6ef183 T-1167: record lane T-1167-t1167
- Check: 1 One real run establishes the template version and a valid report: pass
- Check: 2 The parent receives precisely one matching verifier line: pass
- Check: 3 Both invalid samples are rejected and the issue records the evidence: pass
- Follow-up: note: the transcript's last assistant message is stamped 00:59:57.907Z... -> notes.md
- Follow-up: note: the criterion 1 evidence is the original T-1163 run, not a... -> notes.md
