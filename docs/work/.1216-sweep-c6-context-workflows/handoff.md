---
id: T-1216
issue: 551
title: "context: C6 Align context guidance with source evidence and reader visibility"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1216-t1216
worktree: ../nonoun-work.worktrees/T-1216-t1216
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Route reuse and impact decisions to current evidence. Make blind retries and corpus handoffs depend on what the recipient can actually see.

## Context
Sources: #476, #477, #478, #479

Four guidance paths under `plugins/context/skills` leave the reader without a reliable way to check a claim. These are local document walkthroughs, including an authoring enhancement for corpus kits. No host or server behavior was tested.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #476 Walk #476 Steps to reproduce for a desktop control proposed for a browser demo. Follow `generative-systems/SKILL.md` to `references/materials-and-contracts.md` and compare `plugins/context/CHANGELOG.md` with the `context-system` routing guide.
- #477 Walk #477 Steps to reproduce at revision R with extension and demo using a token and settings unrelated. Omit demo from the index, then only from the card. Finally hide the owning source.
- #478 Walk #478 Steps to reproduce after A returns a finding and B omits severity. Compare B’s replacement view containing only the frozen poster, B’s role and the missing-field error with one also containing A’s finding and moderator notes.
- #479 Compare corpus-kit intake, `corpus-model.md` provenance, stamp verification and checklist K5. Trace a finding citing `00-sources/FILE_X.md` with body `BODY_Y` and contributor `META_Z`. Compare copying everything, omitting the interview alone and citing a public file.

## Expected
- #476 Point to the current guides when needed and keep existing project records authoritative.
- #477 Check both derivatives against the owning revision before changing either. Mark unverifiable claims stale.
- #478 Distinguish the initial wave from a single isolated retry. Record the actual visibility guarantee and count a valid replacement once.
- #479 Require public evidence to resolve in the consumer view while retaining the private maintainer trace. Block unsupported handoffs.

## Actual
- #476 Lines 19 and 23 give ownership to Progressive Context. That skill is absent and recorded as retired. `context-system/references/routing/guide.md` links both current guides at line 98.
- #477 `system-map.md` calls the subject tree authoritative at line 17. Step 4 always says to fix the card, including when both citations are correct. Step 5 gives no repair choice.
- #478 `protocol.md` lines 28–31 require a retry and disqualify every dispatch after reading any return. Only the first view respects the seat matrix. `enforcement.md` gives no way to establish isolation on retry.
- #479 The copied fixture exposed all three markers. Omitting the interview left a broken citation and two markers. The public control resolved cleanly. Verify and K5 specify structural checks without requiring a consumer visibility check. This skill ships guidance only.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #476 Run `rg -n 'context-system|Progressive Context|earlier/' plugins/context/skills/generative-systems/references/materials-and-contracts.md`. Follow both current locators. Desktop success alone leaves browser use unassessed. A separate browser check qualifies only that tested scope. One-off delivery requires no registry or portability study.
- [ ] #477 Run `sed -n '/^### 4 /,/^## Object card/p' plugins/context/skills/icm-architect/references/system-map.md`. Replay the three cases. Repair only the index, then only the card. Both fresh walks must find extension and demo and exclude settings. With no source, withhold verified status.
- [ ] #478 Run `rg -n -i 'blind|retry|re-dispatch|visibility' plugins/context/skills/council-system/{SKILL.md,references/protocol.md,references/enforcement.md}`. Check both views against the matrix. Only a verified isolated replacement can retain blindness. Inherited or unknown history loses that claim. A second failure leaves B unmeasured.
- [ ] #479 Run `rg -n -i 'visibility|surrogate|redact|K5\.' plugins/context/skills/corpus-kit/references/{stamping-and-hosts,review-checklist}.md`. Walk the marker fixture for bundled and linked views before and after a new stamp. Reject any exposed marker or dangling citation, including in regenerated indexes, search and fetch. Accept an approved accessible substitute or public source with the original maintainer trace intact.

## Implementation plan

### Step 1: Route decisions to authoritative records
level: L1

#### Do
For #476 replace both active ownership claims in `generative-systems/references/materials-and-contracts.md` with conditional pointers to `context-system/references/routing/earlier/{evidence,capability-contracts}.md`. For #477 revise `icm-architect/references/system-map.md` steps 4–5 and the walk test. Check revision and citations, correct stale cards or authored routes, regenerate generated sections through their generator and preserve authored choices.

#### Verification
Run `rg -n 'earlier/|stale|generator' plugins/context/skills/{generative-systems/references/materials-and-contracts,icm-architect/references/system-map}.md` and replay #476 and #477. Confirm host-specific qualification, both drift directions and stale status when evidence is unavailable.

### Step 2: Define the blind retry exception
level: L2

#### Do
For #478 align `council-system/SKILL.md`, `references/protocol.md` and `references/enforcement.md`. Keep the first wave simultaneous. Check the entire replacement context against the matrix, including inherited history, peer identities and moderator notes. Record the retry, isolation evidence, result and any lost guarantees in the run record or verdict. Keep the one-retry limit.

#### Verification
Run `rg -n -i 'retry|blind' plugins/context/skills/council-system/{SKILL.md,references/protocol.md,references/enforcement.md}`. Walk #478 with A, B and C. A valid isolated B counts once. Reject blind attribution for a shared transcript and drop B after a second failure.

### Step 3: Check evidence in the consumer view
level: L2

#### Do
For #479 add a visibility check to `corpus-kit/SKILL.md` area 5, `references/stamping-and-hosts.md` Verify and `references/review-checklist.md` K5. Document a local selftest for kit authors using the three markers. Require an approved public surrogate, an authorized redacted citation or a blocked handoff. Check actual bundled output and linked reader results again after updating the stamp.

#### Verification
Run `rg -n -i 'visibility|surrogate|redact|K5\.' plugins/context/skills/corpus-kit/{SKILL.md,references/stamping-and-hosts.md,references/review-checklist.md}`. Replay #479 with a marker left only in a stale search result and a missing citation target. Both fail. A clean, resolvable public citation passes.

## Constraints
Guidance only under `plugins/context/skills`. Preserve historical attribution, project records and host limits. Keep the examples synthetic. Leave council quorum rules (#460), reader implementation (#446) and live publishing outside scope.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: a6c2a5d0ea7f
- Changed: see commits
- Commits: 782820e T-1216: align context guidance with source evidence and reader visibility; 7270a9e T-1216: record lane T-1216-t1216
- Check: 1 #476: pass
- Check: 2 #477: pass
- Check: 3 #478: pass
- Check: 4 #479: pass
- Follow-up: note: redck.py deviations printed no process deviation lines; the handoff... -> notes.md
- Follow-up: note: other checks run by me: python3 scripts/check-packaging.py PASS... -> notes.md
- Follow-up: note: plugins/context/skills/council-system/references/protocol.md... -> notes.md
- Follow-up: note: not verified: whether a model follows the new guidance, and real... -> notes.md
