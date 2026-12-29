---
id: T-1366
issue: 745
slug: release-reconciliation
title: "dev-tools: Add release-reconciliation for source, receipts and public availability"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-29
branch: lane/T-1366-t1366
worktree: .worktrees/T-1366-t1366
---

## Goal

Give maintainers a dated, read-only comparison of each distribution channel and the next safe action.

## Intent

- Do: Map source revision and build inputs to artifact digest, submission receipt, signed-in status, public installability, site links, support docs and latest monitor evidence. Record identifiers, timestamps, discrepancies, missing access and who owns each next step. Delegate platform checks to chrome-extension and figma-plugin.
- Non-goals: No production changes, deployments, release actions or automation changes.

### Done when both projects pass in order

- **First acceptance test: Element Capture.** Reconstruct the Chrome 0.6.5 and companion Community timelines against current records. Show that a source version cannot prove publication and one approved channel cannot unblock the other. Flag a stale receipt in a fixture.
- **Second project required: ultimate-tokens**, which has a GitHub release and a Figma plugin. Validate independently. Detect a mismatched artifact or stale public link and demonstrate a matching case.
- Attach sanitized evidence from both projects with revision or observation date, exact checks, expected and observed results, failures and limitations. Document any project-specific assumptions. Run every check that needs no login on both projects. A fact behind a login counts only from a dated note that the maintainer supplies. Without one it is listed as "unverified", with the exact step that would check it. The ticket closes when the maintainer has accepted that list. A fixture may prove a fault case, but never replaces the second project.

### Taken over from #739 (Chrome) and #740 (Figma), by the maintainer's decision of 2026-12-27

- `chrome-extension/references/release.md`: a read-only comparison of receipt, item ID, archive hash, manifest, source revision, dashboard state and public listing. It says which version each source can establish and covers staged rollout, old evidence and a missing archive, which is "unverified". A newer source never stands in for the submitted bytes.
- Chrome is tested on Element Capture alone. No second extension of the maintainer exists, so the general method is tested on ultimate-tokens.
- `figma-plugin/references/publishing.md`: a map from each link, artwork claim, reviewer fallback and support page to the evidence that unlocks it. "In review" under Published leaves install claims blocked, and content that does not depend on the plugin may go live.
- A fixture with a confirmed public listing names exactly the links and artwork to look at again.

## Context

Part of the Element Capture skill series alongside #737. Shared evidence format for the two publisher updates and migration handoffs. Never rebuild, upload, resubmit, publish or start a duplicate monitor.

## Acceptance criteria

- [ ] 1. A read-only skill `release-reconciliation` returns one dated table per distribution channel: source revision, build inputs, artifact digest, submission receipt, signed-in status, public installability, site links, support docs. Each value names where it was read and when. What was not read is "unverified" with the exact step that would check it.
- [ ] 2. It names each discrepancy, who owns the next step and the next safe action. A source version never proves a publication, and an approved channel never unblocks another one. Each of the two rules has a case that is red without it.
- [ ] 3. First project, Element Capture: the timelines of Chrome 0.6.5 and of the companion are rebuilt from public records. A stale receipt is flagged in a fixture.
- [ ] 4. Second project, ultimate-tokens, with a GitHub release and a Figma plugin: every check without a login runs. A mismatched artifact or stale public link is found on a changed copy, and a matching case passes.
- [ ] 5. `chrome-extension/references/release.md` holds the comparison of receipt, item ID, archive hash, manifest, source revision, dashboard state and public listing, with the version each source can establish, staged rollout, old evidence and a missing archive as "unverified".
- [ ] 6. `figma-plugin/references/publishing.md` maps each link, artwork claim, reviewer fallback and support page to the evidence that unlocks it. "In review" leaves install claims blocked; content that does not depend on the plugin may go live. A fixture with a confirmed public listing names exactly the links and artwork to look at again.
- [ ] 7. The report holds sanitized evidence of both projects with revision or date, checks, expected and observed results and limits, and the list of what stays "unverified" for the maintainer.

## Constraints

- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- In Bash calls use full literal paths, for your own files and in what you report.
- Work on throwaway clones in the scratch folder, never in the project itself. One of the two projects has a private repository: use only its public pages, and put no private content into this repository.
- No production change, upload, resubmission, publication or new monitor.
- This skill starts by itself when a request fits, so its description needs room. The maintainer approved raising the limit for the visible descriptions of `dev-tools` again. Raise it by what this skill needs and no more.
- Files: `plugins/dev-tools/skills/release-reconciliation/**`, `plugins/dev-tools/skills/chrome-extension/references/release.md`, `plugins/dev-tools/skills/figma-plugin/references/publishing.md`, `README.md`, `scripts/context_review_probes.json`, `plugins/dev-tools/skills/*/SKILL.md` (descriptions only)
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`
- Keep real project checks read-only. Use disposable copies for fault tests. Keep credentials, private paths and raw receipts out of GitHub.
- Verification: run `bash plugins/sdlc/scripts/check.sh --fast` and the skill-specific checks documented for both trials.

## Outcome

2026-12-29 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 61473543ffb9
- Changed: see commits
- Commits: 635635d T-1366: solo lane recorded; 1d7b36d T-1366: dev-tools release-reconciliation skill, store comparison and unlock map
- Check: 1 A read-only skill `release-reconciliation` returns one dated table per distribution channel: pass
- Check: 2 It names each discrepancy, owner and next safe action, and each of the two rules has a case that ...: pass
- Check: 3 Element Capture timelines of Chrome 0.6.5 and the companion rebuilt from public records, stale re...: pass
- Check: 4 ultimate-tokens: every check without a login runs, a mismatch or stale link is found on a changed...: pass
- Check: 5 `chrome-extension/references/release.md` holds the comparison: pass
- Check: 6 `figma-plugin/references/publishing.md` maps each item to the evidence that unlocks it: pass
- Check: 7 The report holds sanitized evidence of both projects and the unverified list: pass
- Deviation: loosened check approved: kim: "Advisor decides" (27 Dec). advisor review: main's old prompt list cannot pass for a new visible skill; the lane only adds its 3 required prompts (27 lines added, 0 removed); with the old list 2 of 134 jobs fail (context_review, packaging) on that one line each and 132 pass; with the lane's list both pass. kim: "Raise the limit again" (27 Dec) covers the description limit, 2,626 to 2,750.: `plugins/dev-tools/AGENTS.md`: the limit on visible dev-tools descriptions goes from 2,626 to 2,750 characters (the new description is 124, the total is now 2,750; the handoff records the maintainer's approval).
- Deviation: loosened check approved: kim: "Advisor decides" (27 Dec). advisor review: main's old prompt list cannot pass for a new visible skill; the lane only adds its 3 required prompts (27 lines added, 0 removed); with the old list 2 of 134 jobs fail (context_review, packaging) on that one line each and 132 pass; with the lane's list both pass. kim: "Raise the limit again" (27 Dec) covers the description limit, 2,626 to 2,750.: gate files: scripts/context_review_probes.json: main's own checks refused the change
- Follow-up: fix-now: evidence/element-capture.json Walkthrough video and report item 7... -> notes.md
- Follow-up: note: report item 15 store rules taken from a sub-agent's quotes: I... -> notes.md
- Follow-up: decide: report item 13 lists a fresh install as unverified, but an npm... -> notes.md
- Follow-up: decide: the ticket closes only when the maintainer has accepted the... -> notes.md
- Follow-up: note: 1366-solo-L3.md names evidence/ under the main checkout's... -> notes.md
