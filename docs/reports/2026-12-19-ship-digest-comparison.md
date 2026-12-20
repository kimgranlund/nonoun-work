# Ship digest of 2026-12-19: collected page against the hand-made page

T-1173, wave 3 of [the ship digest](../specs/ship-digest.md). The collected page is `plugins/sdlc/scripts/fixtures/digest-2026-12-19.json` (from `digest.py collect --since 2026-12-19`, read after the last tag of the day) built by the `ship-digest` skill's `scripts/build.mjs`. The hand-made page is the maintainer's release-day page as of 1.0.66 (8 releases, 76 tickets, 8 green CI runs, about $182.15 estimated, 16 learnings). Its data sits outside the repository, so its figures are quoted here, not linked.

Verdict words: "hand data wrong" means the hand-made page is wrong, "collector wrong" means `digest.py` was wrong, and "by design" means the two pages count different things on purpose.

## Figures

| Figure | Hand-made | Collected | Difference and why |
|---|---|---|---|
| Releases | 8 (1.0.59 to 1.0.66) | 8, same tags and tag times to the minute | none |
| Tickets landed | 76 | 76 | none |
| Tickets per release | 49, 8, 7, 2, 2, 3, 3, 2 | 49, 8, 7, 2, 2, 3, 3, 2, same ids | none |
| Tickets by plugin | sdlc 28, dev-tools 13, design 10, code-projects 10, context 7, brand-design 7, repo 1 | sdlc 24, dev-tools 13, code-projects 10, design 9, context 7, brand-design 7, repo 6 | Collector wrong, fixed here: titles led by a skill name (T-1141 `system-atlas`, T-1143 and T-1150 `browser-extension-verify`) fell to `repo`; they now map to the plugin that holds the skill. By design: T-1139, T-1140, T-1151, T-1153, T-1155 and T-1156 have titles that name no plugin (`gates:`, `docs:`, `check-design.sh:`, `design browser runner:`), so the rule gives `repo`. The hand page guessed a plugin from the change. Hand data wrong: T-1165 is titled `bug: design: ...`, so it is design, not repo. |
| CI runs green | 8 of 8 | 8 of 8, same run ids | none |
| CI wall time | 172 min | 172.8 min ("2 h 53 min" on the page) | By design: the hand page subtracts start and end times rounded to the minute; the collector uses seconds. |
| CI job time | 13,471 s over the 8 runs | 13,471 s | none |
| Agent cost, estimated | $182.15 | $182.17 ($182.165) | By design: the hand page sums costs rounded to the cent per ticket; the collector sums the raw `cost_usd`. Per release the two agree within $0.01. |
| Build bar start | 06:30, 09:20, 10:48, 11:50, 13:05, 16:15, 17:47, 19:59 | 2026-12-18 21:23, 09:29, 10:31, 12:15, 13:06, 16:15, 17:47, 20:03 | By design: the hand page drew "building since the last tag" from the previous CI end (06:30 was invented). The collector starts at the first `record lane` commit of the release's tickets (plan gap 2). For 1.0.59 that commit was the evening before, so the bar is cut at midnight and labelled with its start. |
| Learnings | 16 | 129 candidates; 16 shown as cards, 113 left out and listed | By design: the collector proposes every record-backed candidate: 83 NOTES.md lines, 21 Still UNVERIFIED lines, 21 follow-up issues, 3 verifier fail-then-pass records, 1 CI long pole. The page groups them and shows 3 per status and kind. See the next table. |
| Open learnings | 6 | 105 | By design: most NOTES.md lines and Still UNVERIFIED lines carry no fix, so they stay `open`. |
| Learnings not public | not marked | 3 (`public: false`) | Hand data wrong, fixed in the contract: the hand page pointed learning 2 at `T-1161 verifier-L1.md` and learning 7 at `runs.jsonl`, both git-ignored. The collector now sets `public: false` for evidence under a path git ignores, and the page says "not public". |
| Unknown fields | none shown | 47 paths in `unknown[]` | By design: 42 are local-check seconds (24) or shas (18) that a Verification row does not hold as one value. 4 are the merge sha and landing time of T-1142 and T-1167, which had no `Merge lane/` commit. 1 is `learnings.report_signals` (no `report.py` snapshot that day). |

## The 16 hand-made learnings

| n | Hand-made learning (short) | Collected | Verdict |
|---|---|---|---|
| 1 | Verifiers skipped plan-gate lines | none | By design: from the factory log only; the plan counts a lesson only once a session writes it to NOTES.md. |
| 2 | T-1161 verifier failed for a missing results comment | none | Records wrong, filed as T-1176: the resumed verifier rewrote `verifier-L1.md` as a pass and `runs.jsonl` holds one row, so no fail record is left to read. |
| 3 | Six issues closed without a results comment | #350 and #351 as follow-up issues, not this observation | By design: no record source says a comment is missing. |
| 4 | Releases drew 1 to 3 Codex follow-up issues | 21 issue candidates, one per issue | By design: one candidate per issue; the hand page grouped them. |
| 5 | Design browser job is the CI long pole | "CI job design-browser took over half the run in 8 of 8 runs (1100 to 1507 s)" | Match |
| 6 | The first release carried 49 tickets | the numbers and compare sections | By design: a release figure, not a record-backed learning. |
| 7 | Two tickets cost a third of the 1.0.59 spend | none | By design: a cost outlier is not one of the plan's six sources. |
| 8 | The heavy-load failure behind T-1162 was never reproduced | NOTES.md line and the 1.0.63 Still UNVERIFIED line | Match (two candidates) |
| 9 | A backup push failed once | none | By design: factory log only. |
| 10 | Landing T-1163 stopped on the Files: line | none | By design: factory log only. |
| 11 | Two 1.0.64 follow-ups asked for live host evidence | issues #366 and #367 and the two 1.0.64 Still UNVERIFIED lines | Match (four candidates) |
| 12 | The plugin-root path is not expanded in an output style | the 1.0.64 Still UNVERIFIED line and issue #366, fixed by T-1166 | Match |
| 13 | Landing T-1166 hit a merge conflict with T-1168 | none | By design: factory log only. |
| 14 | A verifier made 4 paid live calls | none | By design: the 1.0.65 report's "Live probe spend" section is not a Still UNVERIFIED line. |
| 15 | The feedback modules share less than planned | none | By design: the T-1169 measure note is in the plan, not NOTES.md, and #369 is T-1169's own issue, which the source skips. |
| 16 | The design changelog has no 0.15.0 or 0.15.1 section | none | By design: a hand observation with no record. |

Four of the 16 have a collected match (5, 8, 11, 12). Eleven are by design: their only source was the factory log, a hand reading, or a figure the page already shows (6). One (learning 2) is a records gap, filed as T-1176.

## Page checks on the real fixture

- Overflow at 390 px: a 117-character unbroken token in a learning title widened the page to 611 px. The page now sets `overflow-wrap: anywhere`. The skill's check opens every `<details>` and measures the real fixture and an in-memory long-token input in Chromium and WebKit, light and dark. A control removes the rule and must fail.
- Learnings: 129 candidates give 16 cards in 6 groups of status and kind. The line under the heading says 113 were left out, and they are listed without a form. The clock pins and the form data match the cards.
