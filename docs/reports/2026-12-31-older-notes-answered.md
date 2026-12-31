---
doc-type: report
---

# Which older notes have answers?

[V] Of 114 older questions, 79 have answers, 21 still need a decision and 14 lack enough evidence.
Adding ticket links to the settled notes reduced the open follow-ups from 136 to 57.

## What counted

I read [Notes](../work/NOTES.md) at `8de7d4b3c` from line **2212** back to **1339**.
These are the first and last unlinked questions above line 2226, where the [previous review](2026-12-30-open-notes-answered.md) stopped.
All 114 fit under the limit of 120. No older group remains to read.
A ticket marker counts even when a comment follows it, as in the earlier triage entries.

[V] The earlier total of 140 fell by four before this review. The diff from `e8d121a75` to `8de7d4b3c` adds links to T-1585, T-1586, T-1588 and T-1589.
This command counts the whole list with the roadmap reader’s patterns, including any source fixes, and separately selects older questions.

```sh
python3 -B - <<'PYTHON'
from pathlib import Path
import subprocess, sys
sys.path.insert(0, "plugins/sdlc/scripts")
import tickets

notes = Path("docs/work/NOTES.md")
for rev in ("8de7d4b3c", "HEAD"):
    lines = subprocess.check_output(["git", "show", rev + ":" + str(notes)]).decode().splitlines()
    open_lines = [i for i, s in enumerate(lines, 1)
                  if tickets.FOLLOW_RE.fullmatch(s.rstrip()) and not tickets.ROUTED_RE.search(s)]
    older = [i for i in reversed(open_lines) if i < 2226 and lines[i-1].startswith("- decide:")]
    print(rev, len(open_lines), "open,", len(older), "older")
    if rev == "8de7d4b3c":
        print("first", older[0], "last", older[-1])
PYTHON
```

## Findings by line

[V] identifies an implementation, documented result or decision in the cited commit. For personal acceptance I used only the maintainer’s words in [Decisions](../work/DECISIONS.md) or a ticket outcome.
[U] identifies the person who can decide or the evidence still missing. I did not repeat historical runs.

| Line | Result | Answer or next step |
| ---: | --- | --- |
| 2212 | settled | [V] Automatic routing lists solo, lean and full. The user can request fix. T-1549 (`dfda6393e`) |
| 2211 | settled | [V] The glossary check skips indented code blocks and spans that cross lines. T-1470 (`176238fb9`) |
| 2205 | settled | [V] Fanout help explains why a build runs again before an uncovered later gate. T-1470 (`176238fb9`) |
| 2198 | settled | [V] Paired HTML examples show two combobox roles and the corrected single owner. T-1467 (`969863a2e`) |
| 2197 | settled | [V] The radio example links to the relevant range in Chromium source. T-1467 (`969863a2e`) |
| 2196 | cannot tell | [U] The Chromium citation cannot establish Tab and arrow behavior in Firefox and WebKit. Focus settings and observations are missing. |
| 2187 | still open | [U] The code-projects maintainer can name the reviewer when Fable builds a Deep change. T-1464 covers Opus-built workflow changes. |
| 2186 | settled | [V] Both instructions point the pickup prompt to the brief for unfinished work. T-1464 (`25cb7b76e`) |
| 2181 | settled | [V] The lexicon is the one word list. The taxonomy and ontology use its words. T-1309 (`8786ff253`) |
| 2172 | settled | [V] Landings without a ticket gained the six missing checks and recovery rules. T-1331 (`238d8d830`) |
| 2167 | settled | [V] Selector tests require the migration job for lane modules. T-1315 (`1eae15d04`) |
| 2159 | settled | [V] The actual move of FIELDS and AGENTS in T-1305 raised no warning on replay. T-1519 (`9e307725f`) |
| 2151 | settled | [V] [Decisions](../work/DECISIONS.md#L46) says “Only when you ask” for input requests. T-1518 (`79e3274f4`) |
| 2145 | settled | [V] Shard validation rejects an empty full test list. T-1315 (`8c49e37bc`) |
| 2144 | settled | [V] Skipping an area failed discovery with six unreachable cases. T-1315 also rejects an empty list. T-1515 (`0712de0da`) |
| 2143 | settled | [V] Moving a table into the package passed. Removing one row after the move raised a warning. T-1515 (`0712de0da`) |
| 2134 | settled | [V] Release checks for other claims on a shared source issue before removing its label. T-1330 (`6ceb6db53`) |
| 2133 | settled | [V] Lane commands relay ticket warnings and the issues left open after closure. T-1330 (`6ceb6db53`) |
| 2125 | settled | [V] Cleanup guidance explains why a locked lane stays and how to close it by name. T-1529 (`a74ea4d9f`) |
| 2124 | settled | [V] Factory instructions skip bulk cleanup if the preview includes another potentially active session. T-1461 (`56dd03b6c`) |
| 2123 | settled | [V] Writers stay out from verification through finish. A fix requires another check. T-1473 (`a275574f0`) |
| 2110 | settled | [V] Changing dispatch alone selects the hook selftest. T-1462 (`885e4379b`) |
| 2103 | still open | [U] The SDLC maintainer can decide whether direct, Codex and fanout launches need the same deletion advice as solo subagents. |
| 2102 | settled | [V] Recording the solo run now removes its scratch folder. T-1318 (`2f6cfa97a`) |
| 2092 | settled | [V] The maintainer guide links the reader change record and explains the shell inspection limit. T-1464 (`25cb7b76e`) |
| 2080 | cannot tell | [U] No installed-host transcript shows the design reviewer starting and expanding the plugin root. |
| 2079 | settled | [V] [Decisions](../work/DECISIONS.md#L44) says “Whoever starts it” sets the review model. T-1518 (`79e3274f4`) |
| 2078 | settled | [V] Agent and access-list edits select packaging checks. T-1315 (`1eae15d04`) |
| 2077 | settled | [V] The protected files include the access checker and its agent list. T-1339 (`90baaedb8`) |
| 2073 | settled | [V] A new case seeds a previous pass and requires a fresh refusal on the first gate. T-1528 (`b371566a6`) |
| 2072 | settled | [V] The factory guide names the protected gate files alongside the landing command. T-1473 (`a275574f0`) |
| 2071 | settled | [V] Removing protected gate paths now triggers a warning. T-1447 (`829ce1b69`) |
| 2068 | still open | [U] The SDLC maintainer can clarify whether commands run as test subjects count as judges under criterion 8 of T-1298. |
| 2066 | still open | [U] The SDLC maintainer can decide whether to protect the task path checker. The plan checker already matches a protected pattern. |
| 2062 | settled | [V] The ticket outcome stopped the trial after its only new warning proved false. Inner checks still need review. T-1531 (`bd0a75cc7`) |
| 2053 | settled | [V] Recording a changed verifier report again now fails. T-1314 (`2e1f5807d`) |
| 2042 | settled | [V] The fast gate runs the packaging selftest. T-1315 (`1eae15d04`) |
| 2034 | settled | [V] Settlement skips the second gate when only the allowed ticket records changed. T-1303 (`52ec38c94`) |
| 2033 | still open | [U] The SDLC maintainer can decide whether a conflict resolved exactly like main should still count toward the lane’s claims. |
| 2032 | settled | [V] With write areas enabled, manual resolutions face protected checks before settlement. T-1311 also checks scope. T-1527 (`5d233033a`) |
| 2031 | settled | [V] Finish explains how to commit a resolved merge without discarding the work. T-1311 (`c9df47ce3`) |
| 2024 | settled | [V] Changing either voice skill selects the shared copy check. T-1293 (`b9ff493a0`) |
| 2023 | settled | [V] The voice checker rejects identical opposing examples and conflicting rules on any named surface. T-1463 (`55cd4457a`) |
| 2022 | settled | [V] The warning option preserves full forms such as “Do not” in safety text. T-1463 (`55cd4457a`) |
| 2021 | settled | [V] Writing advice withholds inaccessible replacements such as “click”. T-1463 (`55cd4457a`) |
| 2011 | settled | [V] A Codex verifier records the lane commit before the review starts. T-1474 (`5540c1581`) |
| 1999 | settled | [V] A separate browser run checks the recorded digest day. T-1535 (`b6c142b1a`) |
| 1992 | still open | [U] The brand-design maintainer can decide whether short rubrics need a release verdict in addition to the blocker rule. |
| 1984 | settled | [V] Sweep keeps lanes with path claims even after a ticket closes. [Decisions](../work/DECISIONS.md#L41) says “Clear handover”. T-1532 (`621f45130`) |
| 1977 | still open | [U] The brand-design maintainer can decide whether the critic generator and fact skills must remain in the council unit. |
| 1976 | settled | [V] Both plugin guides link the independence rule for skills within the same plugin. T-1464 (`25cb7b76e`) |
| 1975 | still open | [U] The design maintainer can decide how to check peer imports supplied through command arguments to the style proof. |
| 1961 | settled | [V] With several repositories and no upstream, a merged pull request cannot establish safe retirement. T-1281 (`f5f496a56`) |
| 1953 | settled | [V] Run exit preserves foreign, locked and edited worktrees. T-1461 (`56dd03b6c`) |
| 1942 | cannot tell | [U] The failed verifier session lacks the effective temporary root setting and cached hook configuration. |
| 1939 | cannot tell | [U] No isolated migration timing under comparable load separates contention from slower code. |
| 1937 | still open | [U] The SDLC maintainer can decide whether a configured worktree root may itself be a symbolic link. |
| 1927 | cannot tell | [U] The old installed hook and its temporary root override are missing for this verifier refusal. |
| 1925 | settled | [V] Dispatch and the reaper check ownership and preserve protected checkouts during cleanup. T-1283 (`32c37929c`) |
| 1924 | settled | [V] Dispatch reports which run folders it kept and why. T-1283 (`32c37929c`) |
| 1923 | settled | [V] A late stop during retirement rolls back the records copied into main. T-1283 (`32c37929c`) |
| 1915 | cannot tell | [U] The original failing unittest output and the factory report are missing. A selftest reference cannot recover them. |
| 1909 | settled | [V] Compare copies now follow their sources’ visibility across control types and hidden wrappers. T-1284 (`71c7595b2`) |
| 1880 | cannot tell | [U] The cached hook and its effective temporary root setting are missing. The repository default cannot explain the version mismatch in that session. |
| 1873 | still open | [U] The SDLC maintainer can decide whether generated role adapters need proof when only the underlying prose changes. |
| 1872 | settled | [V] Manual solo launch instructions require creating the branch and worktree before starting there. T-1473 (`a275574f0`) |
| 1866 | settled | [V] A build gate runs again when a later gate still needs its output. T-1312 (`81372cf73`) |
| 1854 | still open | [U] The design maintainer can identify which foundations, verification and conformance pages the two comparison guides should cite. |
| 1849 | cannot tell | [U] The original failing run log for the part selector is missing. The note cites only an addendum. |
| 1848 | cannot tell | [U] No Firefox or WebKit log establishes coverage of the original matched-control run. |
| 1840 | settled | [V] The browser inventory lists the guide probe as manual and tests that it gives a reason. T-1476 (`d70c28074`) |
| 1835 | cannot tell | [U] The original link checker and its rules for references to generated files are missing. |
| 1828 | settled | [V] Ignored-file traversal skips the top-level dependency directory. T-1317 (`262b49653`) |
| 1827 | settled | [V] Benchmark cleanup removes only its own worktree and forbids global pruning. T-1294 (`337244ffa`) |
| 1822 | still open | [U] The council maintainer can decide whether the loader alone should report a missing roster. |
| 1821 | still open | [U] The council maintainer can decide whether the earlier roster diagnostic warrants a separate guard. |
| 1820 | cannot tell | [U] Two commits exist, but no timestamped checkout record establishes what was committed when the report was written. |
| 1819 | settled | [V] The roster contract documents host selection. T-1264 (`b6cdc517f`) |
| 1814 | settled | [V] The Chair’s input excludes the identity map and critic routing. T-1534 (`0645bde1f`) |
| 1810 | settled | [V] Temporary worktree cleanup targets individual paths instead of pruning unrelated registrations. T-1262 (`9dc3f0753`) |
| 1804 | settled | [V] Close and finish share the sweep checks for ignored files and active processes. T-1262 (`9dc3f0753`) |
| 1781 | settled | [V] The statistics explain why stricter validation lowers earlier pass counts. T-1529 (`a74ea4d9f`) |
| 1780 | still open | [U] The SDLC maintainer can decide whether a legacy headline with commentary after “pass” should count as a pass. |
| 1772 | still open | [U] The brand-design maintainer can decide whether “unchanged” alone identifies a move in an untyped response. |
| 1751 | settled | [V] The server exempts its own bundled corpus from the outside-project notice. T-1310 (`adc4d06fd`) |
| 1742 | settled | [V] The delete guard inspects shell groups, keywords and quoted command substitutions. T-1259 (`1dfe802ef`) |
| 1741 | settled | [V] The delete guard recognizes escaped quotes in shell strings and checks the following command. T-1259 (`1dfe802ef`) |
| 1736 | settled | [V] [Decisions](../work/DECISIONS.md#L45) says “Keep today's safeguards” for outside brand material, including stamps without ownership hashes. T-1518 (`79e3274f4`) |
| 1716 | still open | [U] The worksheet maintainer can decide whether to retain a mutation that leaves normalized text and caret position unchanged. |
| 1715 | settled | [V] A worksheet case covers a lone carriage return. T-1253 (`e43dcbc31`) |
| 1669 | still open | [U] The SDLC maintainer can decide whether release with no claim should succeed in both ticket stores. |
| 1668 | settled | [V] [Decisions](../work/DECISIONS.md#L42) says “Warn and go on” after failed cleanup of a finished ticket. This answers the policy question only. T-1518 (`79e3274f4`) |
| 1654 | settled | [V] The delete guard inspects commands after a heredoc. T-1250 (`f2a9c94ce`) |
| 1641 | settled | [V] The digest contract permits null completion time and conclusion for unfinished CI. T-1252 (`c2a31b5da`) |
| 1621 | settled | [V] The calibration copy calls the shared Muse matcher. T-1237 (`6c6da438f`) |
| 1620 | settled | [V] Conveners require two valid reports before synthesis. T-1237 (`6c6da438f`) |
| 1590 | settled | [V] Manifest validation reads the kit’s selected targets and accepts a single target. T-1239 (`f8663cda9`) |
| 1589 | settled | [V] The shadow check waits up to five seconds for a rendered button before reading the adopted page. T-1206 (`9b34c13ed`) |
| 1585 | still open | [U] The design maintainer can decide whether the desktop keyboard test must prove selection even when a native menu opens. |
| 1509 | cannot tell | [U] The original packaging output and working tree for the reported diff check are missing. |
| 1508 | still open | [U] The dev-tools maintainer can decide whether the process sweep should still print identifiers first and suggest a list. |
| 1499 | cannot tell | [U] The original audit log is missing, so the empty deviations output cannot be independently checked. |
| 1498 | cannot tell | [U] The recorded browser pass lacks observations of the native permission prompt and toolbar click. |
| 1497 | settled | [V] The clipboard change entry names both bitmap dimensions and both scales. T-1221 (`b251c7478`) |
| 1438 | settled | [V] The compaction plan points to the per-plan state file and legacy lookup. T-1464 (`25cb7b76e`) |
| 1428 | settled | [V] Claim creation distinguishes a collision from other refusals and gives recovery steps after a lost reply. T-1230 (`49371d586`) |
| 1427 | settled | [V] Tests cover claim deletion messages and the state already written on release and close. T-1230 (`49371d586`) |
| 1426 | settled | [V] Close finishes local work after failed remote cleanup and warns with the recovery command. T-1230 (`49371d586`) |
| 1425 | settled | [V] Release names the leftover ref and allows a retry after the issue and local handoff were released. T-1230 (`49371d586`) |
| 1411 | still open | [U] The SDLC maintainer can decide whether explicit Live initialization under Codex should control the block without Claude settings. |
| 1410 | settled | [V] The managed template has advanced to version seven, superseding the shared version five. T-1338 (`c427236a5`) |
| 1406 | settled | [V] Close records an uncertain creation separately and reports it without deleting a possible peer reservation. T-1185 (`dc21a34e5`) |
| 1405 | settled | [V] Tests force remote deletion failures and check recovery guidance for refused and uncertain deletion. T-1185 (`dc21a34e5`) |
| 1339 | still open | [U] The digest maintainer can decide whether the plan should list the first title segment and Contents fallback as plugin sources. |

## Suggested ticket

[U] **Protect the task path checker when its input changes (line 2066).**
A contributor could remove required instructions from the ask skill and weaken its checker in the same change.
The landing could then pass even though the original checker would reject the incomplete guide.

[V] The [protected patterns](../../AGENTS.md#sdlc-settings) match plan_check.py but miss task_paths.py.
[The selftest list](../references/sdlc-internals.md#L306) documents that both read shipped files.
On 2026-12-31 I found no existing ticket for this gap in the roadmap or GitHub issues, open or closed.
I searched issue titles and bodies for “task_paths.py” and “gate_files” separately.
T-1298 defines protection and T-1464 documents the readers. Neither adds this checker to the list.
