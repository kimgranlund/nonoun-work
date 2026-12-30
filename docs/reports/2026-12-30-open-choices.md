---
doc-type: report
---

# Eight questions for the maintainer, 30 December 2026

I recommend keeping 29 choices and opening three small repair tickets. The other 23 choices need eight answers. A is my recommendation each time. A reply like `1A 2B 3A 4A 5A 6A 7A 8A` would settle the round. No answer authorizes a purchase or a post.

[V] I counted every “a choice” row in [SDLC](2026-12-30-open-notes-sdlc.md) (S), [design](2026-12-30-open-notes-design.md) (D) and [the rest](2026-12-30-open-notes-rest.md) (R). The number after each letter identifies the original note in that report. I checked the cited files at `3d961426e`. Paths start at the repository root. Evidence describes the files. Recommendations and predicted effects [U] await a decision.

## Questions

### 1. How much control should authors have over the evidence used to judge their work?

- **A. Separate the roles.** Freeze the starting revision before work begins. Authors can correct their own work. Independent verdicts need a fresh review. Count only explicit verdicts and responses. Let a moderator route anonymous comments so the chair can judge without knowing who wrote them.
- **B. Keep today's discretion.** Authors can choose an earlier starting point, which can make a fix look necessary. The chair can trace comments to their authors. Keep the same restrictions on verdicts and responses.

[V] S24 already limits corrections to three working roles in `plugins/sdlc/scripts/dispatch.py` (RERECORD_ROLES). S58 still accepts an earlier ancestor in `plugins/sdlc/scripts/steps.py` (base_sha). S1780 excludes informal passes in historical counts under `plugins/sdlc/scripts/results.py` (recorded_verdict). D1772's “unchanged” alone cannot establish a change under `plugins/brand-design/scripts/calibration_check_deliberation.py` (DEFENCE). D1814's chair can link claims to participants through `plugins/brand-design/scripts/council_codex.py` (participants_by_handle).

### 2. How far should automatic checks go when a change could hide a defect?

- **A. Extend checks where evidence can disappear.** Flag deleted assertions even inside surviving tests. Exercise a real daily report in the browser too. Users get more warnings and longer checks.
- **B. Keep present coverage.** Users get quicker feedback but must inspect changes inside tests and request the extra browser run themselves.

Both keep proof for generated agent settings and protect commands that judge other files. Replacing the program under test with its old version could test the wrong program.

[V] S2062 describes missed removals in `plugins/sdlc/scripts/loosened.py` (line 32). D1999's real day runs separately under `@digest-day` in `plugins/design/AGENTS.md`. S1873's proof rule in `plugins/sdlc/scripts/results.py` (line 511) covers generated settings. R2068's distinction appears in [the protected files example](../planning/sdlc/write-areas.md) (T-1298).

### 3. When can another worker take over files reserved by a finished branch?

- **A. Require a clear handover.** Keep even finished workspaces while file claims remain. After a merge that rewrites history, users must explicitly close the workspace before others can take over.
- **B. Allow automatic cleanup.** Keep today's exception for finished tickets and accept a verified merged pull request for the exact branch tip and target to release reservations early. Users wait less but can lose a workspace they expected to revisit.

Both require a real workspace folder and count only changes delivered beyond the target branch. Equal files alone cannot establish a merge.

[V] S1984's exception applies with write areas enabled in `plugins/sdlc/scripts/lane_closing.py` (active). S2226 and S2227 concern squash and rebase in [workspace guidance](../../plugins/sdlc/references/worktrees.md) (lines 261 and 376). S1937 rejects symbolic links in `plugins/sdlc/scripts/lane_opening.py` (line 401). S2033 excludes resolutions identical to the target in `plugins/sdlc/scripts/lane_claims.py` (lane_paths).

### 4. Should unfinished housekeeping stop the next ticket operation?

- **A. Keep the completed result and warn.** Users can retry cleanup or refresh the project list separately. Releasing an already free GitHub ticket succeeds. A local file still reports the missing claim so a mistaken release is visible.
- **B. Stop automation on every incomplete step or missing claim.** Users must inspect the warning and confirm what already happened before continuing. A closed issue stays closed.

[V] S1668's failed cleanup leaves the issue closed in `plugins/sdlc/scripts/ticket_issues.py` (c_close_claim_ref). S2279 gives a refresh command in `plugins/sdlc/scripts/tickets.py` (write_roadmap). R1669's two release paths differ there at lines 2413 and 2759.

### 5. Who may use time reserved on a shared computer?

- **A. Only the booking session.** Keep the four-hour limit and seven-day advance window. Other workers must wait even if they can see the booking number.
- **B. Keep transferable bookings and the same limits.** A helper can start immediately, but any waiting session can use the displayed number.
- **C. Limit bookings to two hours starting within a day, for the booking session alone.** Other users wait less per booking. Long jobs need more coordination.

[V] S2427 and S2428 come from `plugins/sdlc/scripts/gate_lock.py` (quiet_own, quiet_note, QUIET_MAX_S and QUIET_AHEAD_S). Only jobs using the scheduler participate.

### 6. Who chooses the model for a design review?

- **A. Keep the caller's choice.** Users can predict which model runs and keep their existing spending preferences.
- **B. Ask for a separate model before each review.** Users can trade price against review depth but face another prompt and potentially higher charges.

[V] D2079's [reviewer definition](../../plugins/design/agents/design-reviewer.md) specifies tools and leaves the model unset. No price or quality comparison ran.

### 7. How should users confirm which brand material is safe to reuse?

- **A. Keep the current safeguards.** Users move aside changed older copies whose ownership cannot be proven. A plugin's own bundled material works quietly. Outside overrides still warn.
- **B. Require confirmation for bundled material outside the project too.** Users see the source even for intentional sharing, at the cost of repeated warnings. Keep the protection for old copies.

[V] D1736's ownership checks appear in `plugins/brand-design/scripts/brand_stamp.py` (_not_ours). D1751's bundled exception already exists in `plugins/brand-design/scripts/brand_corpus_mcp.py` (_bundled). The warning described in the original note concerned earlier behavior.

### 8. Should the assistant suggest asking other projects for feedback?

- **A. Wait for a direct request.** Users control when an issue is drafted and approve its text and destination before publication.
- **B. Suggest the option when another project has relevant experience.** Users may discover useful evidence sooner but receive an extra prompt. Drafting still requires a request and posting still requires approval.

[V] R2151's [input request procedure](../../plugins/dev-tools/skills/input-request/SKILL.md) disables automatic invocation and requires approval before filing.

## Repair proposals

| Note | Proposed ticket and acceptance test |
| --- | --- |
| S32 | Clarify the empty status message in `plugins/sdlc/scripts/dispatch.py` (status). With only a solo run, explain that the list covers attempt files and point to the run history. With an attempt, preserve its status. |
| S1781 | Mark the historical change in pass counts. Add a note beside the statistics from `plugins/sdlc/scripts/solo_stats.py` explaining the stricter validation in `plugins/sdlc/scripts/results.py` (recorded_verdict). Show the warning with old headed reports and leave verdicts unchanged. |
| S2125 | Explain locked workspaces in [cleanup guidance](../../plugins/sdlc/references/while-work-runs.md). Show a preview with one locked and one removable workspace. Name the explicit close step for the former and preserve all safety checks. |

## Keep as it is

Each row gives the evidence location [V] and why I would keep the behavior [U].

| Note | Location | Reason |
| --- | --- | --- |
| S375 | `plugins/sdlc/scripts/tickets.py` (ROUTER_SUPERVISOR_LINE) | The pointer makes an ignored watcher folder discoverable. |
| S652 | `plugins/sdlc/scripts/onboard.py` (_remove_paths) | Restricting removal to managed files preserves project settings and messages. |
| S1339 | `plugins/sdlc/scripts/digest.py` (plugin_of) | Matching the first title segment against installed names recovers plugin attribution without guessing. |
| S1411 | `plugins/sdlc/scripts/onboard.py` (lines 24–32) | Factory mode supplies a default without requiring Claude settings on Codex. |
| S2343 | `plugins/sdlc/scripts/records.sh` (line 18) | Using Python for project settings avoids a second shell parser that could select a different folder. |
| S2665 | `plugins/sdlc/scripts/onboard.sh` (line 21) | Only the interactive shell repeats the prompt. A direct Python call handles one answer. |
| D476 | `plugins/design/skills/ui-geometry/SKILL.md` (line 69) | The half-height limit and its consequence already explain what to measure. |
| D1716 | `plugins/design/skills/fill-worksheet/assets/worksheet.js` (line 322) | Normalized text determines the cursor position. A substitution with identical visible results need not fail. |
| D1821 | `plugins/brand-design/scripts/roster_check.py` (lines 537–540) | The earlier refusal gives the malformed entry a more specific explanation. |
| D1822 | `plugins/brand-design/scripts/roster_check.py` (line 594 and _load) | The early missing-file message includes the role and handle, useful when several files are missing. |
| D1992 | `plugins/brand-design/skills/check-brand-rubric/references/short-rubrics.md` (line 22) | A blocker already tells users they cannot ship. A second verdict could conflict. |
| D2248 | `plugins/design/skills/ui-anatomy/references/page-check.md` (line 92) | The separate list names covered rules and leaves gaps easy to scan. |
| D2315 | `plugins/design/CHANGELOG.md` (T-1328) | The existing release note describes the structural migration. The component records own the state lists. |
| D2377 | `plugins/design/skills/ui-iconographer/references/family.template.json` (lines 88 and 106) | One drawing decision preserves a single outcome while reviews record size differences. |
| D2438 | `plugins/design/skills/explore-variants/references/handover.md` (line 49) | Endpoints, initial value and form changes capture distinct appearances without duplicate pictures. |
| D2572 | `plugins/design/skills/explore-variants/references/review.md` (line 14) | Showing both existing versions lets the person challenge the reviewer's preference. |
| D2600 | `plugins/design/skills/svg-figure-authoring/scripts/rules.mjs` (line 94) | An invalid exception still raises a finding and suppresses nothing. The drawing helps users diagnose it. |
| D2670 | `plugins/design/skills/ship-digest/scripts/build.mjs` (independent) | An unreadable row already gets a distinct label. Missing evidence alone cannot establish failure. |
| D2672 | `plugins/design/skills/ship-digest/SKILL.md` (lines 44–45) | The collector discloses older items so users can widen the period deliberately. |
| R611 | `plugins/dev-tools/skills/app-as-cli/references/policy-gate.md` (line 92) | An action declares the gesture it needs and the host supplies the capability. Both sides are explicit. |
| R971 | `plugins/context/skills/system-atlas/references/capability-maturity.md` (worked example) | The example teaches how to revise a claim when evidence disappears. It makes no runnable guarantee. |
| R977 | `plugins/dev-tools/skills/app-as-cli/SKILL.md` and `plugins/dev-tools/skills/claude-code-projects/SKILL.md` (descriptions) | Both name their tasks directly. Exact quotation adds no new task. |
| R1022 | `plugins/dev-tools/skills/port-zombie-sweep/scripts/owned_servers.py` (line 70) | The example already closes the listener explicitly. Testing the released socket measures the effect users need. |
| R1508 | `plugins/dev-tools/skills/port-zombie-sweep/scripts/owned_servers.py` (line 276) | Process numbers and command hints help users identify targets before acting. No live sweep ran. |
| R1977 | `scripts/skill-independence.json` (council) | Critic creation shares the council rules and ships with them under the recorded T-1289 decision. |
| R2429 | `plugins/sdlc/scripts/gate_lock.py` (QUIET_BINDS) | Listing only scheduled jobs states what the reservation can actually control. |
| R2471 | `plugins/dev-tools/skills/model-gateway/kit/ours.ts` (line 47) | Optional cancellation lets users stop a call without changing existing callers. |
| R2486 | `plugins/design/skills/fill-worksheet/assets/worksheet.js` (allowedOf) | Showing valid values helps users meet the existing constraint. Counting page elements misses that benefit. |
| R2605 | `plugins/sdlc/scripts/messages.py` (line 2133) | The summary identifies excluded project rules so readers know which checks remain separate. |
