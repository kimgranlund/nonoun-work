---
doc-type: report
date: 2026-12-31
---
# What closed ticket folders cost

[U] Keep the folders for now. Removing them would leave 998 tickets without a GitHub issue or a record in the checkout.
The local plan and dependency checks also need records that a GitHub issue alone cannot replace.
If checkout size becomes a constraint, test a single indexed archive before retiring individual paths.

## Which records have another home?

[V] At `ad16a4c5ff7038ef96d9804190a8e4f34ea3c2c0`, I grouped `git ls-tree -rl HEAD` paths under `docs/work/` by the dotted four-digit folder prefix.
Each of 1,553 handoffs had a unique ID matching its folder. Front matter gave 1,522 done and 31 dropped.
The folders account for 1,895 of 6,802 files (27.9%). Besides the handoffs, 208 folders have a skip record and 134 have a verifier result.

| GitHub match on 2026-12-31 | Closed folders | What a fresh checkout could recover from issues |
| --- | ---: | --- |
| Ticket issue | 554 | Ticket metadata through the GitHub store |
| Plain issue only | 1 | T-1054 links to #194. It records background and lacks the ticket ID and label. |
| No issue | 998 | No issue record for 967 done and 31 dropped tickets |

[V] I paged the repository issues endpoint with `gh api --paginate`, both states, 100 per page, oldest first.
I excluded pull requests and counted 985 distinct issues. The 595 ticket IDs agreed across title prefixes, ID labels and body headers.
A separate query with the ticket label returned the same IDs. I joined them to the handoffs and cross-checked all 555 local issue numbers.
The 554 ticket matches were closed. The remaining issue number led to the plain issue above.
Thus 999 folders lack a corresponding *ticket* issue. A mention, source reference or pull request does not count as an issue record.
I did not compare outcome text for completeness. Earlier commits would still contain all the files after an ordinary deletion.

## Cost in copies

[V] I unpacked two Git archives of that tree on Linux. The first copy reproduced the original tree ID.
I omitted only the 1,553 dotted folders in the second copy. I committed each snapshot once and repacked with one thread.
I used Git 2.56.1, Python 3.12.14 and a local overlay filesystem.

| Measure | With folders | Without folders | Difference |
| --- | ---: | ---: | ---: |
| Tracked paths | 6,802 | 4,907 | 1,895 |
| Fresh clone pack bytes | 121,166,502 | 118,110,136 | 3,056,366 |
| Closed file bytes | 6,625,501 | 0 | 6,625,501 |
| Closed files and directories, allocated bytes | 16,945,152 | 0 | 16,945,152 |

I measured the single pack in each fresh clone in the first two pairs. I excluded indexes and redundant source packs.
I summed file lengths and 512 times the block count from `stat` for the closed paths, including directories only in the allocation.
The original repository held 1,754 distinct closed file blobs. Summing `%(objectsize:disk)` once per blob with `git cat-file --batch-check` gave 1,587,344 bytes.
Existing delta bases and packing differ. Removing files in a new commit would preserve historical objects.

[V] I timed each process with `time.perf_counter()` across four pairs and reversed the order each pair.
Each trial used a fresh local clone. The clone omitted checkout, so the next command measured materializing the files separately.
I ran the scripts from `plugins/sdlc/scripts/` with Python in the resulting checkout.
The issue check replayed six pages of the 595 ticket issues through a read-only substitute for `gh`.
It retained front matter, labels, state, number, title and URL. No clock includes GitHub latency.

| Command | With, median seconds (range) | Without, median seconds (range) |
| --- | ---: | ---: |
| `git clone --no-local --no-checkout` | 3.119 (2.522 to 3.495) | 2.660 (2.302 to 3.338) |
| `git checkout -f HEAD` | 1.198 (1.101 to 2.314) | 1.018 (0.679 to 1.647) |
| `git worktree add --detach PATH HEAD` | 1.715 (1.130 to 1.976) | 1.427 (0.783 to 2.134) |
| `docs_check.py` | 2.810 (2.686 to 3.126) | 2.718 (2.312 to 4.122) |
| `tickets.py blockers` | 0.696 (0.571 to 0.931) | 0.637 (0.508 to 0.720) |
| `tickets.py inventory --days 365` | 2.661 (2.321 to 2.877) | 1.411 (1.181 to 1.692) |
| `tickets.py check` | 1.422 (1.159 to 1.777) | 0.748 (0.675 to 0.909) |

[V] All 56 commands exited 0. Both blocker lists said none.
The inventory fell from 1,043 to 26 rows and the issue check from 1,594 to 595 tickets.
The document check reported zero errors in both cases. Warnings fell from 61 to 14.
[U] Checking fewer records explains part of the gain. The Git and document time ranges overlap.
Four local pairs with uncontrolled caches cannot predict remote clones, full history transfers or a stable speedup.

## What a successful check missed

[V] I compared the results of `rename_refs.link_report` against the link baseline in both snapshot repositories.
The original 64 distinct broken pairs matched the baseline. The reduced copy had 18 pairs, including four new breaks, and left 50 stale exceptions.
The first refusal from `verify_scope.link_problem` named T-0618. It returned no problem with the folders present.

[V] I queried `plan_done.ticket_index` and `steps.subject_met` with the same state root in both copies.
The index fell from 1,579 entries to 26. T-0485 (no issue), T-1054 (plain issue) and T-1551 (ticket issue #1104) all went missing.
All three changed from met to unmet. Open T-1599 remained present and unmet in both copies.

## What reads the closed folders

[V] Line numbers refer to the measured commit. The search covered tracked scripts and Markdown, including hidden paths.
I matched actual folder names, resolved relative links and followed the calls from ticket discovery and work root scans.
The tables group calls by their effect. [U] Effects are code readings except where a comparison confirms them.
A command taking any file as input counts only if it treats that file as a ticket or record.

### Scripts

Bare filenames in this table start at `plugins/sdlc/scripts/`.

| Reader and line | Effect of removing the folders |
| --- | --- |
| `tickets.py` 577-589, 1252, 1560, 1688, 2474-2519, 3439, 5375, 5458-5461, 5488-5506 | Local and branch scans lose status, IDs and recent outcomes. The merged check and roadmap can recover closed issue metadata. The blockers scan reads then skips closed records. |
| `ticket_issues.py` 124-139 | Only issues labelled ticket enter that recovery path. A plain issue cannot restore a ticket. |
| `plan_done.py` 56-76 and `steps.py` 3199-3214 | Local plan steps lose matches by ID or slug. A completed dependency or provided capability can look unmet. |
| `redck.py` 77-96, `specgate.py` 125-145 and `results.py` 429-434, 972 | Replaying a red check or checking a solo report against criteria requires a readable handoff at the supplied path. |
| `fanout.py` 950, 1828, 1862, 1904-1905, 2219 | Local lookup loses records. Landing uses the closed copy to preserve results and distinguish a stale open twin. |
| `lane_shared.py` 462, 495-502, `lane_claims.py` 364, `lane_view.py` 74-82, 95, 169 | Status, verdict and changed ticket files may disappear. A finished lane without changes can look unfinished. |
| `lane_opening.py` 130, 239, 331, `lane_ready.py` 250, `lane_landing.py` 478, 930, `lane_closing.py` 417, 813, 963 | Local lookups and checks across trees lose evidence of prior closure. New open handoffs still resolve. |
| `onboard.py` 1892, 2000, 2441, 3277 and `migrate-worktrees.sh` 179 | Detection, router generation and migration see fewer tickets. A repository with only closed tickets could appear empty. |
| Repository `scripts/file-tickets.py` 217-228 and `scripts/settle-prs.py` 40-48, 106, 161 | A slug used only locally loses its duplicate guard. Settlement requires one matching folder even when an issue exists. |
| `board.py` 293, 326, 377, 389 and `fleet_status.py` 781, 805 | Lose the status that distinguishes completion from an active or stale board row. |
| `report.py` 966-979 and `digest.py` 264-271, 799 | Recent completions with run times disappear. Release entries lose local handoff detail. |
| `order.py` 110-129, `dispatch.py` 1064, 1076, `budget.py` 86-93, `verify_scope.py` 270 | Runtime records may survive without a parent handoff. Closure, budget and skip checks can lose that context. |
| `fleet_collect.py` 257, 317, 349, 679, 775-779 and `solo_stats.py` 126, 151-158, 168-169 | The fleet loses criteria, lane and plan review data. Solo work can lose its closed classification and verification history. |
| Repository `scripts/ticket-costs.py` 207-210, 235-241 and `footprint.py` 39-46 | Runtime rows can lose size and criteria. Folder totals no longer include the tracked files. |
| `plugins/sdlc/scripts/traces/ingest.py` 72, 83, 107, 123, 153, `plugins/sdlc/scripts/traces/sources/tickets.py` 28-32 and `proposals.py` 231, 289-304 | Traces lose ticket associations and status. Proposal mining loses any verifier evidence that existed only here. |
| `plugins/sdlc/scripts/traces/store.py` 111, `plugins/sdlc/scripts/traces/sources/results.py` 46, `plugins/sdlc/scripts/traces/detectors/plan.py` 168, `plugins/sdlc/scripts/traces/detectors/escalation.py` 268, 336, `plugins/sdlc/scripts/traces/detectors/hygiene.py` 300 and `plugins/sdlc/scripts/traces/rerun.py` 91 | Where trace rows refer to those paths, cached inputs change and plan reviews, ticket checks or rerun criteria lose their source. |
| `cite_check.py` 48, 91, 108 | Resolving a numbered citation by filename loses the deleted candidates. |
| `inventory.py` 105, 184 and `docs_check.py` 275, 359-365, 405 | Inventory includes fewer documents with `--include-sdlc`. Schema and link checks stop seeing historical records. |
| `rename_refs.py` 164-193, `check.py` 1213-1218, 1259-1263, `verify_scope.py` 121-139 | The tracked link scan changes. The repository check rejects both new broken links and stale exceptions. The verifier shortcut tests new breaks. The product name scan reads but exempts closed paths. |

The open task sweep skips hidden folders (`task_paths.py` 108). The plan lint glob at `plan_check.py` 375 also skips hidden directories.
Neither replaces the archived lookup in `plan_done.py`.

### Documents

[V] The two reports in the first row link directly to handoffs. Other rows identify path references, rules and commands that rely on the records.
A ticket ID alone, an old path under a different root or a test fixture does not read this checkout.

| Document and line | What changes |
| --- | --- |
| `docs/reports/2026-10-19-release-0-25-0.md` 3 and `codex-live-evidence.md` 60 | Four links lose targets for T-0618, T-0485, T-0486 and T-0487. |
| `broken-links-allowlist.md` 11-60 | Rows for vanished source files become stale. |
| Evidence record 0001, lines 11 and 15, and record 0012, line 11 | Three literal references to closed handoffs for T-0215 and T-0815 would need the old commit. They are plain text, so the link check misses them. |
| Clarification prompts 01 through 08, line 3 of each | Their source paths would go stale. The prompts still contain their own inputs. |
| `docs/specs/sdlc/cascade-guard.md` 13, 190, `docs/specs/sdlc/cost-control.md` 34, 209, `docs/archive/light-merge-lane.md` 55, 95, `docs/work/NOTES.md` 984 and `2026-12-14-fleet-retro.md` 18 | Readers following literal paths need the old commit. Historical descriptions remain readable. |
| `AGENTS.md` 43, `docs/work/by-hand.md` 37-43, `docs/references/sdlc-internals.md` 91-95 and `docs/specs/doc-standards/work-items.md` 63 | Retention and issue recovery guidance would need an archive rule. |
| `docs/specs/sdlc/plan-doc-executor.md` 130, `docs/specs/sdlc/design.md` 119, 148, 214 and `docs/specs/ticket-stages/design.md` 93, 102 | The local completion lookup, regression examples and layout assume closed records remain accessible. |
| `docs/kpi/005-solo-first-pass-rate.md` 11, 17, 20, `docs/references/sdlc-internals.md` 153, 157, 165, 183 and `2026-12-30-checks-per-ticket.md` 9 | Repeating the measurements can change the population or the available fields. |
| `plugins/sdlc/skills/handoff-format/SKILL.md` 38, 65, its `plugins/sdlc/skills/handoff-format/references/ticket-fields.md` 7, `plugins/sdlc/skills/ticket/SKILL.md` 47, 64-65 and `plugins/sdlc/skills/fanout/SKILL.md` 28, 66 | Close, inventory and reference rewriting assume the dotted destination survives. |
| `plugins/sdlc/skills/run-plan/references/run-rules.md` 22, 28, `plugins/sdlc/skills/report/references/record-schema.md` 12, `plugins/sdlc/skills/fleet-status/SKILL.md` 28 and `plugins/sdlc/skills/fleet-retro/SKILL.md` 28 | Resume, completion timelines and fleet reports inherit the lookup and measurement gaps. |

## Options for the maintainer

[U] These are alternatives. This study changed no ticket, issue or command.

| Choice | Saving | Loss or prerequisite | Way back |
| --- | --- | --- | --- |
| Leave it | No storage saving. Avoid conversion and preserve offline checks. | Each checkout still allocates about 17 MB here and scans the records. | Keep the present layout until another option passes the same controls. |
| Keep only folders without a ticket issue | Drop 633 tracked files across 554 folders, or 2,266,253 file bytes, by summing lengths for the matched IDs. | Even matched IDs disappear from local readers. Compare outcomes and preserve skip and verifier files before relying on issues. | Revert the removal commit and check ID and file counts. |
| One versioned archive with an ID index | Replace 1,895 files with two, saving 1,893 paths. Byte and timing savings depend on compression and lookup design. | Add local readers for IDs, outcomes, skips and verdicts. Provide a way to follow old links. Updates can conflict in one file. | Restore the folders from the source commit, recover later closures from the archive and compare file hashes before switching back. |

The first option keeps all current lookups working. For the archive option, require the same plan matches and link results before comparing speed again.
