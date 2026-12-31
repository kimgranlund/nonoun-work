---
doc-type: report
---

# Which open notes already have answers?

[V] Of the 80 newest unlinked questions, 54 have answers, 15 still need decisions or checks, and 11 lack conclusive evidence.
Only the 54 settled rows below gained ticket links.

## Scope and evidence

I read [Notes](../work/NOTES.md) at `3304ba99a` from the bottom up on 2026-12-30.
I took lines starting with `- decide:` and skipped those ending with an arrow and a ticket number.
The first was line 2687. The last line read was **2226**, about area reservations after a squash merge.

[V] marks evidence I inspected in a commit, source file or published result. Commit IDs refer to changes or recorded results, without a new runtime trial.
[U] marks a remaining question or a gap in the records.
I counted personal acceptance only with the maintainer’s words in [Decisions](../work/DECISIONS.md) or the ticket outcome.

## Findings by note

| Line | Question | Status | Evidence or next reader |
| ---: | --- | --- | --- |
| 2687 | Does Python 3.9 drop title comments and flag empty templates? | cannot tell | [U] The reported finding lacks a reproduction on that interpreter. |
| 2686 | What keeps paid sessions on the agenda after closure? | settled | [V] T-1402 (`e11d04489`) records “Once, after part three (Recommended)” in [Decisions](../work/DECISIONS.md#L65). The decision keeps the trial after T-1404 and requires reporting it as untested until then. |
| 2681 | Can Live pass after its first ticket without an agent? | settled | [V] T-1478 (`badfc9fc4`) preserves Live from the managed block when the light marker disappears. |
| 2680 | Does initialization silently select factory without a mode? | settled | [V] T-1478 (`badfc9fc4`) keeps a known mode and leaves an unchosen agent unset. |
| 2679 | What happens when setup gets no answer? | settled | [V] T-1478 (`badfc9fc4`) leaves files alone and prints commands for all three modes. |
| 2672 | How can readers find older open learnings outside the window? | settled | [V] T-1481 (`64653b52e`) counts older marked notes and prints dates to include them. |
| 2671 | How can an older builder read new digest fields? | settled | [V] T-1537 (`bd9ec4c23`) prints the minimum design version and explains the required update. |
| 2670 | Can an unreadable Contents row leave a passing headline? | settled | [V] T-1481 (`bf1779e76`) names unreadable Contents rows separately before reporting success. |
| 2669 | Can stray backticks hide a failed release check? | settled | [V] T-1452 (`f3a85320b`) splits unescaped pipes first and tests the quoted failure. |
| 2665 | Where should the three-answer limit live? | still open | [U] The maintainer can decide whether the shell should own this retry policy. |
| 2655 | Did the maintainer accept the release verification gaps? | cannot tell | [U] The T-1366 outcome records a report check without the maintainer’s answer on the gaps. |
| 2654 | Was the fresh installation actually tried? | cannot tell | [U] The T-1366 outcome gives no separate result for that installation. |
| 2640 | Do duplicate loads of one analytics ID produce a finding? | settled | [V] T-1434 (`506435c5c`) groups loads by page and ID and reports duplicates across scripts. |
| 2639 | Did the maintainer accept the analytics gaps? | cannot tell | [U] The T-1358 outcome covers checks and other approvals without a direct answer on this list. |
| 2638 | Did the earlier mutation send synthetic traffic outside the test? | cannot tell | [U] A later intercepted run cannot establish where earlier requests went. |
| 2613 | Does the geometry rule refuse an infinite rounding step? | settled | [V] T-1451 (`eacc00db3`) requires a finite, positive rounding interval before calculation. |
| 2606 | Can installed agents find the pull request form? | settled | [V] T-1426 (`05c1db9bc`) directs factory and hybrid to the form. |
| 2605 | Should the thread reader consult project review rules itself? | still open | [U] The maintainer can decide whether the current instruction to the human reader suffices. |
| 2600 | Does an unknown allowance field stop SVG output? | settled | [V] T-1423 (`4a5bda2b3`) rejects unknown fields before writing and tests for absent output. |
| 2599 | Do the design listings name SVG figures? | settled | [V] T-1423 (`4a5bda2b3`) adds SVG figures to both manifests and the marketplace. |
| 2586 | Did the earlier approval cover the larger overrun? | cannot tell | [U] The T-1384 outcome repeats the earlier words without specifying this extension. |
| 2584 | Can newly added files also vary between builds? | settled | [V] T-1422 (`d7d48aa44`) includes added names in the variability check, including intermittent files. |
| 2575 | Which recipe wins when both structure and plan fit? | settled | [V] T-1467 (`969863a2e`) chooses architecture for structure and strategy for reaching it. |
| 2574 | Where does a published picture’s handover go? | settled | [V] T-1467 (`969863a2e`) puts the record and picture URL together in the project root. |
| 2573 | May a short comparison vary only the wording? | settled | [V] T-1467 (`969863a2e`) limits the restriction to pages and points to the sentence exception. |
| 2572 | Should the exception for completed work remain policy? | still open | [U] The maintainer can confirm the builder’s choice to show both versions of completed work. |
| 2557 | Do the description and trials cover both new routes? | settled | [V] T-1471 (`c61edb1b4`) names stale wording and rule enforcement and adds trigger examples. |
| 2549 | Did the maintainer accept the six offline media gaps? | cannot tell | [U] The [summary](https://github.com/kimgranlund/nonoun-work/issues/744#issuecomment-8160648580) reports acceptance, but the T-1365 outcome lacks the maintainer’s words. |
| 2548 | Should public guidance name the private source project? | still open | [U] The maintainer can decide what identifying detail may remain in public guidance. |
| 2541 | Must the factory report the same two-part list? | settled | [V] T-1473 (`a275574f0`) requires the [factory](../../plugins/sdlc/agents/factory.md#L82) to report what waits for the person and what waits for others. |
| 2529 | Did the wrapper run both gates, including Node 22 design checks? | settled | [V] T-1352 (`95dfa5e81`) records both gates through the wrapper, including the Node 22 design run. |
| 2523 | Was sanitized evidence from both selection trials attached? | settled | [V] T-1368 (`d8293b813`) records the trial report check. The [published table](https://github.com/kimgranlund/nonoun-work/issues/747#issuecomment-8154791498) gives both sets of results. |
| 2522 | Did the maintainer accept omitted checks or authorize installation? | cannot tell | [U] The [summary](https://github.com/kimgranlund/nonoun-work/issues/747#issuecomment-8154791498) reports acceptance, but the T-1368 outcome lacks the maintainer’s words. |
| 2501 | Should geometry sample more widths or read page breakpoints? | still open | [U] A builder can compare missed intervals and run time for both sampling methods. |
| 2486 | Was changing existing worksheets with allowed values acceptable? | cannot tell | [U] The T-1378 checks cover value selection without a direct ruling on existing pages. |
| 2485 | Is the changed focus scroll offset acceptable? | still open | [U] The maintainer can decide how much movement the navigation button may introduce. |
| 2484 | Does the builder flag the five missed template loads? | settled | [V] T-1437 (`c7230170f`) covers quoted image sets, background and ping attributes, and SVG image and use links. |
| 2471 | Should gateway cancellation have its own ticket? | still open | [U] The maintainer can decide whether the added behavior fits the original repair scope. |
| 2461 | Can Linux CI load YAML and finish within its deadline? | settled | [V] T-1350 (`c1ad00182`) supplies missing YAML support. `43ffea7ba` records success in 656 seconds within the 20-minute limit. |
| 2449 | Can trials detect a question revealing a one-word answer? | settled | [V] T-1471 (`c61edb1b4`) includes single words in the comparison with exceptions for common words. |
| 2438 | Which slider positions count as required steps? | still open | [U] The maintainer can confirm whether endpoints, the start and form changes suffice. |
| 2437 | Which of the second reader’s remarks remain unbuilt? | cannot tell | [U] The note gives examples without the complete list needed to check each remark. |
| 2434 | Which rule governs a keep-or-revert page? | settled | [V] T-1382 (`5e7f68a29`) explicitly shows both completed versions even when one looks wrong. |
| 2429 | Should quiet bookings consult a project’s own checks? | still open | [U] The maintainer can define which project rules the scheduler should read. |
| 2428 | Are the booking duration and horizon intentional? | settled | [V] T-1533 (`79e3274f4`) records “Only who booked it” with the existing limits in [Decisions](../work/DECISIONS.md#L43). The [scheduler](../../plugins/sdlc/scripts/gate_lock.py#L141) sets four hours and seven days. |
| 2427 | Can another session enter with the displayed booking ID? | settled | [V] T-1533 (`e73105750`) binds bookings to the session and hides the private ID for bookings without a session. |
| 2421 | Does a damaged paste still prompt the user to apply? | settled | [V] T-1378 (`b477efa4b`) directs the reader to copy the answers again when the paste is broken. |
| 2414 | Do captions show the chosen drawing and size limits? | settled | [V] T-1466 (`cad7ecab8`) includes drawing, range and fallback in captions. |
| 2398 | Do tests move the font warning below the row? | settled | [V] T-1466 (`cad7ecab8`) adds cases moving the warning below the row and outside the window. |
| 2397 | Should the font warning stay visible on later rows? | still open | [U] The maintainer can decide whether readers need the warning throughout scrolling. |
| 2396 | Are the neighboring drawings clearly teaching examples? | settled | [V] T-1466 (`cad7ecab8`) labels both comparison drawings as teaching examples made for the skill. |
| 2378 | Which reference curve distinguishes lumpy and weak returns? | settled | [V] T-1466 (`cad7ecab8`) defines the quarter ellipse and gives measured examples of both deviations. |
| 2377 | Can one drawing have different verdicts by size? | still open | [U] A builder can check whether separate review rows preserve conflicting decisions on one drawing. |
| 2370 | Can a landing still append to the old ledger during migration? | still open | [U] A check can simulate a landing across migration and trace which ledger receives the entry. |
| 2361 | Does the check record initialize ignored runtime storage? | settled | [V] T-1339 (`90baaedb8`) calls the shared directory initializer before writing the record. |
| 2360 | Did the repository adopt the new managed block? | settled | [V] T-1339 (`90baaedb8`) installs template 7 in the root agent guide. |
| 2349 | Does bare clone guidance still require the old settings file? | settled | [V] T-1338 (`5426dec7e`) points to repository settings without assuming a particular settings file. |
| 2343 | Was the new Python dependency for reading settings approved? | cannot tell | [U] The T-1336 approval covers gate files without addressing this dependency. |
| 2342 | Do protected checks include the settings checker? | settled | [V] T-1336 (`2ac56de4e`) adds it explicitly. The [current pattern](../../AGENTS.md#L94) also matches. |
| 2327 | Can an interrupted landing recover a regenerated roadmap? | settled | [V] T-1528 (`b371566a6`) accepts a repeated merge only when its complete tree matches. |
| 2315 | Should the change record enumerate the added states and part? | still open | [U] The maintainer can decide how much component detail belongs in the release history. |
| 2301 | Is the component record checker protected at landing? | settled | [V] T-1339 (`90baaedb8`) adds a pattern matching check-records.mjs in nested folders. |
| 2288 | Does rerunning checks select packaging after a skill edit? | settled | [V] T-1351 (`8bbdd8099`) includes packaging for every changed path here. [Reruns](../../plugins/sdlc/scripts/check_select.py#L548) use that selector. |
| 2283 | Does the release append the issue number to a warning? | settled | [V] T-1469 (`83e651c5f`) appends the number to the first line before any warnings. |
| 2281 | Does a failed lookup suggest freeing a possibly shared claim? | settled | [V] T-1469 (`83e651c5f`) warns that the other claims are unknown and keeps the label. |
| 2279 | Do lane commands surface failed roadmap refreshes? | still open | [U] A check can force a failed refresh and inspect the output of open, finish and land. |
| 2269 | Do both geometry reports round default gutters identically? | settled | [V] T-1465 (`1996dfd0f`) uses the same gutter calculation for the page row and grid. |
| 2261 | Can a manual conflict resolution bypass protected checks? | settled | [V] T-1527 (`5d233033a`) runs the target’s protected checks on the resolved tree before settlement. |
| 2260 | Are markers and weakened tests checked after manual resolution? | settled | [V] T-1527 (`5d233033a`) scans the final diff for markers and compares checks against both sides with write areas enabled. |
| 2259 | May a manual resolution change unrelated generated files? | settled | [V] T-1340 (`4de351ab2`) rejects extra paths with write areas enabled. T-1528 permits exact landing replays in `b371566a6`. |
| 2248 | Should fully covered checks have individual table rows? | still open | [U] The maintainer can decide whether the summary below the table provides enough detail. |
| 2246 | Is the anatomy argument checker protected at landing? | settled | [V] T-1339 (`90baaedb8`) adds a pattern matching check-arguments.mjs in nested folders. |
| 2245 | How does the checker describe grids named only by summary? | settled | [V] T-1540 (`a96200a12`) gives obsolete summary attributes their own finding. |
| 2235 | Does plan review report checks that cannot run? | settled | [V] T-1460 (`47692a2dc`) carries refusals into plan defects and returns failure. |
| 2234 | Can invalid shell syntax count as a failing test? | settled | [V] T-1460 (`47692a2dc`) checks shell syntax before execution and refuses parse errors. |
| 2233 | Can a later failure hide a missing command? | settled | [V] T-1460 (`47692a2dc`) checks shell diagnostics even when another command determines the exit status. |
| 2229 | Can checkout order select another lane in a bare clone? | settled | [V] T-1536 (`36c5bd431`) reads the bare repository’s default branch instead of choosing by checkout order. |
| 2228 | Does listing lanes report invalid area declarations? | settled | [V] T-1539 (`5ab285b24`) validates area settings and prints errors on standard error. |
| 2227 | When does a rebased lane release its areas? | settled | [V] T-1532 (`621f45130`) tests that a rebased lane holds its areas until close. [Decisions](../work/DECISIONS.md#L41) records “Clear handover”. |
| 2226 | When does a squashed lane release its areas? | settled | [V] T-1532 (`621f45130`) tests that a squashed lane holds its areas until close. [Decisions](../work/DECISIONS.md#L41) records “Clear handover”. |

## Suggested tickets

[U] I recommend two checks for follow-up. No tickets were filed.

- **Line 2279.** A missed warning can leave a team planning from an outdated roadmap.
- **Line 2501.** A layout can fail between sampled widths even when every sampled width passes.
