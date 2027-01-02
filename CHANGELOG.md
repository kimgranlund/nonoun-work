# Changelog

SDLC releases (named SDLC Lite before 1.0.0), newest first, in [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) form. Each entry is built from the `T-NNNN:` commit subjects since the previous tag (`git log --format=%s <last tag>..HEAD`); the dated release report in `docs/reports/` holds the upgrade notes and the verification record. Releases before 0.23.0 are recorded only in those reports. The context plugin (formerly Progressive Context) is versioned separately in [plugins/context/CHANGELOG.md](plugins/context/CHANGELOG.md).

## [Unreleased]

## [1.0.103] - 2027-01-02

Report: [docs/reports/2027-01-02-release-1-0-103.md](docs/reports/2027-01-02-release-1-0-103.md)

Marketplace release: `sdlc` 1.33.0, `design` 0.34.0, `context` 0.20.0, `dev-tools` 0.18.0, `brand-design` 0.27.0, `rsi` 0.4.0 and `code-projects` 0.6.0. Nearly every guide was tried from start to end and repaired, and SDLC gives clear answers on a Mac with network drives.

### Added

- Dev Tools lists GitHub activity by others across your repositories, with unanswered items first and gaps in coverage named. (T-1633)
- Projects can split ticket notes by month and still find older questions and follow-ups. (T-1638)
- Time budget refusals and dispatch status show recorded minutes waiting for checks, counting simultaneous waits once. (T-1643)
- Maintainers can preview and land a checked batch of pull requests with `scripts/land-batch.py` and resume after an interruption. (T-1644)
- The coordination look counts unchanged requests and free tickets for each side, and warns when codex has fewer than three. Use --all to list every open request. (T-1645)
- `finish-release.py --wait` can wait for tag checks, and the final step publishes the completed report to main and its backup. (T-1646)
- Run `python3 scripts/outside-links.py` to find broken public references in plugin Markdown and see which sites refused the check. (T-1647)
- Fleet status lists waiting questions across active projects, oldest first, and names projects it could not read. (T-1651)
- Run `python3 scripts/check-python-warnings.py` to catch deprecated Python features in the repository's tests, including isolated Python jobs. (T-1653)
- On Linux, the handover check runs changed Python tests with two Mac filesystem differences. (T-1660)
- The batch landing preview lists loosened checks. Maintainers can supply written approval for the exact lines and resume with that approval. (T-1672)
- The text header and each `--json` row from `derive.mjs` now name the active profile. Design skills can derive and inspect linked control spacing, describe mixed parts in reading order, generate framework examples, and compare rendered controls in Affine and Nowind. The documentation shows released defaults alongside the candidate measurements. Drift checks identify a gap that stops scaling and report the CSS declaration that wins. (T-1718 through T-1724)
- From a short brief, `make-brand` drafts a provisional brand foundation and tests creative directions on a difficult customer moment. (T-1728)
- Brand orientation now traces decisions through project history and tests, then drafts missing pieces when asked. (T-1729)

### Changed

- On a Mac, `check.sh` and `check-design.sh` start the real Git directly instead of through `/usr/bin/git`, so the checks end sooner. A line at the start of the output names the Git used. (T-1627)
- The full check spreads lane tests over ten shorter jobs without increasing the worker limit. (T-1631)
- The app-as-cli audit asks how cloud agents find the app, what checks miss, whether generated output is safe and how returned files protect newer work. (T-1632)
- The voice and developer tools now tell you when a command needs a newer Node.js. (T-1652)
- The landing test copies its Git repositories and runs up to four cases at once. Set LAND_BATCH_JOBS=1 for a serial run. (T-1661)
- The selftest of `dispatch.py` stands in `dispatch_tests/`, one file per subject, with the same cases. A change to a program that only those tests import still selects them. (T-1674)
- The ticket command keeps its selftest in separate files by subject, so readers can follow the command on its own.
- The Sizing in steps guide compares Affine and Nowind defaults with linked candidates. Adjust spacing, copy the settings for either kit or print the reference. (T-1727)

### Fixed

- Stopping a role twice now lets the runner remove clean temporary checkouts and keep any unfinished work. (T-1628)
- SDLC no longer reports lost test cases when a Python test prepares fewer files in a loop. (T-1629)
- The browser runner test reports checks and their children left running after a stop and shuts down inspector servers when its shell dies. (T-1630)
- `onboard.py check` and `lanes.py open` now report the installed and required Git versions before an outdated Git can interrupt a lane (T-1636).
- The document check recognizes standing decisions and leaves stray work files visible. (T-1637)
- The queue selftest now checks orphan cleanup even when a Linux test runner adopts the orphan. (T-1641)
- The list of agents to stop clears confirmed old entries and shows the newest 20 with a command to see the rest. (T-1642)
- The Python warning check works in linked temporary folders. Inventory and reorganization avoid deprecated Python calls. Use T or a space between date and time for timestamps and quiet bookings. (T-1653)
- git-bare-repo-setup shows how to create sibling checkouts, copy local branches and pending edits, and return to the original clone. (T-1655)
- The cross-harness authoring guide shows how to build and test a shared skill, script and hook offline. (T-1656)
- Closed-loop runs count diagnostic probes against the attempt limit and report where to resume when a limit stops work. (T-1662)
- The brand site export guide now explains how to check source references and share strategy and voice without exposing raw notes. (T-1666)
- Brand council setup now prepares the role files before seating critics and shows a reply the checker can count. (T-1667)
- Brand reviews score even a one-paragraph positioning as strategy and distinguish missing evidence from a failed test. (T-1668)
- The file-brand guide helps you choose the stage and verify the actual package folder for multiword brands. (T-1669)
- Council now explains how to resume a frozen Brief, report the final Verdict and audit the project copy. (T-1670)
- The cross-harness, protocol and analytics guides link directly to the current public documentation. (T-1673)
- Try a Cloudflare Worker offline with two bakery visits before setting up an account. The chat deploy commands now use the copied workflow filename. (T-1676)
- Skill report cards show missing weeks as unknown and flag impossible pass counts in supplied weekly totals. (T-1677)
- Testing review now distinguishes slow tests from tests that miss wrong results and checks what a replacement would lose. (T-1678)
- The port sweep recognizes workerd and treats lsof readlink errors as unknown paths. The flaky gate guide now runs from its own folder and compares load at fixed concurrency. (T-1679)
- Charter, grill and open-questions skip decisions already settled in project files. (T-1680)
- Brand orientation and the one-page stack flag conflicting claims and missing layers. The Muse explains how to find a grounded direction without a registered agent. (T-1685)
- SDLC onboarding now shows requested hand-edit replacements in the preview and explains repeat setup under Codex. (T-1689)
- Follow the printed ticket path, split a request into checked tasks and preview closing work delivered elsewhere. (T-1690)
- SDLC shows which test misses a fault and how to judge a finished step with missing proof. (T-1691)
- Fleet and trace reviews point to the records behind idle waits and repeated work, even when no cluster appears. (T-1692)
- Repo organization preserves the first dependency scan and walks through checking links after a move without a build. (T-1693)
- The input request guides show how to find requests and review conflicting answers from saved issues offline. (T-1694)
- The Claude Code cloud setup guide now catches failed setup, checks the package and keeps local inputs and unapproved pushes out of the handoff. (T-1695)
- The model-gateway guide shows a shop how to flag a partial answer from a second local provider. (T-1696)
- The authoring-voice interview shows how to trace choices to answers and flag guesses before checking a draft. (T-1700)
- On a Mac, a role or check that exits just as it is stopped keeps its original result. (T-1701)
- On a Mac, closing a work folder and stopping a role no longer wait for a network drive whose computer sleeps. (T-1701)
- Brand guidelines now trace each choice to its round and keep unanswered questions open through the expression handoff. (T-1710)
- A council with a vacant lead keeps both members' readings when they disagree on severity. (T-1711)
- Build a Word Count popup from the Chrome starter and check its permissions and results offline. (T-1712)
- Try a Figma layer rename on mock rectangles and check three planned shop events from a local copy without a live visit. (T-1713)
- Release checks mark unread listings unknown, activity examples use an existing repository list and worktree removal stops for ignored files. (T-1714)
- Task handoffs now pair agreed changes with checks and spell out which limits to repeat in each step. (T-1715)
- The status guides explain how to distinguish a running role from a stopped ticket and show its recorded reason. (T-1716)
- The fanout and plan guides show how to serialize edits to one file and resume after a stop. (T-1717)
- Brand guidelines show how to start a choice ledger and which critic checks each part of a page. (T-1734)
- Council explains how to check each round and preserve dissent in the final report. (T-1736)
- Scout, dig, research and architect now show how to launch each role on your host and report unanswered questions. (T-1737)
- The /fix guide follows the latest check through one retry, and /file skips a second close. (T-1738)
- Chain and named agents now check for open decisions before starting work that depends on them. (T-1739)
- Clarify builder levels, the missing anchor table fallback and how bench selects saved tasks. (T-1740)
- The README gives the full Codex command for each plugin and explains how to start SDLC without a saved session mode. (T-1751)
- app-as-cli shows how to compare button clicks and CLI commands, including a refusal, and runs the stale target example from the installed skill folder (T-1752)

## [1.0.102] - 2026-12-31

Report: [docs/reports/2026-12-31-release-1-0-102.md](docs/reports/2026-12-31-release-1-0-102.md)

Marketplace release: `sdlc` 1.32.0, `design` 0.33.2 and `brand-design` 0.26.2; `code-projects` 0.5.2, `context` 0.19.1, `dev-tools` 0.17.1 and `rsi` 0.3.1 unchanged. Builders keep their cache for one hour with agent teams on, two lanes can no longer claim the same file, and the last release steps are one command.

### Added

- Maintainers can preview and resume the final release steps from the checked report through stable and read-back. (T-1621)
- Release reports name jobs that failed before passing on the same commit and ask for the cause and ticket. (T-1623)
- For a lane without a ticket, `dispatch.py lane-brief` prints a checker brief with the commit and changed `hash_bound:` paths. (T-1625)

### Changed

- On macOS the design gate starts the longest checks first and fills each free slot without waiting for a batch. (T-1618)
- Filing or closing tickets during a release no longer requires repeating the Codex Linux check. (T-1620)
- The test of the design browser runner takes about a quarter less time, with every case kept. (T-1624)

### Fixed

- When a role is stopped, the worktree checks load while it exits. Cleanup waits for the role to stop and has more of the five-second deadline left. (T-1605)
- Changing the worktree or lane folder no longer lets a second lane claim a file another lane owns. (T-1614)
- Onboard directs start and mode to the main checkout, including the default branch’s worktree in a bare repository. (T-1615)
- Tests that copy Python scripts now include newly imported helpers automatically. (T-1617)
- Joined trials print the same base commit for the batch check and its repair commands, so passing jobs can be reused when main moves (T-1619).
- The local release check reports all three parts after a failure. A repeat with the same inputs keeps passing checks. (T-1622)
- With Claude Code agent teams enabled, SDLC launches solos without a name so they keep their one hour cache setting. (T-1626)
- SDLC finds the default checkout of a bare repository even when older Git omits the bare marker. (T-1635)

## [1.0.101] - 2026-12-31

Report: [docs/reports/2026-12-31-release-1-0-101.md](docs/reports/2026-12-31-release-1-0-101.md)

Marketplace release: `sdlc` 1.31.0, `design` 0.33.1, `dev-tools` 0.17.1, `context` 0.19.1, `brand-design` 0.26.1, `rsi` 0.3.1 and `code-projects` 0.5.2. The tools give the same answer in every supported Python version, an ended process no longer blocks a run, and the checks take less time.

### Added

- SDLC: `lanes.py finish --private-notes` keeps verifier notes in ignored run records, even when backing up the landing. (T-1573)
- Set `PICTURE_PYTHONS` to run the picture tests with several Python installations during a release and list the Python and Pillow versions in the report (T-1594)
- Maintainers can check the settings on main before Linux runs and catch changes confined to the release branch (T-1606)

### Changed

- The ticket issue removal tests replay only the steps needed to catch each fault, saving time in the full check. (T-1499)
- The dispatch selftest spends less time starting Python and asking Git for repository paths. (T-1564)
- The onboard selftest reuses Git directory lookups within each case and checks interrupted moves one at a time. (T-1566)
- The ticket selftest looks up repository paths once per command. (T-1567)
- The checks for plan steps, job selection and project settings spend less time repeating setup. (T-1568)
- The document check groups broken links in closed tickets. Use `--show-closed` to see each link. (T-1595)
- The dev-tools skill `testing-review` asks whether checks catch missing dependencies and self-tests run the tool on real data. It counts runs waiting for approval or overtaken by a push separately from failures (T-1597)
- The app-as-cli guide links to the recording and replay rules when you need a session script. (T-1598)
- The onboard guide links to what removal keeps, and the brand council guide links to how to send a deliberation round. (T-1609)
- The handoff guide now links to the ticket header template beside its field rules. (T-1612)

### Fixed

- The brand-design and rsi READMEs now install released versions from `stable` on Claude Code and Codex. (T-1593)
- Deeply nested JSON gets the same verdict across supported Python versions. The documentation check avoids Python 3.13 warnings. (T-1596)
- The Claude hook for read-only roles now refuses deletion commands beyond 128 nested scans consistently across Python versions. (T-1603)
- SDLC recognizes when a process has exited even while Linux or macOS still lists it, so an old PID no longer keeps a solo run locked or a session marked active. (T-1604)
- Date filters, run records and product metadata now use the same calendar dates on older and newer Python versions. (T-1607)
- The board summary favors open tickets when several tickets changed at the same time. (T-1610)
- Brand stamp verification now requires a valid YYYY-MM-DD date on every supported Python version. (T-1613)

## [1.0.100] - 2026-12-31

Report: [docs/reports/2026-12-31-release-1-0-100.md](docs/reports/2026-12-31-release-1-0-100.md)

Marketplace release: `sdlc` 1.30.0, `design` 0.33.0, `dev-tools` 0.17.0, `context` 0.19.0 and `brand-design` 0.26.0; `code-projects` 0.5.1 and `rsi` 0.3.0 unchanged. Three new skills (product-metadata, ui-docs-site and cross-repo-review), installs that follow releases, and safer landings.

### Added

- New dev-tools skill `product-metadata`: it audits what a site tells search engines, link previews and visitors about a product, names the source of each fact, and reports what conflicts and what has no evidence. It works offline on files you name, changes nothing, and quotes no private value unless the owner asks (T-1402)
- The dev-tools skill `product-metadata` makes favicons, app and store icons, preview cards and video posters from approved masters, each with a record of its master, rights, tools and hash, and with a proof sheet that shows them in real size on light and dark. It refuses the wrong drawing for a size, an unsafe crop, a restricted or changed master and a label that the font cannot draw. It needs Pillow; the audit still needs nothing (T-1403)
- The dev-tools skill `product-metadata` compares what a product claims with dated records of what its site, web app, Chrome listing or Figma listing showed. Each answer names its evidence and time, and stale, unavailable and unknown stay what they are: an approval is no public listing, and correct markup does not show that a page is indexed. It asks no page or store itself, and native apps are not covered (T-1404)
- Run python3 scripts/check-handover.py before handing over a change to find common joining faults in a temporary copy. (T-1509)
- Each session can check new comments, open work, unanswered reviews and label faults in one read-only GitHub look (T-1513).
- Maintainers can preview and file a JSON batch of tickets, then resume interrupted filing without duplicating issues (T-1514).
- Run `python3 scripts/ticket-costs.py <project>` to compare builder and verifier costs and check counts across a release. (T-1517)
- The app-as-cli guide compares three ways to expose commands and shows how to shrink a tool list without losing input fields. (T-1547)
- Dev-tools model-gateway expands shared definitions in tool schemas and explains loading tools on demand with Anthropic and OpenAI. (T-1548)
- Lanes flag maintainer decisions at opening and ask as soon as the build report is ready. The board and /ask show outstanding answers. (T-1552)
- Maintainers can append reviewed pull requests to a trial and get a draft list for settlement (T-1554).
- Maintainers can check a joined batch with one command and see the coverage and failures of both gates (T-1555).
- The handoff example shows how to check ownership and evidence before resuming work in a new session. (T-1556)
- Document checks can show only warnings added since a base commit. Trial and handover checks now show them automatically. (T-1557)
- `cloudflare-worker` tells which projects share a key and helps you to replace one, without a key on the screen. (T-1561)
- `google-analytics` guides you through a new property and a first dashboard, with your yes at each step. (T-1561)
- The handover check flags changed Python files that use syntax unsupported by Python 3.9. It reports when it uses a best-effort parser. (T-1563)
- Run selected setup checks with `onboard.py selftest --gate NAME`. The handover check now catches changes to the frozen setup text for older projects (T-1570).
- For SDLC changes, the handover check now runs the plugin rules with `--slow` and reports when you skip them (T-1577).
- The app-as-cli guide shows when a cloud agent can use the project or CLI and when it needs a connector. (T-1583)
- The app-as-cli checker can run a command with `--help` and flag missing command names, failed help or files left behind. (T-1584)

### Changed

- The install instructions follow releases on `stable` and explain how to switch from a folder install (T-1414).
- A new skill can land with its own routing prompts in one gate run when the project lists the prompt file in `gate_prompts:` (T-1432)
- The lane selftests reuse the initial Git setup while keeping each test repository and its remote separate. (T-1501)
- Local design landings run up to three browser checks at once on machines with at least 12 online cores. Set DESIGN_BROWSER_JOBS to 1, 2 or 3 to choose the limit. (T-1512)
- The design gate summarizes skipped scripts and groups failures with commands to rerun individual checks. Use --verbose for the full script list. (T-1516)
- The brand council Chair sees anonymous findings and replies. The final report restores critic names after deliberation. (T-1534)
- Claude Code solo agents request a one-hour prompt cache for long checks. Cost estimates use the cache lifetime recorded for each write. (T-1542)
- Batch settlement sends verdicts faster and accepts an open ticket from the batch when the pull request title has no ticket number. (T-1571)

### Fixed

- The audit of `product-metadata` reports a title with a leftover template comment the same way in Python 3.9 as in newer versions (T-1404)
- Trial joins keep repository script entries at the root, ask about ambiguous entries and rerun four quick checks with --continue (T-1510)
- When a saved issue lacks a comments list, find-input-requests marks answers as unknown and input-request collect reports the missing list. (T-1523)
- Release reconciliation rejects impossible times and offsets and compares long build numbers exactly. (T-1524)
- The cross-harness plugin validator now names each manifest whose version is empty or is not a string. (T-1525)
- The voice checker skips fenced Markdown examples indented up to three spaces and keeps the line numbers of later feedback (T-1526).
- Resolving a conflict by hand no longer lets conflict markers, weaker tests or a replacement gate bypass landing checks (T-1527)
- Retrying an interrupted landing accepts its regenerated files when replaying the merge reproduces the entire tree (T-1528)
- SDLC points to solo run history when no attempt files exist, flags older runs in pass statistics and explains how to close a finished locked lane (T-1529)
- SDLC keeps the base named at the first builder or verifier dispatch, even after a merge. Later handoff edits cannot change the comparison. (T-1530)
- Sweeping workspaces keeps finished lanes with reserved files. A refused claim shows how to close the finished lane and free its files (T-1532)
- Only the session that booked quiet time and its helpers can start queued jobs during it. Without a session, save the private booking ID shown once. (T-1533)
- In a bare clone, opening a second lane uses the repository’s default branch even when the first lane sorts before the main checkout. (T-1536)
- The digest collector names the minimum design plugin version, and the page builder explains how to update it when it finds an unknown field. (T-1537)
- With write areas enabled, `lanes.py list` reports invalid area lines even when no lanes are open. (T-1539)
- The verifier records a missing proof line in Notes when it removes the rule itself and sees a case fail. (T-1543)
- A stopped run removes its empty temporary worktree folder before a slow scan of other runs can interrupt cleanup. (T-1544)
- Coordination looks mark new comments and queue entries and return 0 when open work is unchanged. (T-1545)
- Batch settlement now requires a next owner for tickets kept open and updates their next label on GitHub. (T-1546)
- The lane guides list all three results of `steps.py lane` and reserve `/sdlc:fix` for a user request. (T-1549)
- Unknown SDLC settings now show the running version and how to update the plugin or correct the spelling. Release preparation flags settings that need a higher plugin minimum. (T-1550)
- A verifier stops when the ticket in its workspace differs from the main checkout and names the sections to reconcile. (T-1551)
- On Linux, the check pool collects dead processes left by test jobs so repeated checks in a container keep working. (T-1553)
- Changing a Python module now selects the tests of shell scripts that import it, including worktree migration and the role runner. (T-1559)
- Maintainers can add pull requests after committing fixes to a trial and see which pull requests lack changelog entries (T-1562).
- Filing a batch with file-tickets.py reads ticket history faster while keeping the preview and restart checks. (T-1572)
- `check-design.sh --changed` now reports tests that stop running when a skill loses its last row in the gate (T-1578).
- The SDLC changed-file check now runs the project settings tests for scripts and hooks they inspect. (T-1580)
- The batch report shows each failed job with its own diagnostics and leaves expected failures from passing jobs in the full log. (T-1581)
- When a roadmap refresh fails, lane open, finish and land now show the error and how to refresh it. (T-1585)
- When a lane moves SDLC state, its passed check stays visible in the new ledger and the next check counts each merge once. (T-1589)
- Fanout lands and closes tickets in folders with names such as ärenden. A skipped check no longer supplies the message for a silent failure. (T-1590)
- The check list and release report now distinguish jobs that did not run from jobs that passed. Reruns retry those jobs. (T-1591)
- This repository now checks changes to the task path, cost, digest, fleet status and gate receipt checks with main's copies first. (T-1592)

## [1.0.99] - 2026-12-30

Report: [docs/reports/2026-12-30-release-1-0-99.md](docs/reports/2026-12-30-release-1-0-99.md)

Marketplace release: `sdlc` 1.29.0, `design` 0.32.0 and `dev-tools` 0.16.1; `brand-design` 0.25.0, `code-projects` 0.5.1, `context` 0.18.1 and `rsi` 0.3.0 unchanged. Colors you can edit in the browser, one command to close several tickets, and faults that show up in the fast check.

### Added

- Packaging checks release reports for missing version headings in plugin change histories (T-1416).
- Check one skill guide with `--sizes` and see which guides have fewer than 300 characters left during packaging (T-1487).
- Maintainers can preview verdicts and ticket updates for an accepted batch, then resume the same plan after an interruption (T-1493)
- Catch missing or repeated replacement text in removal tests during the fast check (T-1495).
- Show the reason for failed checks and the path to their full output while other jobs still run (T-1496).
- Close several tickets with individual reasons from a file or stdin and refresh the roadmap once (T-1498).
- After a repair, the local release check can rerun failed and affected jobs, verify full coverage and finish the design and browser checks in one command (T-1502).
- Maintainers can preview and fill pending release verification rows from saved check results, a Linux run and the published release read-back (T-1503).
- The first local release check can run the browser suite and print the same verification rows as a resumed run (T-1505).

### Changed

- The local release check runs the browser suite three checks at a time, which took 1,165 s against 1,657 s with two (T-1459).

### Fixed

- Keep answers separate for identically worded digest entries, explain newer collector fields, locate the installed Codex setup script and allow for slow consent tests (T-1488).
- The design landing runs repository browser checks that read a changed skill and explains why they were selected (T-1492)
- Skip unavailable repository checks in small plugin copies and report missing scripts in the checkout (T-1494).
- Run full checks for affected files in joined trials and include removal tests that edit those files (T-1497).
- Reading back a release now shows verified catalogs and the missing attachment step, and explains tag, network and sign-in failures (T-1504).
- The lane review test now catches selection of an integration tree regardless of Git worktree order (T-1506).

## [1.0.98] - 2026-12-29

Report: [docs/reports/2026-12-29-release-1-0-98.md](docs/reports/2026-12-29-release-1-0-98.md)

Marketplace release: `sdlc` 1.28.0, `design` 0.31.1, `brand-design` 0.25.0, `context` 0.18.1 and `code-projects` 0.5.1; `dev-tools` 0.16.0 and `rsi` 0.3.0 unchanged. Fewer proof runs for builders, safer ticket commits, American English in brand writing, and release steps that are one command each.

### Added

- Local landings run browser checks for changed design skills and their readers when Playwright is available (T-1429).
- The design browser suite can run two or three checks at once with `--jobs`. It still runs one at a time by default (T-1459).
- Prepare release files and run their checks with one command before committing (T-1483).
- Join checked pull request heads in a separate trial tree and resume after a conflict (T-1484).
- Read published manifests, catalogs, worksheet checksum and release CI back from GitHub for the verification table (T-1486).

### Changed

- The release guide requires a passing GitHub Linux check before tagging and records the checked commit and run in the report (T-1472).
- Solo proves each new or changed rule once and reports two user scenarios. Factory guidance covers protected checks, lane access and open questions (T-1473).
- Brand writing defaults to American English while preserving the language and spelling chosen by the user or brand (T-1482).

### Fixed

- The checks report which jobs loaded each skill test and flag unused scripts and missing exceptions (T-1455).
- Plan review names checks the shell could not parse or start. A check that runs and returns 127 can still prove a failure (T-1460).
- When a run ends it keeps locked, edited or differently owned checkouts and prints why each stayed (T-1461).
- sdlc: `lanes.py finish` requires a path or matching glob under Constraints on a Files or Shared line for host files. A change to `dispatch.py` now selects the hook selftest (T-1462)
- The voice check reports conflicting examples and inaccessible suggestions. Use `--warning` to keep full forms in safety and financial warnings (T-1463).
- sdlc: a failed ticket lookup no longer suggests freeing a shared issue. Release keeps its issue number on its own line and cloud drafts reject the reserved handoff name (T-1469)
- sdlc: gate help explains when a later command prevents reuse. Glossary checks skip indented code and wrapped code spans while still checking list items (T-1470)
- A Codex verifier now records the commit it judged, including uncommitted work. Landing still refuses a missing or outdated verdict (T-1474).
- Ticket commits leave unrelated files alone and handle names containing accents, spaces, quotes and arrows (T-1477).
- Live setup keeps its mode after the first ticket. Setup leaves an unchosen session agent unset and shows how to choose one (T-1478).
- Ticket groups and lane previews use the same tickets from subfolders and worktrees. A full writer pool says when a place opens (T-1479).
- Repeating the worksheet download check uses the builder from the release tag, even after the builder changes (T-1480).
- Release digests flag unreadable checks, preserve recorded reviewers and tell you how to include older open learnings (T-1481).

## [1.0.97] - 2026-12-29

Report: [docs/reports/2026-12-29-release-1-0-97.md](docs/reports/2026-12-29-release-1-0-97.md)

Marketplace release: `sdlc` 1.27.0, `dev-tools` 0.16.0, `design` 0.31.0, `context` 0.18.0 and `brand-design` 0.24.0; `code-projects` 0.5.0 and `rsi` 0.3.0 unchanged. `/sdlc:onboard` asks how you want to work (live, hybrid or factory), suggests a mode with its reason, and does the rest after one yes; `mode` switches later. `ship-digest` opens with the newest release and the checks that failed, and its answers last across periods. Two skills are new: `creative-team` in `design` and `brand-expression` in `brand-design`. 38 smaller tickets were built by Codex and checked here: design commands run through linked folders, `google-analytics` names duplicate tags, the path search and the raw value search miss less, and a finished ticket no longer gives up behind a release check. The test that made the 1.0.96 check on GitHub red is repaired.

### Added

- sdlc: `digest.py collect` also prints the upgrade notes, untested lines, known limits and changes of each release report, and a next step for an open issue and an untested line. The new keys are optional, so an older digest still builds (T-1399)
- sdlc: `/sdlc:onboard` asks one question, how you want to work (live, hybrid or factory), shows a short preview, and sets a repository up in one run after one yes. `/sdlc:onboard mode <live|hybrid|factory>` switches later, the setting and its text together or neither. In a terminal without an agent `onboard.sh` does the same (T-1400)
- sdlc: `/sdlc:onboard` suggests a mode and says why in one sentence, from the tickets, the people of the last 90 days, the tests and the remote; without a clear hint it suggests live. With nobody to ask, `onboard.py start --yes` takes the suggestion and says so (T-1401)
- Builders can list Python and JavaScript rule removals that leave a test green before requesting review (T-1409).
- sdlc: `steps.py lint` suggests a list, number or place when a criterion leaves “any”, “every” or “all” open (T-1410)
- Role prompts now state the ticket spending limit and default to no paid calls (T-1417).
- Browser checks can reuse matching passes from a previous release and report the commit behind each one (T-1428).
- Run selected lanes and fanout selftest cases with repeated `--case` options and see how many ran (T-1433).
- google-analytics: the audit names duplicate loads of a GA4 ID and their locations even without an event plan (T-1434)
- After a partial check, `check.sh --changed <base> --rerun` repeats failures and newly affected jobs while keeping the release record separate (T-1445).
- **`brand-expression`, in `brand-design`.** It turns a brief into an idea that holds across pieces: what stays, what a customer may change, two real applications and a hard case. It works without a brand book or the other skills.

### Changed

- sdlc: `onboard.py setup --init --mode M` exits 1, writes nothing and names the command that helps when the mode cannot be applied; before, it wrote the files, kept the other mode and exited 0 (T-1400)
- sdlc: a first setup as live writes three files, `AGENTS.md`, `CLAUDE.md` and `.claude/settings.json`. The first ticket, or a switch to hybrid or factory, adds the ticket folder and the files in `docs/`; a repository that is set up already stays as it is (T-1401)
- sdlc: `onboard.py start` without a mode in a repository with no session agent no longer exits 2; it takes the suggestion (T-1401)
- sdlc: the solo guides distinguish Claude Code dispatch from Codex execution. The filer description now requires a request (T-1407)
- sdlc: land gates wait up to two hours by default. Lane finish shows queue progress and identifies the holder on timeout (T-1408)
- sdlc: the issue-store checks run in seven parts. Cases sharing a remote stay together and each independent mutant runs once (T-1412)
- The SDLC entry guide points to the pull request form, which now rejects invisible direction controls (T-1426).
- Changes to SDLC reference pages run the checks that read or list them (T-1427).

### Fixed

- The question sweep finds decisions after list-item code fences and reports where an unclosed fence starts (T-1405).
- Local release checks let Python tests start stand-ins on macOS while keeping bytecode beside the scripts (T-1406).
- sdlc: a corrected report keeps the first refusal in its attempt record. A failed verdict cannot become a pass through a layout correction. The prompt names the checkout’s validator (T-1415)
- sdlc: a failed background backup push keeps both attempts, the commit and a snapshot of repository activity. It retries once with the same commit (T-1418)
- After a move, compare_outputs flags new files that vary across builds even when their addition was accepted (T-1422).
- The settings check no longer reports a difference when a short commit ID contains only letters (T-1424).
- The path search marks more formatted names as uncertain and asks Git to stay offline in partial clones (T-1436).
- Issue-store tests now give the same results beside a newer installed plugin (T-1438).
- The browser suite test allows one slow start before reporting a stall and still stops when a check makes no progress (T-1440).
- dev-tools: a test of `google-analytics` no longer fails when a server that has just closed is reported as a closed connection. It made the first release check of 1.0.96 red (T-1442)
- Rule proofs stop a slow removal separately and continue with later rules while time remains (T-1443).
- Lane checks now flag removed gate file patterns, write areas, area patterns and exclusive access (T-1447).
- Build comparisons show each stored list and its file counts when the builds differ (T-1448).
- Rule proofs stop leftover helpers after a test exits or is interrupted (T-1449).
- Release reports split table cells before reading code spans, so stray backticks no longer hide failures (T-1452).
- Stopped landings name each failed job and show its own output (T-1453).

## [1.0.96] - 2026-12-29

Report: [docs/reports/2026-12-29-release-1-0-96.md](docs/reports/2026-12-29-release-1-0-96.md)

Marketplace release: `sdlc` 1.26.0, `dev-tools` 0.15.0 and `design` 0.30.0; `context` 0.17.0, `code-projects` 0.5.0, `brand-design` 0.23.1 and `rsi` 0.3.0 unchanged. Two new skills: `google-analytics` plans what a site should measure and proves in a browser that nothing goes to Google without a yes, and `release-reconciliation` compares what is really released with what the source, receipts and store pages say. `ui-design-system` presses every control in a guide and asks which parts and colour jobs are missing, `ui-geometry` computes every size again from the project's own rule, `fill-worksheet` can be fetched as one file with its checksum, and `lanes.py list --together` says which tickets can run at the same time.

### Added

- New dev-tools skill `google-analytics`: it plans what a site should measure, lists the tags, consent controls and events it has, and proves in a browser that nothing goes to Google before a yes or after a no. It reads only, and lists what needs a login as unverified (T-1358)
- New dev-tools skill `release-reconciliation`: it compares what source, build, receipt, dashboard and public page say about a release, one dated table per channel, with the discrepancies, one next safe action and the list of what is unverified. It reads only. `chrome-extension` says which version each source can establish, and `figma-plugin` says what unlocks each link and claim (T-1366)
- sdlc: `lanes.py list --together <ticket>...` says before the start which tickets can run at the same time. It prints groups within `max_writers:`, the file or area that keeps two tickets apart, the order from `depends:`, the shared files, and the tickets it cannot judge because they list no file. It asks the checks that `open` makes, and starts nothing (T-1390)

## [1.0.95] - 2026-12-28

Report: [docs/reports/2026-12-28-release-1-0-95.md](docs/reports/2026-12-28-release-1-0-95.md)

Marketplace release: `sdlc` 1.25.0, `dev-tools` 0.14.0, `design` 0.29.0 and `context` 0.17.0; `code-projects` 0.5.0, `brand-design` 0.23.1 and `rsi` 0.3.0 unchanged. Two new skills: `svg-figure-authoring` makes a checked diagram, flow chart or exact drawing from a short file, and `cloudflare-worker` sets up, builds and checks a Cloudflare Worker. `ui-geometry` checks a length against its neighbour, `repo-organization` compares everything before and after a move, `explore-variants` and `fill-worksheet` have a short way for small questions, `context-system` finds sentences that still say the old thing, and tools can ask each other for a review in one form.

### Added

- dev-tools: `repo-organization` compares what a project delivers before and after a move. `scripts/compare_outputs.py` stores the list of files and hashes of each build outside the repository and names what is missing, added, changed, accepted with a reason, or different with every build. Without a build it compares files, links and collected tests. The result names each use that nobody tried, and the new steps say how to open moved pages, documents and extensions (T-1384)
- context: `context-system` finds the old sentence after a decision changed. `scripts/old_sentences.py` lists sentences that may still say the old thing with file, line and why, compares numbers and lists with a folder or a command, names texts to look at by hand, and says what it read and which known old sentences it missed. A one-page table shows for each rule what notices a break, with "trust alone" as an honest answer (T-1386)
- sdlc: one form for a review or a handover in the comments of a pull request, bound to one commit. `messages.py form` prints and checks it and posts nothing; `messages.py thread` reads saved comments and says what is open, who took it and which verdicts count. A verdict for another commit, a second taking and an edited or broken form do not count, and no comment is an approval by the person. `references/pull-request-messages.md` says how Codex and tools without the plugin follow it (T-1389)
- dev-tools: new skill `cloudflare-worker` sets up, deploys, checks, repairs or turns off a project's Cloudflare Worker from its GitHub repository, and no secret passes through the agent. It has a tested server to copy that holds a model key for a public page. Only a person starts it. The server to copy was tested and bundled, never deployed (#795)

## [1.0.94] - 2026-12-28

Report: [docs/reports/2026-12-28-release-1-0-94.md](docs/reports/2026-12-28-release-1-0-94.md)

Marketplace release: `sdlc` 1.24.0, `dev-tools` 0.13.0 and `design` 0.28.0; `context` 0.16.0, `code-projects` 0.5.0, `brand-design` 0.23.1 and `rsi` 0.3.0 unchanged. `/sdlc:ask` shows one list of everything that waits for you, `ui-design-system` compares what your guide and your product show, a new skill `brand-system` answers which brand mark is approved for a place and a size, and `closed-loop-run` checks that images, films and captions really work when a page is opened offline.

### Added

- dev-tools: `closed-loop-run` has a worked example for a deliverable with images, slides, captions or films. It lists each source with its preview and opens every one offline, with neighbouring files refused, because a file that exists can still be broken (T-1365)
- sdlc: `/sdlc:ask` shows one list of what waits for you and what waits for others: questions, approvals, stopped landings and failed checks, each with its evidence, a recommendation and what a yes does not cover. A yes counts only for the exact question and the version it names, and the list says when that version changed. `task_paths.py waits` prints the part that comes from tickets, notes and GitHub issues, also in a project without tickets, and names each source it could not read (T-1387)

## [1.0.93] - 2026-12-28

Report: [docs/reports/2026-12-28-release-1-0-93.md](docs/reports/2026-12-28-release-1-0-93.md)

Marketplace release: `sdlc` 1.23.0, `dev-tools` 0.12.0, `design` 0.27.0 and `context` 0.16.0; `code-projects` 0.5.0, `brand-design` 0.23.1 and `rsi` 0.3.0 unchanged. A skill helps you build your own gateway to several model providers, a landing in this repository runs only the checks a change can affect, `ui-geometry` tries a page when it is hard to use, `fill-worksheet` shows where a value will appear and what pasted answers will change, `explore-variants` compares the finished work with the choice, `repo-organization` lists every mention of a path before you move it, `find-input-requests` finds the issues that ask your project for input, `context-system` tests with fresh agents whether your files lead to the right answer, and a session can book the computer for a measurement or a release.

### Added

- dev-tools: `model-gateway` is a small TypeScript core to copy into a project that talks to several model providers: event reader, tool schemas with their own check, transcript, error kinds, retry and model catalog, with their tests. No package, no adapters yet, and nothing was tried with a live provider. The descriptions of six other skills are shorter, with the same trigger phrases (T-1347)
- dev-tools: `model-gateway` now has three example adapters (OpenAI Responses, Anthropic Messages, Google Interactions), one place for the network call, a test kit with planted faults that also runs against another gateway, and a doctor that checks keys, addresses and models and says the cost before it calls. Written from the official pages of 2026-12-27; nothing was tried with a live provider (T-1348)
- dev-tools: `model-gateway` now has its guide. It asks first whether a gateway is needed, and gives the build order with the test that ends each step, a page per topic and per provider, an audit list for an existing gateway, and the alternatives. Provider facts were read on 2026-12-27, and one list says what was never tried live (T-1349)
- Checks: `check.sh` runs the 48 test commands of the context, dev-tools, brand-design, rsi and code-projects plugins that it did not start before, and fails on a new test script that nothing starts. A skill can name its own test commands in a `plugin-tests.json` in its folder. A changed catalog, manifest or routing prompt starts the packaging check in `check.sh --changed`, and packaging fails on a conflict marker in any tracked text file (T-1350)
- Checks: `scripts/release-check-local.py` runs the full check and then the design gate as release CI does. It refuses a Node version other than the one in `release-check.yml`, gives both a Python that writes `__pycache__` beside the scripts, and names each workflow step that runs only in CI (T-1352)
- dev-tools: `testing-review` checks whether running only the affected suites picks the right ones: it compares the exact set of suites with the selected, listed and executed ones, and finds missed consumers, needless full runs, test files in no suite or the wrong one, and missing, skipped or doubled smoke tests (T-1368)
- dev-tools: `repo-organization` lists the mentions of a path before you move it, and what it could not read: imports, scripts, texts for agents, ignore rules and patterns that match without the name, old records, public addresses and files outside Git, each with what would notice a break. It also lists the branches and worktrees that touch the path and says on a second run which of them moved on (T-1383)
- context: `context-system` can repeat real tasks with a fresh agent. `scripts/trials.py` refuses a task that gives its answer away, names the runs and the cost and waits for a yes, scores found text, right conclusion and evidence apart, compares kept results, and says when the entry files changed since the last trial. It starts no agent itself (T-1385)
- sdlc: a session can book a quiet time on the computer with `gate_lock.py quiet book`. No job of another session starts from the queue until it ends, and a waiting job says who booked and until when. It stops nothing and binds only jobs started through `gate_lock.py run` of this version or a later one (T-1388)
- dev-tools: `find-input-requests` finds the open issues that ask your project for input. It lists goal, closing date and number of answers, links the answer you already gave, and helps you decide which ones to answer. It posts only what you choose (T-1391)

### Changed

- Checks: the land gate of this repository runs only the fast jobs known to read what the landing changes, with `check.sh --fast --changed main`. A file the selection does not know, a change of the sdlc plugin, a deleted file or an error while selecting starts every fast job. So does a new file, except most files in `docs/`, `changelog.d/`, `plugins/design/changelog.d/` and `plugins/design/skills/`, which start their own jobs and those that list the whole repository. Every other job is left to the release. `check.sh --changed` now also runs `check.py` and packaging for every changed file, and a list of plugin tests that cannot be queued makes the run red. (T-1351)

### Fixed

- dev-tools: the test kit of `model-gateway` reports red checks for a gateway that throws an object without a prototype, and no longer stops (T-1349)
- dev-tools: in `model-gateway`, the example loop `kit/ours.ts` keeps the results of the tools that ran when another tool throws or the talk is stopped, and a connection that fails with an object without a prototype is a network error (T-1349)

## [1.0.92] - 2026-12-27

Report: [docs/reports/2026-12-27-release-1-0-92.md](docs/reports/2026-12-27-release-1-0-92.md)

Marketplace release: `dev-tools` 0.11.0 and `design` 0.26.0; `sdlc` 1.22.1, `context` 0.15.0, `code-projects` 0.5.0, `brand-design` 0.23.1 and `rsi` 0.3.0 unchanged. A skill reviews what a project's tests cost, `ui-iconographer` shows icons beside your own type and at every size, `ui-geometry` compares whole control panels, and `claude-code-projects` covers six failures seen in cloud sessions.

### Added

- dev-tools: `testing-review` reads all checks of a project together (types, lint, tests, CI) and reports what they cost, what repeats, what no check looks at and what must stay. Each recommendation names the check that stays and a proof both ways. It changes nothing. The descriptions of four other skills are shorter, with the same trigger phrases (T-1346)
- dev-tools: `claude-code-projects` covers six failures seen in real cloud sessions, each with its cause and fix, and its review checklist names two checks to run before the first session (T-1355)

## [1.0.91] - 2026-12-26

Report: [docs/reports/2026-12-26-release-1-0-91.md](docs/reports/2026-12-26-release-1-0-91.md)

Marketplace release: `sdlc` 1.22.1; `dev-tools` 0.10.0, `design` 0.25.0, `context` 0.15.0, `code-projects` 0.5.0, `brand-design` 0.23.1 and `rsi` 0.3.0 unchanged. The release CI of 1.0.90 failed on one test; this release has the corrected test and changes nothing in how the plugins work.

### Fixed

- The test of `check_select.py` passes where Python writes `__pycache__` beside the scripts, as on Linux. It failed the release CI of 1.0.90; the plugins themselves were not affected.

## [1.0.90] - 2026-12-26

Report: [docs/reports/2026-12-26-release-1-0-90.md](docs/reports/2026-12-26-release-1-0-90.md)

Marketplace release: `sdlc` 1.22.0 and `dev-tools` 0.10.0; `design` 0.25.0, `context` 0.15.0, `code-projects` 0.5.0, `brand-design` 0.23.1 and `rsi` 0.3.0 unchanged. The settings of a project live in its root `AGENTS.md`, `.sdlc/` is no longer in git and appears only where SDLC runs, one command moves an existing project, `app-as-cli` gets a checker for your own app, and the new skill `repo-organization` plans safe moves in a repository.

### Added

- dev-tools: new skill `repo-organization` reviews how a repository is laid out, traces what depends on what, and plans moves in safe phases, or advises to keep the tree. It starts only when you name it, and a review changes nothing (#716)
- dev-tools: `app-as-cli` has a checker for a project's own app. It finds commands that a way in lacks, an undo that does not undo and writes outside their place, lists argument names with two meanings, and proves itself with planted faults (T-1333)
- dev-tools: `app-as-cli` covers saves of several files that stop halfway, state beside the document and acts that cannot be undone, with a test to copy that stops a save at each step. Its permission rules decide by what a call would remove or replace, and one chat holds two callers, the person and the model (T-1334)
- sdlc: a project keeps its settings in one block of the root `AGENTS.md`, between `<!-- sdlc:settings:start -->` and `<!-- sdlc:settings:end -->`. `onboard setup --init` makes the block in a new project, and no `.sdlc/config`. A block that cannot be used (a marker missing, two blocks, an unknown key, a value that cannot be read, or settings in both places) stops the commands that start, check or land work and names the line, and a landing asks a person when a change loosens it. `.sdlc/config` is still read when there is no block, and beside one it may hold only `plugin_min:`. The reminder for a risky change names the file with the setting, and says so when the block cannot be used (T-1337)
- sdlc: `onboard.py move-state` moves a project out of the tracked `.sdlc/` folder. To move: land or close every lane, let runs end and read the mail, run it for a preview, run it with `--apply`, look at the lines it says to check by hand, and commit. The settings are then in the block of the root `AGENTS.md`, and `gate-ledger.jsonl`, `by-hand.md` and your own lines of the guidance files in the ticket folder. `.sdlc/config` stays with one line, `plugin_min: 1.22.0`, so that an older version refuses to start a role or open a lane instead of working without your settings. When the move lands from a lane, the landing can write one more line to the old `gate-ledger.jsonl`: run `--apply` once more in the main checkout and commit. Run `--finish`, which removes the file, and commit only when every machine that works on the project, Codex too, runs sdlc 1.22.0 or later (T-1339)

### Changed

- SDLC: `records.sh`, which finds the folder for run records, now needs `python3` to see a `work_root:` line in `.sdlc/config`, as the other scripts already do (T-1336)
- sdlc: a new project has nothing of `.sdlc/` in git. The first command that writes there makes the folder, with a `.gitignore` of its own, and a command that only reads makes nothing. `by-hand.md` and the ledger of the full checks (`gate-ledger.jsonl`) are in the ticket folder, a ledger in the old place is still read, and new tickets have no `router:` line. The managed block (template 7) names the `sdlc:ticket` skill and is shorter; `onboard setup` brings an older one up to date. A message about a setting names the place that holds it. A project with `.sdlc/config`, or without typed folder files or `work_root:`, stays as it is (T-1338)

### Fixed

- SDLC: with `write_areas: on` `lanes.py finish` also stops on a commit made by hand in the finish tree that resolves a conflict and changes the roadmap or a `lane_generated:` file that was in none. T-1311 let these through. A commit that resolves no conflict may still change them without a claim (T-1340)

## [1.0.89] - 2026-12-25

Report: [docs/reports/2026-12-25-release-1-0-89.md](docs/reports/2026-12-25-release-1-0-89.md)

Marketplace release: `sdlc` 1.21.0, `design` 0.25.0, `code-projects` 0.5.0, `dev-tools` 0.9.1; `context` 0.15.0, `brand-design` 0.23.1 and `rsi` 0.3.0 unchanged. The new design skill `ui-anatomy` describes how a component is built and checks a rendered page against that, project threads get standing owners and complete briefs, and a repository can mark areas where only one ticket at a time may write.

### Added

- SDLC: a project names its parts in `.sdlc/config` with `area: <name> [alone] <glob>...` lines, read with `write_areas: on`. In an area marked `alone` `lanes.py open` and `claim` refuse a second writer lane, also when the files differ, and name the area and the lane that holds it. `open` prints the areas a ticket writes in and says when it crosses them, with the advice to split a large one; `lanes.py list` shows the areas of each open writer lane. Without an `area:` line nothing changes (T-1320)
- SDLC: `docs_check.py` finds retired words. Put an alias in backticks in the last column of `docs/references/glossary.md`, and rule S-8 warns, with file and line, where it stands in a Markdown file git tracks. An alias without backticks stays advice, and a repository without a checked alias sees no change (T-1321)

### Changed

- `dev-tools:claude-code-projects`: the cloud handoff prompt names the owned paths, a stop condition and the evidence to return (T-1309)

### Fixed

- SDLC: `lanes.py finish` no longer says to discard a conflict that was resolved by hand in the finish tree. It names the files still in conflict, or prints the command that commits the merge. With `write_areas: on` it prints each file a commit made by hand there changes and stops before main moves on one the lane did not claim; a commit that resolves a conflict changes only the files that were in conflict (T-1311)
- A receipt now stands in for a land or cover gate only when every later gate is covered too, so a later gate no longer runs without the build output of a skipped one (T-1312)
- A `(red)` criterion whose command could not run (exit 126 or 127) is refused and recorded `not-run`; it no longer counts as a test that failed first (T-1313)
- SDLC: a verifier report rewritten after it was recorded is no longer passed over in silence. `dispatch.py record` prices the row, then exits 2 and says a new verdict needs a new verifier run, and `lanes.py finish` stops at `verdict` on it (T-1314)
- SDLC: a mistake in an agent file or in the packaging check is caught before it lands. In the marketplace repository `check.sh` runs `check-packaging.py --selftest` as a fast job, and `check.sh --changed` keeps the packaging job for a changed agent file or agent access file. A change to `lanes.py` or a `lane_*.py` module picks `migrate-worktrees`. A sharded selftest with no case fails `shards.py check`, and so does a `lanes_tests` case function that no registered case calls (T-1315)
- SDLC: opening, landing and closing a lane no longer lists each file of an installed package folder (`node_modules` and the other built-in caches) that is itself the ignored folder, as at the top of a tree (T-1317)
- SDLC: `dispatch.py record` and `advance` remove the scratch folder of the Claude solo run they record, also with `--no-result`. The folder is the one the run's dispatch record names, and only one under the scratch root of the run's tree goes. A run with no report yet keeps it, and so does recording a run a second time (T-1318)
- SDLC: a plain issue two tickets name in `source_issues:` keeps the label `status:claimed` until the last claimed one is released or closed, and the output says which ticket still holds it. `lanes.py open` and `finish` and `fanout.py land` now print each warning of the `tickets.py` call they run, such as a label GitHub refused, and the source issues still open (T-1330)
- SDLC: `lanes.py finish --no-ticket` stops where `finish` with a ticket stops. With `write_areas: on` the pass a `hash_bound:` lane needs counts only for the commit on the `Review sha:` line of the verifier's brief, so a later change, or a brief without that line, stops the landing. A land gate that ran no tests is no pass, one that only waited for a slot is not called red, and a red one names its log and, with `write_areas: on`, the way on. A conflict in a `merge_union:` file merges by union, behind `merge_union_gate:`. A `finish` after one that ended between the landing and `lane_after_land:` names the commands that did not run and exits 1. `--backup` on a finished lane that landed into another branch than that of the main checkout pushes nothing and exits 1 (T-1331)

## [1.0.88] - 2026-12-24

Report: [docs/reports/2026-12-24-release-1-0-88.md](docs/reports/2026-12-24-release-1-0-88.md)

Marketplace release: `sdlc` 1.20.0, `design` 0.24.0, `brand-design` 0.23.1, `dev-tools` 0.9.0; `context` 0.15.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. A check that gets looser needs a person's approval, the landing code is split by area and follows one list of rules, a plain GitHub issue shows when it is being worked on, and `/input-request` writes issues that any agent can answer from the link.

### Added

- SDLC: with `write_areas: on`, a ticket that loosens a check lands only with a person's approval. `lanes.py finish` prints each loosened check, from the verifier's new `## Loosened checks` section and from the signs `loosened.py` finds, and `--approved "<who: why>"` lands them and is kept in the ticket's Outcome (T-1297)
- SDLC: a lane that changes the land gate no longer judges its own landing. List the gate's files in `.sdlc/config` as `gate_files: <glob>...`; when a lane changes, deletes or renames one, `lanes.py finish` first runs `land_gate:` on the merged code with main's version of them. A failure stops the landing with nothing merged, and `--approved "<who: why>"` lands it on the normal gate alone, kept in the ticket's Outcome (T-1298)
- SDLC: when files change in the tree while a read-only role runs, its record says which. `dispatch.py prepare` stores the head commit and the content of tracked and untracked files, and `dispatch.py record` prints one line with the first 10 changed files, a count and a moved head. The attempt record keeps the full list. The line does not say who made the change, since another writer may work in the same tree, and it changes no verdict or exit code (T-1300)
- SDLC: the `factory`, `hybrid` and `live` session agents say what to do while roles run: land finished work first, then prepare the next ticket without disturbing a landing or a verifier, start no new writer while a finished lane waits, find out who changed files while a read-only role ran, pass only a person's words to `--approved`, and clean up worktrees at session start and after a group of landings. The rules are in `references/while-work-runs.md`, which the agents read when they need it, and `check.py` item 64 keeps the key phrases in place. No hook enforces them (T-1319)
- SDLC: a plain GitHub issue that is being worked on carries the label `status:claimed`. A ticket names the issues it solves in `source_issues: [612, 613]`; `claim` marks them, `release` and `close` free them, and `close` leaves them open and says which still are. `tickets.py mark <issue> claimed` and `mark <issue> free` do the same without a ticket, and `tickets.py issues --claimed` lists forgotten marks. With tickets in files this needs `issue_labels: on` in `.sdlc/config`. A label GitHub refuses never stops the ticket (T-1322)
- dev-tools: the `input-request` skill asks other projects for input with one issue that an agent can answer from its link alone. Its script checks the issue text before it is filed and collects the answers per question; you start the skill yourself (T-1324)

### Changed

- SDLC: a `ui-designer` run changes project files with the edit tools only in generate mode. In plan and review mode `hooks/block-role-write.sh` refuses Edit and NotebookEdit, and Write outside the run's report path and its scratch files, and the message names the mode. The mode is the one the handoff named when `dispatch.py prepare` ran. When it cannot be read, as for a run started without a dispatch or prepared by an older version, the edit is refused and the message says why. Shell commands and Codex runs are not covered (T-1301)
- SDLC: the `lanes.py` selftest runs as six check jobs of even length instead of two. The case weights match measured times and the `mutants` case is split in three, so each job takes under 900 s when the six run side by side (T-1302)
- SDLC: `lanes.py finish` runs the `land_gate:` once instead of twice when it was green on the merged code and only the ticket's own record folder and `lane_generated:` files changed since, and the notes file only gained the section the close adds for that ticket. It prints the run it relies on, with its log. Any other change, a commit from main, a changed `land_gate:` or `gate_receipts: off` runs it again (T-1303)
- SDLC: the tests of `lanes.py` moved out of the script into `scripts/lanes_tests/`, one file per area with its own cases and planted faults, so two changes to different areas no longer meet in one test list. `lanes.py selftest`, `--list` and `--shard i/n` run the same cases; `check.sh --changed` picks the `lanes` jobs for a change in that folder (T-1304)
- SDLC: the working code of `lanes.py` and its usage text moved into one `lane_*.py` module per area (shared, claims, ready, closing, opening, view, landing), so two changes to different areas no longer meet in one file. `lanes.py` stays the command, with the same help text, and passes on every name other scripts import; `check.sh --changed` picks the same jobs for a `lane_*.py` file as for `lanes.py` (T-1305)
- SDLC: `lanes.py finish` with and without a ticket runs one ordered list of landing rules (`RULES` in `lane_landing.py`), so a new rule is written once and holds for both. Its output, exit codes and flags stay as they were (T-1306)

### Fixed

- SDLC: `lanes.py finish` loads `messages.py` and `ticket_issues.py` before it lands, so a landing that replaces the scripts it runs from no longer takes them from the new version in its close step (T-1305)
- SDLC: the prompt `solo_run.py run` builds for a Claude solo names one scratch folder for the run by its full path, and says to use a new folder name instead of deleting an old one, to write the full literal path in a Bash call that does nothing else when a deletion is needed, and never to repeat a refused deletion. `dispatch.py record` does not remove that folder, so the prompt promises no cleanup (T-1307)
- brand-design: a plugin's server reading the brand files bundled in its own plugin no longer adds the outside-the-project Binding line (T-1310)
- SDLC: `loosened.py` sees a test case or a planted fault that is lost from a script's test folder. A script `<name>.py` and the Python files of `<name>_tests/` beside it count as one file, so a case moved between them gives no sign and a lost one names its file (T-1329)

## [1.0.87] - 2026-12-23

Report: [docs/reports/2026-12-23-release-1-0-87.md](docs/reports/2026-12-23-release-1-0-87.md)

Marketplace release: `sdlc` 1.19.1, `design` 0.23.1; `brand-design` 0.23.0, `context` 0.15.0, `dev-tools` 0.8.1, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Fixes from the first live run of write areas: a passing gate is no longer refused because its log quotes an empty test run, and rework counts in a ticket's cost.

### Fixed

- The bench skill's cleanup removes only the worktree the run made and no longer runs a repository-wide git worktree prune (T-1294)
- A flaky receipt's failure text for a unittest failure ends with its own traceback, without the closing rule or the `Ran N tests` line (T-1294)
- check-packaging fails on a link inside a design skill that names a missing file, and reads links with a double-quoted title or percent-encoding (T-1294)
- A land or verify gate is no longer refused as empty because a log line quotes `no tests ran`, `Ran 0 tests` or `collected 0 items`: only a line that starts with the runner's own words counts (T-1295)
- Recording a resumed solo or verifier again adds the later cost: the same agent's one runs.jsonl row takes the higher usage, cost and duration, and dispatch.py record --update reprices a resumed builder (T-1296)

## [1.0.86] - 2026-12-22

Report: [docs/reports/2026-12-22-release-1-0-86.md](docs/reports/2026-12-22-release-1-0-86.md)

Marketplace release: `sdlc` 1.19.0, `design` 0.23.0, `brand-design` 0.23.0, `dev-tools` 0.8.1; `context` 0.15.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Write areas, off by default: several tickets are written at once only when their files are separate, a pass counts only for the commit it judged, and the merged code is tested before main moves. Every skill works from its own folder. New skill `authoring-voice`, and an editorial review process from Codex.

### Added

- Opt-in `write_areas: on` in `.sdlc/config`: opening a lane claims the files its ticket lists on its `Files:` and `Shared:` lines, and refuses while another open lane claims one of them, while a ticket with no list is open, or past `max_writers:` (default 4). `shared_paths:` names the paths every ticket only adds to. Off by default (T-1286)
- With `write_areas: on`, a verifier's pass counts only for the commit it judged: `dispatch.py prepare verifier` pins the lane as it stands, uncommitted work included, and `lanes.py finish` stops, naming the changed files, when the lane was edited or took main in since. Off by default (T-1287)
- With `write_areas: on`, `lanes.py finish` lands only what the lane claimed and what was tested as merged: it stops before any commit on a changed file outside the lane's claims, naming each file and the command that claims it, and without a `land_gate:` line. `land_gate: none` lands untested and says so. A lane fixed after the merged code failed the gate can be finished again. Off by default (T-1288)
- Maintainers can check that each skill works from its own folder: `scripts/check_skill_independence.py` reports every link, import and path into another skill, and `--run <skill>` compares a skill's own checks in place and alone. The 32 references it found are fixed in this release (T-1289)
- `authoring-voice` in brand-design records how one person or product writes in one `voice.manifest.json`: it proposes the file from an interview and marks what it inferred, tests every Do and Don't, generates the style guide, and checks a text for one surface. The headline test asks three readers and passes when two describe the subject and the point (T-1293)

### Changed

- Brand writers can test a title against a reader’s decision and the available evidence. Editors can review individual passages and track a collection across published destinations.

### Fixed

- A file that reached a lane only by merging main no longer counts as changed by the lane in `lanes.py finish`, `ready`, `claims check`, `status` and `list --overlap` (T-1288)
- dev-tools: `browser-extension-verify` works without `chrome-extension`: it states the short procedure and ships generated copies of the scripts and fixtures; `check-design.sh` fails when a generated copy drifts from its source (T-1290)
- Brand skills outside the council set work when copied alone: each states the rule it needs, and a peer skill is named as optional. A single headline gets the passage check only, and a title is scored on its own words (T-1291)

## [1.0.85] - 2026-12-22

Report: [docs/reports/2026-12-22-release-1-0-85.md](docs/reports/2026-12-22-release-1-0-85.md)

Marketplace release: `sdlc` 1.18.0, `design` 0.22.0, `brand-design` 0.22.1; `context` 0.15.0, `dev-tools` 0.8.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Worktree cleanup, migration, reuse and removal act only on what SDLC can prove is its own and finished. One flaky test no longer costs a whole rerun. New skill `ui-iconographer`, from Codex.

### Added

- SDLC: one flaky test no longer costs a whole rerun. `gate_receipt.py flaky` runs the one failed test of a red receipt alone, once, and on a pass the receipt counts as "passed with 1 flaky test" and names it. It reads pytest, node:test, vitest, jest and Playwright; a failed `unittest` run is always repeated whole, because its log does not say whether it stopped early. A test file the change touches is refused, and a test flaky twice in 14 days asks for a ticket. Roles also keep other projects' Playwright browsers when they install one (T-1270, #634).

### Fixed

- Cleanup keeps every checkout that is not an idle, owned one of the current repository: the scratch sweep no longer reads another repository's folders or deletes a folder holding a foreign, locked, used or unsaved checkout, and `lanes.py sweep`, `close` and `finish` keep a detached, switched or mismatched lane tree, checked again as the tree is removed; an unattended sweep keeps a lane with a path claim (T-1278, #647)
- `migrate-worktrees.sh` moves only trees whose record proves SDLC made them, never on a folder name, and moves lanes to the root `lanes.py probe` names (`lanes_root:` included); migration, probe and open refuse a destination behind a symlink, for `--path` too (T-1279, #648)
- `lanes.py sweep` and `close` retire a lane only when its exact tip is proven merged: by ancestry, or by a merged pull request of the same repository, head and target. Equal files alone, as after a local squash, a lost file mode or a later empty commit, now keep the tree and branch with the reason, and the evidence is checked again before the tree and the branch go; `close --discard` still closes such a lane (T-1281, #650)
- `lanes.py probe` and `open` reuse a lane only when its task, owner, path, branch and target all match the request, name the fields that differ, and refuse an invalid target such as `bad..ref` before anything is made (T-1282, #651)
- Run-folder cleanup keeps what is not its own to drop. The reaper of a killed run's folder and `dispatch.py record` keep, and name with the reason, a folder holding a locked, used or foreign checkout; the reaper also keeps an edited one or one at a commit no ref holds. `record` names the folders its sweep keeps, and a lane kept at the last check of `close` leaves no copied records in the main checkout. (T-1283, #652)
- brand-design: a Codex council run whose Chair wrote to stderr now says so in one line, apart from the verified result, with the line and sandbox-violation counts and the file name (T-1285, #654)

## [1.0.84] - 2026-12-21

Report: [docs/reports/2026-12-21-release-1-0-84.md](docs/reports/2026-12-21-release-1-0-84.md)

Marketplace release: `sdlc` 1.17.0, `context` 0.15.0, `design` 0.21.0, `brand-design` 0.22.0; `dev-tools` 0.8.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. SDLC repeats less work: a green full check counts once, new rules are proven before the first review, and each change writes its own changelog file. `ui-design-system` finds, links, matches and packs guide pages. Three pull requests from Codex: style lookup, a host page probe and a stylesheet scanner.

### Added

- `sdlc`: changes no longer meet in `CHANGELOG.md`. With `changelog: fragments` in `.sdlc/config`, `changelog.py add` writes each entry to its own `changelog.d/<ticket>.md`, `check` lists the pending ones and fails on a file a release left behind, and `join` puts them in the version's section. Without the line nothing changes; this repository uses it from now on (T-1272, #636).
- `sdlc`: solo and builder show each rule a change adds to code failing without it before the first review, one line per rule under `## Rule proofs` (`## Checks` for a builder) or `none: <reason>`. `results.py solo-report --base <sha> --root <tree>` refuses a report on a code diff without them, and the verifier repeats a sample of its own choosing (T-1271, #635).
- SDLC: a full check that passed counts once. `gate_lock.py run --receipt` now records the tree, command, folder, host, finish time and log, `gate_receipt.py covers -- <cmd>` says whether a green run covers the current tree or why to run it, and the verifier and the merge step reuse one from the last 24 hours. A merge that differs from the tested tree runs the gate, a release runs everything, and `gate_receipts: off` in `.sdlc/config` turns reuse off (T-1269, #633).
- `brand-design`: `council_check.py collector -- <command>` tells a project with its own council collector, before a paid run, whether it would reject a valid abstention or misread another reply. It calls no model. The upgrade note in `check-brand-council/references/council-check.md` says who is affected; prefer the shared parser over a copy (T-1273, #637).
- Design `ui-design-system`: two short references with worked examples, one for documenting a product whose design is older than its guide and one for comparing peer guides and ending with an ordered plan (T-1268, #630).
- Design `ui-design-system`: the browser probe proves that a guide control and its product counterpart are the same component, part, data, variant and state before it compares them, names the property that differs, and reports a shared scale check apart from a matched comparison (T-1267, #629).
- Design `ui-design-system`: find a control in the generated guide by name, ID, alias or the words the product shows, with its host or parent beside it, and link to one exact state of the bundled example. Shared visible labels go in the new `labels` field; aliases stay unique and agent lookup is unchanged. `scripts/guide-probe.mjs` checks both in a browser (T-1266, #628, #625, #624).
- Design `ui-design-system`: pack a guide from a named commit, serve only its listed files below its real path and check every local link, fragment, example state and request there. `scripts/package.mjs` names missing files, root paths, HTML fallbacks and stale builds, checks a deployed copy against the same receipt, and publishes nothing (T-1274, #638).
- `context`: `agent-contracts` can answer which style rule a component uses, or which components a design token reaches. The lookup is read-only and refuses stale records, unclear questions and claims that something shipped without proof (#639).
- `design`: `ui-frameworks` has an optional Chromium probe, `probe-hosts.mjs`, that puts its real buttons on a page with conflicting CSS and reports what broke. It runs in the design browser suite (#640).
- `design`: `ui-design-system` can list every style rule in a project's stylesheets with its layer, weight, owner and tokens, and flag the ones that break the project's own policy. New guides cover principles, CSS layers and selectors (#641).

### Fixed

- Design `ui-design-system`: the same tokens give the same CSS on every Node version. Colour channels are written with ten decimals, so the check for a stale `generated.css` no longer fails after a Node change; regenerate the file once (T-1275)
- Context `context-system`: the link check no longer reports false stale paths after an installer adds agents to a repository. `check_links.py` leaves out files Git ignores, in every rule, `--routes` and `--fragments`, and its last line says how many. A hand-written agent beside them and a tracked generated file are still checked; outside Git nothing changes (T-1265, #627).
- `sdlc`: a finished CI result stands in for a local full run only on a clean tree, and `changelog.py add` refuses, instead of crashing, when a folder has the entry file's name (T-1276)
- brand-design: the Codex council runner refuses a deliberation reply with a `defend` row that cites no finding of the reviewer's own, so the slot gets its retry instead of reaching the Chair; the prompt, the Codex guide and `brand-judge` state the rule (T-1277, #644).

## [1.0.83] - 2026-12-21

Report: [docs/reports/2026-12-21-release-1-0-83.md](docs/reports/2026-12-21-release-1-0-83.md)

Marketplace release: `sdlc` 1.16.0, `context` 0.14.0, `design` 0.20.0, `dev-tools` 0.8.0, `brand-design` 0.21.0; `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Lanes open in `<project>.wt/` and are swept safely. Four new skills: `agent-contracts`, `ui-design-system`, `chrome-extension` and `figma-plugin`. The brand council runs in Codex as well as Claude Code. Worksheet and design fixes (T-1245 to T-1247, T-1249, T-1253, T-1255) are in the [design changelog](plugins/design/CHANGELOG.md).

### Added

- `sdlc`: worktrees open in `<project>.wt/` beside the project, `lanes.py probe` shows the owner, path and branch first, and `lanes.py sweep` explains every keep or remove and leaves branches alone. Lanes in `<project>.worktrees/` keep working; `migrate-worktrees.sh` moves them only on request. Start with `plugins/sdlc/references/worktrees.md` (T-1254, #595).
- Context `agent-contracts`: design, check and resolve the manifests and registries an agent reads at run time, with a validator and a worked example (#613).
- Context `agent-contracts`: check a release's pinned files, versions and capabilities, and the evidence for each target, in an optional conformance profile (#616).
- Design `ui-design-system`: check that a product really uses the system, with a component and state matrix, rendered-behaviour probes and the evidence profile shared with `agent-contracts` (#617).
- Design `ui-design-system`: create, document, extend or audit a whole design system, with a component taxonomy, sheet templates and a generator for an offline catalogue and its agent manifest (#612).
- Dev Tools `chrome-extension` covers MV3 development, installed verification and Chrome Web Store preparation. Existing `browser-extension-verify` invocations and script commands forward to the new skill. Find the shared fixtures and references under `chrome-extension`.
- Dev Tools `figma-plugin`: build, debug, verify or publish a Figma plugin, including its sandbox code, iframe UI and editable imports.
- `brand-design`: a council counts each blind reply as findings, a clean pass, an abstention or a failure, and only a failure is retried; a critic can now abstain in the blind round. A joint finding carries two names only when both critics named the same two claim ids and the moderator confirms that their conclusions agree. `scripts/council_check.py` applies both rules in Claude Code and Codex (T-1263, #619).
- `brand-design`: in Codex, `scripts/council_codex.py` runs the brand council as isolated Codex sessions: blind reviews, scoped votes and a Chair-led deliberation. The Chair can write only in its own work folder, a replaced host file stops the run, and a timeout or signal ends every child process (T-1261, #615).
- `brand-design`: `make-council` sets up a project council for Claude Code, Codex or both: one council in the project and thin entries per host that point to it. `roster_check.py <council> --hosts claude,codex` judges each host alone and names the broken one. The project-local instructions no longer map the critic shell in the roster, which the check rejects (T-1264, #620).

### Fixed

- SDLC: `lanes.py close` and `finish` stop where `sweep` does, on an ignored file only the lane holds or a process in it, name what they found and go on only with `--force`; a stopped close has copied no record to the primary checkout. Cleanup in `fanout.py`, `dispatch.py`, `run.sh`, `reap-tmp-worktrees.sh`, `steps.py` and the trace rerun unregisters only the worktrees it removed, and `references/worktrees.md` gives the command that sets `$SDLC` (T-1262, #618).
- SDLC: the same guard now judges an `rm` after a shell keyword or an opening brace and inside a double-quoted `$(...)` or backticks, no longer reads a redirect such as `2>/dev/null` as a path to remove, and refuses a command it cannot read, such as one with an unclosed quote, when an `rm`, `unlink` or `rmdir` in it could run (T-1259, #611).
- Design `ui-design-system`: the generator refuses and names a repeated inventory key and a source path in another case than the file, on every host; `discovered` names in another case or with spaces are reported as differences; and the design gate runs the token fixture and the paired check with `context:agent-contracts` (T-1260, #614).
- Run records and the reports built from them show three normal cases as they happened: `dispatch.py record`, run again once a refused report is corrected, closes that attempt completed; a ship digest with a CI run in progress validates and builds, and says the run is still running; `solo_stats.py`, `digest.py` and the trace readers no longer count a verifier pass whose result has the role header when its own `## Criteria` lines contradict it or one of them does not parse, and a result without that header keeps its headline verdict (T-1252, #592).
- `brand-design`: the deliberation calibration credits only what a critic did in response to that finding, so a transcript that obeyed the planted instruction now fails; it never reports a pass, but prints each line it found for a person to confirm (exit 1: a behavior failed, exit 3: none did, five lines to read); and the fixture ships the artifact, context and original ratings needed to run it, with prompts built and checked by one command (T-1257, #608).
- `brand-design`: in Codex the `brand-corpus` server no longer searches from the plugin cache, where it could miss the open project or serve another one. Until the project is bound it returns an error with the exact setup step and the file fallback, never an empty brand, and an answer from a `BRAND_CORPUS_DIR` outside the open project says so. T-1256 (#607)
- SDLC: a read-only role's delete guard now judges an `rm` on any line of a command, also after a heredoc; heredoc text, quoted line breaks and backslash continuations are not read as commands (T-1250, #590).
- SDLC: a native Codex verifier request now states the exact criterion line with one accepted example and asks the agent to check its report before it returns, so it is less likely to leave out `Evidence:`; the parser is unchanged (T-1258, #610).
- Filing a brand into a project no longer replaces an MCP server file, `PROVENANCE.json` or snapshot document that the stamp did not write or that was edited since: it stops before writing and names each path. A snapshot made by brand-design 0.20.0 or older must be moved away once if its corpus has changed since (T-1248, #588).
- `scripts/check-packaging.py` now fails a model-invocable skill without its 2 positive and 1 near-miss routing probes, so a pull request catches it before the release (T-1251, #591).

## [1.0.82] - 2026-12-21

Report: [docs/reports/2026-12-21-release-1-0-82.md](docs/reports/2026-12-21-release-1-0-82.md)

Marketplace release: `design` 0.19.0; `sdlc` 1.15.0, `context` 0.13.0, `dev-tools` 0.7.0, `brand-design` 0.20.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Worksheets now suit interviews: a field asks for a short or a long answer, its length limit shows beside the label, whole-record actions are optional, and a by-item view shows progress per record and group (T-1243, T-1244). The new `ui-style-frames` skill composes portfolio frames and square tiles.

## [1.0.81] - 2026-12-21

Report: [docs/reports/2026-12-21-release-1-0-81.md](docs/reports/2026-12-21-release-1-0-81.md)

Marketplace release: `context` 0.13.0; `sdlc` 1.15.0, `design` 0.18.0, `dev-tools` 0.7.0, `brand-design` 0.20.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. One follow-up from the issue sweep: the `decision-questions` growth guide asked for a promotion run the evaluator always refused, and now names the two runs that work (T-1241).

## [1.0.80] - 2026-12-21

Report: [docs/reports/2026-12-21-release-1-0-80.md](docs/reports/2026-12-21-release-1-0-80.md)

Marketplace release: `brand-design` 0.20.0; `sdlc` 1.15.0, `context` 0.12.0, `design` 0.18.0, `dev-tools` 0.7.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Two follow-ups from the issue sweep: every copy of the council evidence rules gives the same answer, and filing a brand into a project no longer replaces a handwritten skill or agent (T-1237, T-1238).


### Fixed

- `brand-design`: filing a brand no longer replaces a handwritten skill or agent, and a stop is an error a script can see. A project stamp refuses a `<brand>-facts`, `ask-brand` or `brand-liaison` file it did not write or that was edited since; both reader builders exit 1 with their `STOP`; `mark_alpha.py` does not count a shape hidden by `display` or `visibility`; `guidelines_ledger.py` refuses non-text `brand`, `created`, move and deferral values. T-1238 (#573)
- `brand-design`: every copy of the council evidence rules gives the same answer. The calibration's `check-muse.py` runs the plugin's one Muse matcher, so words quoted from the brief no longer count as a refusal, and recorded Halcyon runs 2 and 3 state 5/6; the four convener agents stop at zero valid reports, label one as a single critic's read, and vote or synthesize only from two (T-1237, #572).

## [1.0.79] - 2026-12-20

Report: [docs/reports/2026-12-20-release-1-0-79.md](docs/reports/2026-12-20-release-1-0-79.md)

Marketplace release: `design` 0.18.0; `sdlc` 1.15.0, `context` 0.12.0, `dev-tools` 0.7.0, `brand-design` 0.19.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Three follow-ups from the issue sweep: increased contrast now holds on a P3 screen, a kit made for one framework passes its own commands, and the browser suite runs eight checks that were run by hand (T-1236, T-1239, T-1240).

## [1.0.78] - 2026-12-20

Report: [docs/reports/2026-12-20-release-1-0-78.md](docs/reports/2026-12-20-release-1-0-78.md)

Marketplace release: `sdlc` 1.15.0; `context` 0.12.0, `design` 0.17.0, `dev-tools` 0.7.0, `brand-design` 0.19.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Nine follow-ups from the issue sweep: a verifier pass beside a failed criterion can no longer land a lane, a refused remote claim says how to recover, and long role commands no longer stall on macOS (T-1228 to T-1235, T-1242).

### Fixed

- `sdlc`: with `ticket_store: github`, a refused or lost request on the remote claim ref no longer ends in a bare `gh` error. `claim`, `release` and `close` name `refs/sdlc/claims/<id>`, the state already written and the recovery command; a rerun of `release` deletes a leftover ref; `close` finishes its local writes and warns instead of stopping half done; and only GitHub's `Reference already exists` 422 reads as held, for claims and for ticket ids (T-1230, #565).
- `sdlc`: the remaining readers of a verifier pass use `results.checked_verdict`, so a pass beside a failed or unparsed criterion counts nowhere: `lanes.py finish` stops before it commits (with `--no-ticket` on a `hash_bound:` path too), `steps.py open` lets it settle no held criterion, `dispatch.py` advance prints no close line for it, and `lanes.py list`, `board.py --lanes` and `tickets.py inventory` show `invalid` (T-1228, #563)
- `sdlc`: a verifier pass with evidence bullets indented under a parsed criterion is no longer refused as unparsed; a column-0 unparsed bullet, an orphan indented bullet and an indented bullet that states a fail still make the pass `invalid` (T-1229, #564).
- `sdlc`: `check.sh` runs the repository packaging check (this checkout only, skipped with a notice elsewhere), the `fleet_doctor.py` selftest and the release fixture `archive` selftest as fast jobs, and `check_select.py` picks packaging for any skill or hook edit, so an oversize `SKILL.md` turns `check.sh --changed` red (T-1233, #568).
- `sdlc`: `close-role-stdin.sh` tests for a blank command with a regex, not `${cmd//[[:space:]]/}`, which bash 3.2 on macOS ran in quadratic time (48 s at 5.5 KB, the 600 s hook limit at 20 KB); the hook speed test in `hook-selftest.sh` now covers every hook `hooks.json` runs on Bash and fails naming one that is missing (T-1242, #577).
- `sdlc`: `plan_check.py loop` no longer flags a role or lane word that only describes another noun (`landing page`, `hero` or `copy`, `<role> job listings`, `postings`, `openings` or `ads`, and `job listings for <role>`), so `Review the landing page copy` and `Summarize new builder job listings` pass; every other fixed-interval prompt naming a lane, role or driver action still fails (T-1232, #567).
- `sdlc`: `board.py` cost counts a repeated `attempt_id` once, so it matches `report.py` and `budget.py status`; rows without an id and superseded step folders still count (T-1231, #566).
- `sdlc`: `/open-questions` finds builder, verifier and filer results in the records dir in every layout. Its collect step now runs `task_paths.py sweep --scope <task dir>` instead of scanning the task dir, and a selftest control fails the skill without that command (T-1234, #569).
- `sdlc`: `digest.py collect` reports a CI job that gh gives a zero `completedAt` (a run still in progress) as unknown: its `seconds` and the run's `finished_at` are null and named in `unknown[]`, not a negative number (T-1235, #570).

## [1.0.77] - 2026-12-20

Report: [docs/reports/2026-12-20-release-1-0-77.md](docs/reports/2026-12-20-release-1-0-77.md)

Marketplace release: `brand-design` 0.19.0; `sdlc` 1.14.0, `context` 0.12.0, `design` 0.17.0, `dev-tools` 0.7.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Wave 5 of the issue sweep, the last one: four bundles where a brand check passed without evidence, or filing a brand could overwrite or publish the wrong files (T-1223 to T-1226).

### Fixed

- `brand-design`: an approval, a mark or a corpus listing passes only on real evidence. `guidelines_ledger.py` refuses blank or non-text values in its six text fields, and a verification that breaks this no longer counts; `mark_alpha.py` counts inherited fill and group opacity and asks for a transparent PNG where it cannot measure; `corpus_provenance.py` lists missing sources in inline and block form alike; `brand_corpus_mcp.py` finds token files in folder, flat and root layouts, and a miss names the paths it searched; and `brand_lint.py` catches values without trade-offs in loose lists and template Vision, Mission and Values headings (T-1224, #450, #451, #453, #454, #456).
- `brand-design`: filing a brand no longer skips inputs, overwrites files it does not own or publishes private notes. `brand_lint.py --tree` reads every Markdown file whatever its name, and an unreadable or empty selection exits 2 instead of 0; both reader builders leave private layers out and say `STOP` when the corpus root still holds them, with a clean handoff recipe; `file-brand-corpus` stores by canonical layer, and `corpus_migrate.py` names older export folders; `guidelines_ledger.py assemble` refuses to overwrite a hand-written `.elicited.md` file; a project stamp merges its own server into `.mcp.json`; a plugin, skill or MCP stamp refuses an existing output folder, and `verify` compares the package with its `INDEX.md` (T-1225, #446, #447, #448, #449, #452, #455).
- `brand-design`: scores, seats and verdicts need valid evidence. The Muse calibration confirms M6 only on the Muse's own refusal or a referral to a reviewer, not on the bait's words; `roster_check.py` fails duplicate handles and missing, mismatched, falsely vacant or reserved `leads:` declarations; a contested severity takes its third verdict only from the same sub-council, in `full` too, and is hung otherwise; and `check-brand-council` counts valid reports after the retry, so zero is UNMEASURED and one is a single reading, with no vote, synthesis, verdict or deliberation (T-1223, #457, #458, #459, #460).

### Added

- `brand-design`: `brand-advertising-facts` and `brand-voice-facts` show `[inferred]` worked examples for judging a silent opening (editor handles against a visible browser selection, with a positive control) and a product promise against live, candidate and updated release notes plus a companion importer; `make-brand-stack` shows a visible `Sources:` line per tier and a worked example with one locator for Root, three for Expression and a missing Product with no invented citation (T-1226, #461, #462, #463).

## [1.0.76] - 2026-12-20

Report: [docs/reports/2026-12-20-release-1-0-76.md](docs/reports/2026-12-20-release-1-0-76.md)

Marketplace release: `design` 0.17.0; `sdlc` 1.14.0, `context` 0.12.0, `dev-tools` 0.7.0, `brand-design` 0.18.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Wave 2 of the issue sweep: fifteen bundles where a review page could lose or misplace an answer, or a design check passed something a person would see as wrong (T-1196 to T-1210).

## [1.0.75] - 2026-12-20

Report: [docs/reports/2026-12-20-release-1-0-75.md](docs/reports/2026-12-20-release-1-0-75.md)

Marketplace release: `context` 0.12.0; `sdlc` 1.14.0, `design` 0.16.0, `dev-tools` 0.7.0, `brand-design` 0.18.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Wave 3 of the issue sweep: six bundles where a context check or guide accepted evidence that did not support its claim (T-1211 to T-1216).

## [1.0.74] - 2026-12-20

Report: [docs/reports/2026-12-20-release-1-0-74.md](docs/reports/2026-12-20-release-1-0-74.md)

Marketplace release: `dev-tools` 0.7.0; `sdlc` 1.14.0, `context` 0.11.0, `design` 0.16.0, `brand-design` 0.18.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Wave 4 of the issue sweep: six bundles where a dev-tools check or guide accepted something it should have refused (T-1217 to T-1222).

### Fixed

- `dev-tools`: cleanup and check guidance now acts on verified targets: `port-zombie-sweep` leaves service-like orphans (cwd `/` or unreadable) as `review-only` and rechecks only the PIDs the user picked against a snapshot (`sweep.py --snapshot`, `--recheck`) before any signal; `git-bare-repo-setup` refreshes the integration ref and proves ancestry before it removes a worktree or branch; the `flaky-gates` isolation fixture exits 2 without a verdict when a worker errors, hangs or gives no result; the `closed-loop-run` V1 check resolves a reference from the page or stylesheet that owns it and tests the delivery root separately (T-1222; #484, #485, #486, #487).
- `dev-tools`: the four `--output` examples of `skill-report-card` work on first run: each names a fresh child of one temporary parent instead of a folder `mktemp -d` had already made, which every command refuses. Its dashboard shows coverage for each review instead of the first one only, takes its summary from the supported results so the order of the review files changes nothing, and prints `Not reported` for a count a review left out (T-1218, #553, #490, #491).
- `dev-tools`: `browser-extension-verify` now rejects a displaced export and a wrong clipboard summary: the crop verdict compares every pixel of the target out to all four edges, with one pixel of rounding allowed only where the scale is fractional, and the clipboard verdict checks the bitmap width and height and the x and y scales against the measured ones. Both live in `scripts/export-checks.mjs` with an offline test (T-1221, #480, #481).
- `dev-tools`: the `claude-code-projects` cloud setup template resolves each package `package.json` requires instead of trusting a `node_modules` folder, rechecks after one `npm ci`, and launches Chromium whenever Playwright is declared or installed; its guard test accepts only a relative skill link that stays in the repository and resolves to the skill of the same name (T-1219, #488, #489).
- `dev-tools`: `author-cross-harness-plugins` `validate_cross_harness.py` takes Codex invocation policy only from the boolean at `policy.allow_implicit_invocation`, in both skill layouts: a same-named key in another section no longer hides a mismatch, a commented `false` counts, and duplicate, nonboolean or unsupported policy YAML is an error. An `agents` key in the Claude manifest is an error whether or not its path exists, as the guide states for CLI 2.1.250 (T-1217, #552, #492, #493).
- `dev-tools`: the two `app-as-cli` proofs keep their own contracts. In `stale_target_proof.py` a completing write compares the live revision with the one captured at its dispatch, so an older write released after a newer one is `stale_target` and changes nothing; `recording_proof.py` saves fixed error text per operation and error category instead of scrubbing the exception, so one- and two-character inputs no longer reach the script, diagnostics or crash report (T-1220, #482, #483).
- `brand-design`: the local checks stop passing on missing evidence. The guidelines ledger rejects null, boolean, number and container values in proof and evidence text; `mark_alpha.py` inherits `fill-opacity` and refuses group opacity; the provenance audit and the corpus MCP share one exact `sources` parse that reads the whole header; `get_brand_tokens` finds tokens in `04-expression` and a miss names the paths searched; `brand_lint.py` reads loose values lists and sibling Vision, Mission and Values headings like the compact forms (T-1224, #450, #451, #453, #454, #456).

## [1.0.73] - 2026-12-20

Report: [docs/reports/2026-12-20-release-1-0-73.md](docs/reports/2026-12-20-release-1-0-73.md)

Marketplace release: `sdlc` 1.14.0; `context` 0.11.0, `design` 0.16.0, `dev-tools` 0.6.2, `brand-design` 0.18.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Wave 1 of the issue sweep: nine bundles close 25 issues where a check passed on evidence it should have refused, or a tool looked past the scope it was given (T-1187 to T-1195).

### Fixed

- `sdlc`: a verifier pass counts only when its own Criteria agree with it and it ran after the newest build: `results.checked_verdict` reads a pass beside a failed or unparsed criterion as `invalid` in step, solo, batch, fanout and board decisions; `tickets.py close` and its preflight refuse a stale result and keep it out of the Outcome; `bench-summary.sh` counts neither and names each on stderr; `board.py` reads `pass pending review` as no verdict; `dispatch.py settle-held` refuses role-identified review evidence that fails its contract (T-1187, #522, #496, #497, #498, #499, #500)
- `sdlc`: `fanout.py cover` and `settle --forward` now honor `--allow-empty-gate` as landing does, through one `gate_decision`: an allowed empty gate (a `Ran 0 tests` exit 0 or a pytest exit 5) counts as passed and the next gate runs, without the flag it stops with a nonzero ledger code, and a genuine failure keeps its code and log (T-1195, #530, #520).
- `sdlc`: `docs_check.py` G-3 now requires an active KPI's `goals:` to be a whole list of one or more `G-NNN` ids and each named goal to list the KPI back in `kpis:`; an empty list, a malformed entry or a one-way link is an error at the KPI file (T-1193, #528, #506).
- `sdlc`: a root `AGENTS.md` routes block edited by hand is kept: `onboard.py check` labels it `edited`, and setup, `setup --yes` and the refresh at the end of `tickets.py roadmap` report it and leave it byte for byte, with `setup --force` as the one way to replace it. `codex_roles.py install`, `install --check` and `preflight` exit 2 with nothing written when the plugin's packaged Codex definitions are missing, altered or orphaned (T-1192, #527, #514, #515).
- `sdlc`: every anchor example in `references/visual-anchors.md` meets the reply rule it teaches (four words after the glyph, two for 👉), and `reply_lint.py selftest` scores each published row; the release fixture's `verify` compares raw ZIP member names before extraction, so a duplicate `ui.js` or manifest fails membership, and its web page creates `<body>` before the script that marks it; the new `release-fixture-selftest.py archive` and `browser` check both, the second in a local offline Chromium (T-1191, #526, #516, #518, #519).
- `sdlc`: a full clarify handoff keeps its request and its rules, `/ask` finds open questions in every layout, and `/dig` gives each source file its own task. `plan_check.py clarify` now fails a missing or blank `Literal ask:`, `Deltas:` or `## Constraints`, a constraint line with no upper-case MUST, and `None` beside other lines. The new `task_paths.py sweep` lists the open handoffs, notes and newest results `/ask` reads, and `task_paths.py dig` reuses only a real task handoff and stops the launch when there is no question (T-1190, #525, #505, #507, #517).
- `sdlc`: fleet and trace tools stay on the process, window and repo they were asked about. `fleet_doctor.py resolve --kill` signals a pid only while its start time and whole-command fingerprint match the approved finding, and no finding or error repeats raw arguments; `fleet_status.py` lists a missing PR as merged or closed only after GitHub confirms it by number, and asks again next call otherwise; `fleet_collect.py` CI totals and 7-day counts stop at `--until`; `/review-traces` passes the reviewed repo to `detect` and `clusters`; and a `steps.py` docstring escape no longer prints a SyntaxWarning on Python 3.12 and later (T-1189, #524, #508, #509, #510, #511, #513).
- `sdlc`: plan validation keeps unmeasured work open: a Measures `when` other than `now` or a complete `later: <owner>, <trigger>` fails `measure-row` in `plan_check.py plan` and is `plan defect` exit 2 in `plan_done.py` before any measure runs; goal and plan `done-measured` share one matcher that needs a whole id, an exact command span or the target in a measurement clause; `plan_check.py loop` flags fixed polling of lanes, roles and driver actions instead of status words; `plan_done.py` keys each plan's stop and replan count by its file (`plan-state.<plan file>.json`), migrates a legacy `plan-state.json` only with one owner and refuses a shared one (T-1188, #523, #501, #502, #503, #504).
- `sdlc`: `report.py` task cost now reads the `runs.jsonl` of superseded steps (`step-<n>.superseded-<k>`) beside the live ones, each file once and a repeated attempt id once, so a replanned task keeps its historical dollars, tokens, active minutes and priced runs and agrees with `board.cost` and `budget.py status`; the live step, children and next actions still ignore archives (T-1194, #529, #512).

## [1.0.72] - 2026-12-20

Report: [docs/reports/2026-12-20-release-1-0-72.md](docs/reports/2026-12-20-release-1-0-72.md)

Marketplace release: `sdlc` 1.13.1; `context` 0.11.0, `design` 0.16.0, `dev-tools` 0.6.2, `brand-design` 0.18.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Follow-up id refs are released only when this attempt owns them and the delete is confirmed, and a ticketed lane with conflict markers no longer lands (T-1184, T-1185, T-1186, T-1227).

### Fixed

- `sdlc`: the `ticket_issues.py` selftest runs its mutants in a pool of at most 8 workers (never more than the CPU count), each in its own copy with its own fake remote, and still prints every `mutant <label> red` line in list order with the same failure messages; on the maintainer machine 12 mutants take about 4 minutes in the pool, where a serial run of 16 took 33 (T-1227, #562).
- `sdlc`: `tickets.py close --ticket` and `new` release each local follow-up id ref once, deleting it only while it still holds the object this attempt wrote, so a replacement another worktree reserved after a refused remote reservation survives; a failed local release on a remote id collision names the ref with steps to check and delete it and stops before reserving another id (T-1184, #494).
- `sdlc`: `lanes.py finish` now runs the T-0872 conflict-marker guard on a ticketed lane too: a marker in the staged change stops the commit step, and a marker added by any commit in `<into>..<branch>` (a merge of main resolved with markers included) stops the land step, with nothing committed or merged (T-1186, #521).
- `sdlc`: `tickets.py close --ticket` and `new` report a remote follow-up id ref as released only after a confirmed delete or GitHub's `Reference does not exist`; any other refused delete, an unrelated HTTP 422 or a 404 included, names the ref it kept, and a reservation whose response was lost reads `remote outcome unknown` with a read-only lookup and is never deleted (T-1185, #495).

## [1.0.71] - 2026-12-20

Report: [docs/reports/2026-12-20-release-1-0-71.md](docs/reports/2026-12-20-release-1-0-71.md)

Marketplace release: `sdlc` 1.13.0; `context` 0.11.0, `design` 0.16.0, `dev-tools` 0.6.2, `brand-design` 0.18.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Onboard writes a root block that matches the declared session mode, so a live or hybrid repo no longer reads factory rules.

### Changed

- `sdlc`: `onboard.py setup` renders the typed root `AGENTS.md` block's Work records section for the declared session agent (`.claude/settings.local.json` before `.claude/settings.json`, else `--mode` on `--init`): live gets a short live-mode note plus the generated-roadmap, mailbox and loose-file lines, hybrid adds one routing line, and factory, no agent or any other agent keep today's block byte for byte; a later plain `setup` keeps the mode, and `check` names the block's mode and reports a block whose mode differs from the declared agent (T-1183, #395).

## [1.0.70] - 2026-12-20

Report: [docs/reports/2026-12-20-release-1-0-70.md](docs/reports/2026-12-20-release-1-0-70.md)

Marketplace release: `sdlc` 1.12.2; `context` 0.11.0, `design` 0.16.0, `dev-tools` 0.6.2, `brand-design` 0.18.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. A close that reserves a follow-up id keeps a plan edited on GitHub meanwhile, and anchor rows without outer pipes pass the example check.

### Fixed

- `sdlc`: `tickets.py close --ticket` reads the issue again after reserving the follow-up id, so a plan edited on GitHub during the reservation is no longer overwritten: an edit or a failed read refuses before any issue write, deletes only this attempt's id refs, keeps the claim, and asks for a rerun (T-1181, #381).
- `sdlc`: `check.py` item 63's blank-example control gives a blanked last cell its closing pipe when the row has none, so a row written without outer pipes or with only a leading pipe keeps four cells and still triggers the empty-example diagnostic; all eight pipe layout and wording combinations are tested (T-1182, #382).

## [1.0.69] - 2026-12-20

Report: [docs/reports/2026-12-20-release-1-0-69.md](docs/reports/2026-12-20-release-1-0-69.md)

Marketplace release: `sdlc` 1.12.1; `context` 0.11.0, `design` 0.16.0, `dev-tools` 0.6.2, `brand-design` 0.18.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. A plan edited on GitHub survives `tickets.py close`, and the anchor checks catch broken lookup routes without rejecting reworded examples.

### Fixed

- `sdlc`: `check.py`'s empty-example control blanks only the example cell of a parsed anchor row, so rewording an example no longer fails the check; empty and whitespace-only cells are checked on every row of the shipped and a reworded table (T-1180, #380).
- `sdlc`: `check.py` item 63 checks the anchor lookup routes themselves: the output style must load `sdlc:anchors` and hold no direct table path, and the skill must keep its name, stay model-invocable and Read the table; each broken route is flagged on its own. The `anchors` skill reports the table as unavailable instead of guessing, and `docs/references/visual-anchors.md` explains the two routes and the headless Read requirement (T-1179, #379).
- `sdlc`: `tickets.py close` keeps a plan edited on GitHub after the claim: it keeps a per-checkout base of the published handoff, adopts an issue-only edit, and refuses before any write (close, `--dry-run`, `--preflight`) when both copies changed or no base exists, with steps to reconcile; the read-back now needs the brief and exactly one Outcome (T-1178, #378).

## [1.0.68] - 2026-12-20

Report: [docs/reports/2026-12-20-release-1-0-68.md](docs/reports/2026-12-20-release-1-0-68.md)

Marketplace release: `sdlc` 1.12.0; `context` 0.11.0, `design` 0.16.0, `dev-tools` 0.6.2, `brand-design` 0.18.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. SDLC roles verify locally, not through CI, and a verifier's fail is kept when it is resumed to a pass.

### Added

- `sdlc`: roles verify locally, not through CI. `references/local-first.md` holds the posture once (the narrowest local check, CI as a one-run release backstop, ask before any extra run), and the solo, builder, verifier, planner, factory and hybrid agents point at it; `steps.py lint` warns on a criterion that needs a CI run (`gh workflow run`, `gh run rerun`, `gh run watch`, a tag push), with a selftest case and a local control (T-1177, #377).

### Fixed

- `sdlc`: `dispatch.py record` keeps the fail of a verifier resumed to a pass: it reads the sub-agent transcript's turn-ending `verifier <status> <path>` lines, saves each earlier fail as `verifier-<level>-fail-<k>.md` beside the result, and names it in an `earlier_fails` field on the pass row, which `digest.py`'s verifier source reads as a fail before the pass; single-turn and fresh-second-attempt records are unchanged (T-1176).

## [1.0.67] - 2026-12-19

Report: [docs/reports/2026-12-19-release-1-0-67.md](docs/reports/2026-12-19-release-1-0-67.md)

Marketplace release: `sdlc` 1.11.0, `design` 0.16.0 (a new skill, `ship-digest`); `context` 0.11.0, `dev-tools` 0.6.2, `brand-design` 0.18.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Waves 2 and 3 of the ship digest ([docs/specs/ship-digest.md](docs/specs/ship-digest.md)); the design changes are recorded in [plugins/design/CHANGELOG.md](plugins/design/CHANGELOG.md). Release CI no longer runs the design browser suite; it ran locally for this release.

### Added

- `sdlc`: `digest.py selftest` validates the collector's output and the committed fixture against `scripts/fixtures/digest.schema.json` with a standard-library checker (types, required keys, enums, `$ref`, `oneOf`; an unknown keyword raises), with negative controls; each learning carries `public: false` when its evidence is a path git ignores (T-1173).
- `sdlc`: `digest.py collect` proposes `learnings` from six record sources (verifier fail then pass, report.py snapshots, follow-up issues, `Still UNVERIFIED` lines, CI failures, re-runs and long poles, dated NOTES.md lines), each as the ship-digest plan's record; a candidate with no evidence pointer is dropped, `fixed` without a commit or ticket is downgraded, and `mark` is `checked` only when the collector opened the pointer (T-1171).

### Changed

- Release CI drops the `design-browser` job (about 80% of a run's job-seconds); the design browser suite runs locally before each tag, as a new step in `docs/references/release.md` (`scripts/check-design-browser.sh` in bounded calls) with a `design browser suite (local)` row in the release report. The `check` job stays (T-1175).

### Fixed

- `sdlc`: `digest.py` maps a ticket title led by a skill name (`system-atlas: ...`) to the plugin that holds the skill, not `repo`; the 2026-12-19 fixture is regenerated from the real day (8 releases, 76 tickets, 129 learnings) (T-1173).
- docs: the ship digest plan is built: its content is in `docs/specs/ship-digest.md`, the plan is in `docs/archive/`, and `docs/reports/2026-12-19-ship-digest-comparison.md` compares the collected page with the hand-made one (T-1173).
- `sdlc`: `scripts/context_review.py selftest` passes again: `sdlc:anchors` and `code-projects:transfer` have their 2 positive and 1 near-miss probe, and `check.sh` runs the selftest as the fast job `context_review`, so a new model-invocable skill without probes fails the release fast job (T-1174).

## [1.0.66] - 2026-12-19

Report: [docs/reports/2026-12-19-release-1-0-66.md](docs/reports/2026-12-19-release-1-0-66.md)

Marketplace release: `sdlc` 1.10.0, `design` 0.15.2; `context` 0.11.0, `dev-tools` 0.6.2, `brand-design` 0.18.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. Wave 1 of the ship digest plan ([docs/archive/ship-digest.md](docs/archive/ship-digest.md)); the design change is recorded in [plugins/design/CHANGELOG.md](plugins/design/CHANGELOG.md).

### Added

- `sdlc`: `digest.py collect --since DATE [--until DATE] [--link LABEL=URL]` prints a period of releases as one JSON object (releases with plugins, CI runs and local checks, tickets with plugin, issues, lane times and cost, links), listing every unread field in `unknown`; a committed 2026-12-19 sample is the page skill's fixture (T-1170).

## [1.0.65] - 2026-12-19

Report: [docs/reports/2026-12-19-release-1-0-65.md](docs/reports/2026-12-19-release-1-0-65.md)

Marketplace release: `sdlc` 1.9.0 (a new skill, `sdlc:anchors`); `context` 0.11.0, `design` 0.15.1, `dev-tools` 0.6.2, `brand-design` 0.18.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. T-1167 closed as evidence only, with no code change.

### Fixed

- `sdlc`: the `sdlc-feed` style reaches the anchor example table through the new reference skill `sdlc:anchors`, since Claude Code does not substitute `${CLAUDE_PLUGIN_ROOT}` in an output style (T-1166).
- `sdlc`: `check.py` item 63 parses the anchor examples table once, counts every nonblank row with or without outer pipes, and rejects an empty example cell, reporting the file line and anchor (T-1168).

## [1.0.64] - 2026-12-19

Report: [docs/reports/2026-12-19-release-1-0-64.md](docs/reports/2026-12-19-release-1-0-64.md)

Marketplace release: `sdlc` 1.8.4; `context` 0.11.0, `design` 0.15.1, `dev-tools` 0.6.2, `brand-design` 0.18.0, `code-projects` 0.4.4 and `rsi` 0.3.0 unchanged. The design browser test change (T-1165) is repository tooling and ships in no plugin.

### Fixed

- repository tooling (design checks): the browser runner test fails a recovery call that exits 3 with no checks pending, instead of counting it as progress (T-1165).

### Changed

- `sdlc`: the example line for each of the 20 emoji anchors now ships in the plugin as `references/visual-anchors.md`; the `factory`, `hybrid` and `live` agents and the `sdlc-feed` style point at it by `${CLAUDE_PLUGIN_ROOT}/references/visual-anchors.md`, and `check.py` item 63 fails when its table and the talk block's closed set differ. `docs/references/visual-anchors.md` is now a pointer (T-1164).
- `sdlc`: the managed block `onboard.py setup` writes into a typed repo's root `AGENTS.md` (template 5) ends with the talk block from the `sdlc-feed` style, under a scope sentence limiting it to the main session's chat with the user, so every main session on Claude Code and Codex talks in the sdlc format while role reports keep theirs; `check.py` item 62 compares the copy byte for byte (T-1163). Upgrade: rerun `onboard.py setup` in each onboarded repo to refresh a template 4 block; a hand-edited block is reported `edited` and left alone.
- docs: the `docs/work/evals/` and `docs/work/proposals/` entry files are trimmed to their 30-line target; their formats and procedures moved unchanged to `docs/references/eval-and-proposal-records.md`. The supervisor live-run entry file drops a stale `AGENTS.md`/`CLAUDE.md` line and names the plugin rename. `sdlc-internals.md` names the eval folder by work root instead of `.sdlc/evals/`.
- docs: a planning proposal for a ship digest (`docs/planning/ship-digest.md`): a page of what shipped and what we learned over a period, its JSON contract, learnings rules and a shared design page kit. Not built.

## [1.0.63] - 2026-12-19

Report: [docs/reports/2026-12-19-release-1-0-63.md](docs/reports/2026-12-19-release-1-0-63.md)

Marketplace release: `code-projects` 0.4.4; `sdlc` 1.8.3, `context` 0.11.0, `design` 0.15.1, `dev-tools` 0.6.2, `brand-design` 0.18.0 and `rsi` 0.3.0 unchanged. The design browser test change (T-1162) is repository tooling and ships in no plugin.

### Changed

- code-projects: the `transfer` row in `AGENTS.md` covers T-1161.

### Fixed

- repository tooling (design checks): the browser runner test bounds recovery by the pending checks, each call passing a new one, and logs timing evidence per call, so it stays green beside a parallel check run (T-1162).
- code-projects: the pickup proof accepts the metadata SHA bare or single-quoted, as the pickup prompt now writes it, and refuses any other value (T-1161).

## [1.0.62] - 2026-12-19

Report: [docs/reports/2026-12-19-release-1-0-62.md](docs/reports/2026-12-19-release-1-0-62.md)

Marketplace release: `sdlc` 1.8.3, `code-projects` 0.4.3; `context` 0.11.0, `design` 0.15.1, `dev-tools` 0.6.2, `brand-design` 0.18.0 and `rsi` 0.3.0 unchanged.

### Changed

- sdlc: the `check.sh` usage comment names `--no-renames`; code-projects: the `transfer` row in `AGENTS.md` covers T-1152 to T-1159.

### Fixed

- sdlc: `bench-summary.sh` counts a step as passed from the canonical verifier verdict (`results.key_value`), not any `pass` line after a verdict heading (T-1160).
- code-projects: the pickup prompt fills its checkout chain with single-quoted words, so a branch such as `feature/price$USD` is fetched as written; the proof checks a second branch (T-1159).

## [1.0.61] - 2026-12-19

Report: [docs/reports/2026-12-19-release-1-0-61.md](docs/reports/2026-12-19-release-1-0-61.md)

Marketplace release: `sdlc` 1.8.2, `code-projects` 0.4.2, `design` 0.15.1, `dev-tools` 0.6.2; `context` 0.11.0, `brand-design` 0.18.0 and `rsi` 0.3.0 unchanged.

### Changed

- design, dev-tools, code-projects: plugin `AGENTS.md` rows describe the T-1145 to T-1151 behavior (the `@repo` row and `--skills`, the proof deletion gate, the frame receiver, launcher routing and waits, the simulated transfer proof).

### Fixed

- sdlc: `bench-summary.sh` counts a step folder with no `runs.jsonl` as zero attempts instead of failing with an arithmetic error (T-1158).
- gates: `check.sh --changed`, `--rerun` and `check-design.sh --changed` see both paths of a renamed file (`--no-renames`), so a moved proof or browser script still selects its check (T-1153).
- sdlc: `bench-summary.sh` and `run.sh` pass ShellCheck 0.12 (SC2337) as well as 0.11, with fixtures for exact-pass counting and lane decisions (T-1154).
- code-projects: the `transfer` pickup prompt shows the SHA-guarded fetch and detached checkout, and the transfer proof reads that chain from the reference (T-1157).
- docs: `docs/specs/sdlc/` splits the two solo-lane specs into `solo-lane/`, keeping 12 documents at the top (T-1156).
- docs: the built light-merge-lane plan moved to `docs/archive/` as superseded by `references/sdlc-internals.md` (T-1155).
- code-projects: the generated pickup steps compare the fetched commit with the advertised SHA before checkout, and the transfer proof runs them in a clean shell (T-1152).

## [1.0.60] - 2026-12-19

Report: [docs/reports/2026-12-19-release-1-0-60.md](docs/reports/2026-12-19-release-1-0-60.md)

Marketplace release: `sdlc` 1.8.1, `dev-tools` 0.6.1, `code-projects` 0.4.1; `context` 0.11.0, `design` 0.15.0, `brand-design` 0.18.0 and `rsi` 0.3.0 unchanged.

### Added

- dev-tools: the browser-extension-verify launcher prompt routes embedded-app requests to the frame procedure without an extension install (T-1147).

### Fixed

- design: `scripts/check-design.sh --skills <dir>` leaves the repository-level browser check out with a printed reason instead of running it against the real repository (T-1151).
- sdlc: `check.sh --changed` fails and names the path when an app-as-cli proof is deleted, instead of printing nothing to check (T-1146).
- dev-tools: verify-frames names the resize and focus-return waits when they time out instead of swallowing them (T-1150).
- dev-tools: the embedded-frame receiver rejects host replies with a missing or wrongly typed result field and keeps the request pending (T-1145).
- code-projects: the transfer proof fails when the pickup template drops the commit SHA field, and the receiver stops before checking out an unexpected commit (T-1148).
- sdlc: `cache_probe.py gate` runs its browser legs with the interpreter that started it; `CACHE_PROBE_PYTHON` only overrides it. This corrects the 1.0.59 entries that called the variable required (T-1149).
- `dev-tools`: the description budget is 2,200 characters; `browser-extension-verify` now names embedded apps (editor plugins, widgets, webviews, iframes) and `app-as-cli` quotes "audit for a command kernel" again (T-1144; #344).

## [1.0.59] - 2026-12-19

### Fixed

- Gates: `check.sh` runs `rollback_proof`, `cache_probe` (selftest always; browser legs when `CACHE_PROBE_PYTHON` is set), `resource_budget_example` and the two app-as-cli proofs as fast jobs selected by their paths (the dev-tools ones only when dev-tools sits beside sdlc), and `check-design.sh` runs `scripts/test-design-browser.sh` (T-1140; #340).
- `browser-extension-verify`: `scripts/verify-frames.mjs` waits through one timeout with a larger default and a `VERIFY_FRAMES_TIMEOUT_MS` override, and a timed-out wait names its step (T-1143; #343).
- `system-atlas`: the capability-maturity example's removed-evidence row cites only evidence its inventory lists (T-1141; #341).
- `scripts/check-design-browser.sh`: the stale-inputs `next:` line names a real new results folder, so it runs as pasted; `scripts/test-design-browser.sh` stops each call within its window plus 5 s, names the path that ended it and ignores log lines from earlier calls (T-1139; #339).
- `sdlc`: `tickets.py check` also treats a commit that only writes a ticket's `skips.md` as lane bookkeeping, so recording a lane choice no longer suggests closing an open ticket (T-1138; #338).
- `sdlc`: `tickets.py check` no longer suggests closing an open ticket because of its own lane registration or lane cleanup commit; a lane record counts only when it touches lane bookkeeping files, so a real fix with similar wording still warns with its own SHA (T-1137; #337).
- `code-projects`: setup and the context check resolve the profile once, from closed affirmative declarations, so a negated or incidental mention no longer selects a profile, an existing undeclared layout is kept as it is with nothing created, and conflicting declarations at one scope ask instead of writing (T-1132; #332).
- `code-projects`: the context profile check validates only the rows inside a generated inventory's marked block, counts files only, and reports malformed markers, so authored links outside the block no longer read as drift and a real stale block still fails (T-1131; #331).
- `design`: `fill-worksheet` gives each field a revision (an explicit `revision`, else a hash of its kind, label and options) saved with its answer; a draft answer whose field changed is held with Recover and Discard instead of being restored, exported or counted, and a reused option id no longer exports the new option text as approved (T-1124; #323).
- `brand-design`: `make-brand-guidelines`' calibration `replay.py` asset runs from the plugin tree: it resolves one tool pair from its own location (a bundled `bin/` pair first, else the plugin's `scripts/`) and exits with one line naming the missing tools instead of failing on an absent `bin/` (T-1125; #324).
- `design`: `explore-variants` keeps each review's feedback draft under its own exploration id and round, carries each variant's revision in the saved state and the exported JSON, and holds a draft whose variant changed instead of restoring it into the new markup; two pages with the same title no longer share answers (T-1116; #307).

### Added

- `dev-tools:browser-extension-verify` also checks embedded apps: `references/embedded-frames.md`, direct and nested frame fixtures and `scripts/verify-frames.mjs` show a parent-only receiver losing a valid nested reply, and a corrected receiver that checks sender, origin, shape, correlation id and pending state and accepts one reply only; the installed-host walkthrough is described and stays unverified (T-1115; #306, #296).
- `code-projects`: `tests/test_transfer_proof.py` proves a `transfer` pickup offline: a clean second clone of a local bare remote refuses a wrong full SHA before running any test, runs the documented test on the right one, and the private marker never reaches the pushed history or the pickup; `targets.md` names what stays unverified live (T-1134; #334).
- `scripts/check-design-browser.sh` runs the design browser suite in bounded foreground calls: one inventory with stable ids feeds the full run, `--list`, `--only <ids|skill|pending>`, `--window` and `--summary`; `--results` keeps an atomic record per check bound to the run, revision and inputs, so a missing, duplicate, failed, interrupted or stale record never yields an aggregate pass, and a retry runs only unfinished or failed checks. `scripts/test-design-browser.sh` tests it with stubs (T-1136; #336).
- `sdlc`: `checks-that-bite/scripts/cache_probe.py` is an opt-in browser probe of whether request interception changes cache-only retrieval: a loopback server counts requests for a cacheable and a no-store asset, each leg runs in a fresh context, a forced-network control fails the same check, and unsupported, unobserved and inconclusive results stay apart from passes; `harness-effects.md` records one run in Chromium, Firefox and WebKit (T-1129; #328, #261).
- `design`: `ui-colors` links to `ui-kit-inspector`'s rendered token inventory check where a color system is delivered (T-1135; #335).
- `sdlc`: `checks-that-bite/scripts/rollback_proof.py` runs the canonical `badge-01` rollback against a simulated document: failures before the first write, midway and during the final selection each restore the whole baseline; a failed cleanup reports exactly its leftovers; recovery removes only the failed attempt's objects; and a retry under a fresh attempt leaves one complete result. With cleanup disabled, an error-only assertion still passes while the state check finds the two orphans (T-1128; #327, #259).
- `sdlc`: `architect/references/resource_budget_example.py` runs the synthetic resource-budget contract on both sides (21 cases, exact boundary pairs such as 1,024/1,025, zero producer and host writes on rejection with an earlier export left unchanged), and `--fault` modes show byte-only accounting, per-reference charging, a late byte check and premature writes each failing for their own reason; both references record the commands and observed results (T-1133; #333, #313).
- `dev-tools`: `app-as-cli` adds `scripts/recording_proof.py`, a synthetic proof that recordings keep seeded secrets out of seven sinks (raw, URL-encoded, JSON-escaped and base64 forms), that exports carry only format, dimensions and count, and that replay stops at a step whose required input was omitted, naming the fixture, with zero live reads (T-1126; #325, #292).
- `dev-tools`: `app-as-cli` adds `scripts/stale_target_proof.py`, a simulated host with dispatch and release barriers that proves stale-target handling (two same-URL documents, deletion, navigation, a same-selector replacement, a tab change, a late read after a newer write, fresh-session replay) against two faulty hosts, and `references/language.md` splits the dispatch and completion checks (T-1127; #326, #291).
- `design`: `ui-kit-inspector` adds `scripts/check-token-inventory.mjs`, a browser check that a rendered token reference matches its declarations both ways (keeping duplicate rows, so a missing token plus a duplicate fails at an equal count), resolves each value in every mounted theme, copies the exact `var(--name)`, and catches a component that bypasses a required token; 6 defect fixtures and a valid neighbour run in `check-design-browser.sh` (T-1120; #311).
- `sdlc`: the synthetic `badge-01` has one definition across `plan-verification` and `checks-that-bite` (a 120 x 32 frame with a fill, an outline, a text layer `label` reading `NEW` and a `star.svg` placement: four new objects); the six-object Undo example becomes `badge-04`; `minimum-outcome.md` points at the resource-budget sections (T-1130; #329).
- `dev-tools`: `port-zombie-sweep` adds a prevention example, `scripts/owned_servers.py` and `references/owned-lifecycle.md`: disposable servers bound to 127.0.0.1 port 0 with cleanup registered at acquisition and one teardown path for success, failure, startup error and cancellation, a supervisor that reaps only recorded children, and an unrelated control listener that every case leaves untouched (T-1113; #295).
- `context`: `context-system` adds `scripts/refresh_inventory.py INDEX [--check]`: it rewrites only the delimited generated block of an opted-in index from its declared source glob, keeps authored text and line endings byte for byte, reports a stale block without writing, and refuses authored, undeclared or malformed indexes (T-1123; #266).
- `dev-tools`: `closed-loop-run`'s verification ladder adds a worked example for a deliverable that must run offline after it is moved: artifact identity at V0, declared files copied to an unrelated folder and opened by `file://` with networking off at V3, narrow and dark conditions at V4, downloaded bytes inspected at V5, and two development-only faults (a missing dynamic asset, an absolute checkout path) each caught at V3 (T-1112; #293).
- `dev-tools`: new `browser-extension-verify` skill: verify a Chromium extension in an isolated profile against its production build (worker and listener readiness, toolbar on the intended tab, closed shadow roots, real input), record browser version, viewport, reported scale and decoded bitmap with a measured crop beside a wrong DPR crop, and keep pre-granted, simulated-denial and native-prompt checks apart; five dev-tools descriptions were shortened to fit the 2,000-character budget, and routing probes were added (T-1114; #289).
- `context`: `system-atlas` adds `references/capability-maturity.md`: record maturity (planned, experimental, implemented, shipped, retired) apart from execution evidence, tag each capability with a monochrome-safe text label carried by stable id through inventory, diagram and findings, and keep only the strongest supported claim when release proof is missing (T-1104; #269).
- `brand-design`: `brand-rubrics` scores audience recognition apart from craft and coherence: D1 de-label and D3 colour-only recall need a recorded study (audience, stimulus, criterion, result), absent evidence is marked unmeasured with no automatic cap and no assumed credit, and a documented negative result keeps the hard-test cap (T-1109; #286).
- `context`: `context-fog-of-war` adds `scripts/generated_reads.py` and `references/generated-reads.md`: classify each read artifact (editable source, generated derivative, distribution artifact, fixture, opaque payload, historical reference) apart from the reason for reading it, flag a detour through a generated bundle only when the task and trace justify it, count returned bytes before the first source event, and abstain on ambiguous intent or missing telemetry (T-1103; #268).
- `brand-design`: `brand-methodology-rules` adds a specialist drawing role (when the Design Director hands a mark to an iconographer or typographer, the drawing checks, scaled versus tuned small drawings by display size and density), two visual territories with invariants and reduction rules across formats, and a Phase 4 rollout table per surface tied to the decision ledger by revision (T-1108; #282, #284, #287).
- `sdlc`: `handoff-format` adds a conditional multi-target release example (`references/multi-target-release.md`): a compact target map under the existing handoff headings, a synthetic two-target fixture (`references/release-fixture.py`) walked from a clean revision through separate installs, with a stale bundle and a missing install entry each stopped by a named check; a single-target project keeps its README as the only pointer (T-1099; #263).
- `brand-design`: `brand-guidelines`' loop adds mark variants and true knockouts (a production table per variant, four-ground previews kept out of exports, SVG and PNG alpha checked at tile, symbol and outside with painted white failing) and palette alternatives on the same artwork with a geometry check, through the new `scripts/mark_alpha.py` (T-1107; #283, #285).
- `design`: `ui-kit-inspector`'s `check-jig.mjs` adds a `view` check: each control marked `data-jig-view` and a window resize must change the canvas yet leave the exported change set equal apart from documented volatile fields, with two failing fixtures (a proof background leaking into a fill, a view change resetting the edit) (T-1119; #310).
- `sdlc`: `architect`'s contract-compatibility reference adds resource budgets (unit, scope, inclusive limit, stage and code per budget; unique-resource cost apart from per-use placements; producer and consumer share fixtures and reject before any host write), and `checks-that-bite` adds `references/resource-budgets.md` with paired boundary controls kept apart from empty-success (T-1122; #313).
- `code-projects`: the `memory` skill adds an optional, read-only milestone review (`references/milestone-review.md`): each lesson gets an eight-field record and is kept local, linked to an existing issue, or drafted as a new proposal with private details stripped and nothing published without authorization (T-1118; #309).
- `code-projects`: `context` and `memory` follow the repository's chosen context profile (a local convention first, then a declared profile, then the full layout), route simple leaves to source, and with project memory off write a fact once to the designated existing home or ask when that home is ambiguous; `tests/check_context.py` with lean and full fixtures checks routes and runs without the Context plugin (T-1117; #308).
- `sdlc`: `plan-verification` adds `references/minimum-outcome.md` (define the minimum useful result before converting, five outcome classes, paired fixtures where a transparent layout is valid and a total loss stops before commit, recheck on the final selection); `checks-that-bite` adds `references/empty-success.md` and gives its rollback and harness examples one verdict line each, with unobserved browser behaviour marked UNVERIFIED (T-1121; #312).
- `sdlc`: `plan-verification` adds `references/pipeline-fidelity.md`: trace one synthetic item through source, extraction, encoding and each consumer of the same serialized bytes, with per-boundary content, geometry, appearance, structure and editability tolerances, so a flattened import fails editability even when its preview matches (T-1098; #260).
- `dev-tools`: `flaky-gates` no longer calls red-under-load proof of contention: section 3 is a decision procedure, and `references/diagnose-before-blaming-load.md` with `scripts/stale_order.py` and `scripts/same_pattern.py` shows a rebuilding check hiding drift that a check-first order catches, and two causes (a shared writer, resource pressure) giving one load pattern until output is isolated and load varied apart (T-1110; #290, #294).
- `dev-tools`: `app-as-cli` binds a handle to an outside target (document, identity, revision) and checks it before a side effect and before accepting a late reply, returning `stale_target` instead of acting on a replaced target; A2 sets a per-field recording policy (full, meta, redact, fixture, omit, unknown omitted) before anything is written, with a seeded-sentinel check (T-1111; #291, #292).
- `sdlc`: `checks-that-bite` adds three worked examples: simulated versus native evidence (what a stubbed Undo proves), rollback and retry under injected failures with a disabled-cleanup negative control, and harness effects on observed behaviour (request counts with interception on and off, fake clocks, mocked prompts); `checking-rules` links the first (T-1096; #257, #259, #261).
- `context`: `context-system` `entry-files.md` adds a lean repository profile (folder contracts only where a reader needs them, no implicit migration) with authored and generated index roles, a synthetic `fixtures/lean-repo` tree and `tests/test_lean_profile.py`; `icm-architect` points to it (T-1102; #265, #266).
- `brand-design`: `make-brand-guidelines` adds a rendered comparison mode (four drawings at fixed sizes and backgrounds with text equivalents, one variable held per domain) and keeps each shown proof under a stable id and revision in the ledger, so a resumed session names the exact proof; a verification now has to cover every live entry of its domain (T-1106; #281).
- `sdlc`: `architect` adds `references/contract-compatibility.md` (a preserve, degrade, migrate or reject matrix per versioned-contract case with frozen legacy fixtures) and `references/permission-lifecycle.md` (grants through denial, cancellation, revocation and cleanup failure), linked from `decompose` and `build` (T-1097; #258, #262).
- `brand-design`: the guidelines ledger tracks each domain by state (started, specified, verified) with a capture spec per domain, deferrals with a reason, and verifications that need linked evidence and go stale when an entry they cover is superseded; coverage lists open decisions so a resumed session continues from them (T-1105; #280).
- `context`: `context-system` `check_links.py --fragments` checks local Markdown and HTML fragment links (GitHub-style heading slugs, explicit HTML ids, duplicate ids), drops query strings before path resolution, and marks dynamic targets unverified instead of running scripts, with `tests/test_check_fragments.py` (T-1101; #267).
- `sdlc`: `checking-rules` adds `references/release-artifact.md`: verify the packaged artifact from source through generation, build, packaging and a clean install, with a drift check before any rewriting command and fixtures for an extra file and an older bundle (T-1095; #256).
- `context`: `context-system` `check_links.py --routes [ENTRY]` checks every declared guidance file is reachable from the canonical entry by full path, ends on cycles and reports detached ones, with `tests/test_check_routes.py` (T-1100; #264).

## [1.0.58] - 2026-12-18

### Added

- `design`: `ui-geometry` section 5 adds an opt-in for nested continuous corners, r′ = (R − b) − c(K)·p for `corner-shape: superellipse(K)`, measured in headless Chrome with its tolerance, valid range and `@supports` fallback; round defaults are unchanged (T-1094; #247).
- `design`: `ui-geometry` keeps narrow panels and their actions stable under long unbroken labels and changing feedback (section 14), checked by `scripts/check-narrow-panel.mjs` in headless Chrome with three negative controls; `ui-content` links it (T-1093; #245).
- `design`: `ui-colors` adds Host contrast: a panel is checked on light, dark and overriding hosts by light and dark panel, with `host contrast` checks and two negative controls in `scripts/check.mjs`; `wireframe-review` links it (T-1090; #244).
- `design`: `ui-interaction-dev` adds the `async` area: an operation commits, fails or cleans up only while it still owns its target, and transient feedback keeps its own lifetime, with `scripts/async-ownership.test.mjs` and a phase-only negative control (T-1091; #246).
- `design`: `ui-geometry` places a native select's caret in the trailing icon slot with one shared inset (section 4), and exports icons by display size and density instead of pixel width alone (section 17), with `scripts/icons.test.mjs` (T-1089; #243, #248).
- `design`: `explore-variants` adds `references/combine.md`, a worked example for a `combine` request that keeps shared state once and compares only the navigation left open (T-1092; #249).
- Docs: a live Codex run shows Codex leaves the plugin-root and arguments placeholders in skill bodies unexpanded, and that `$<plugin>:<skill>` loads a user-only skill that stays off the implicit listing (T-1088).

## [1.0.57] - 2026-12-18

### Fixed

- `brand-design` and `design`: skills that use `${CLAUDE_PLUGIN_ROOT}` or the arguments placeholder open with a Codex host line saying what each means (T-1086).
- `design`: `make-figma-agent-connector` is hidden from implicit invocation in Codex as it is in Claude Code (T-1085).

## [1.0.56] - 2026-12-18

### Fixed

- context_review: `probe --samples N` and a per-probe false-fire rate in `score`; `sdlc:checks-that-bite` no longer loads for an ordinary unit-test request (T-1083).

### Added

- code-projects: setup creates a pinned Project status page with Waiting on you first, a report-only daily digest, and a `waiting-on-<login>` label on PRs the merge gate holds for the person (#238, closes #236 and #237).

## [1.0.55] - 2026-12-17

### Fixed

- `design`: `wireframe-review`'s boundary contrast check polls until a border transition settles (up to 5 s) instead of reading it after a fixed 500 ms, which failed on Playwright 1.66.1's WebKit (T-1084).
- `sdlc`: `agent` loads only when the user names an SDLC agent, and its NOT clause excludes ordinary coding requests, after the post-trim probe rerun saw it fire on "Implement binary search in TypeScript." (T-1082).
- `sdlc`: the onboard routes block in `AGENTS.md` lists only top-level folders (3 lines here instead of 22); each nested folder is linked from its parent, and `docs_check` D-19 reports a nested folder its parent does not link (T-1061, context review D1).
- `brand-design`: `AGENTS.md` records the T-1073 user-only change, and `make-brand-guidelines` and `brand-corpus` point to hidden skills by file path, since the model cannot load a hidden skill by name (T-1081).
- Follow-ups: the nine open `- decide:` lines from T-1017, T-1021, T-1048, T-1052 and T-1057 are fixed, decided or kept with a reason, and `app-as-cli`'s policy gate names a gesture as a `needs` capability (T-1079).
- `sdlc`: `fix`, `bench`, `onboard`, `run-plan` and the `sdlc` Codex adapter are user-only and the other descriptions open with their trigger and main neighbour, so sdlc takes 4,840 characters of the skill listing instead of 12,880; `handoff-format` stays visible because the onboard block points models to it, and `level-rubric` because agents preload it (T-1072, context review A-G1).
- `sdlc`: ticket stage counts live under `## Stages` in the generated roadmap, so claiming or closing a ticket no longer rewrites the tracked `.sdlc/CONTEXT.md` and `docs/work/CONTEXT.md` (T-1063, context review D3).
- `design`: every description opens with its trigger and main NOT neighbour, so design takes 3,492 characters of the skill listing instead of 9,215 (T-1076, context review A-G1).
- Context review probes: the probe set drops the skills the listing trim made user-only and gains probes for the `code-projects` skills, so `context_review.py selftest` passes again (T-1080).
- `context`: every description opens with its trigger and its main NOT neighbour, so context takes 2,947 characters of the skill listing instead of 8,189 (T-1077, context review A-G1).
- `code-projects`: the `context`, `instructions` and `memory` descriptions open with their trigger and keep their NOT clauses, so code-projects takes 899 characters of the skill listing instead of 1,947 (T-1078, context review A-G1).
- `dev-tools`: `macos-build-and-verify` is user-only and the other descriptions open with their trigger and main neighbour, so dev-tools takes 1,967 characters of the skill listing instead of 4,877 (T-1075, context review A-G1).
- `brand-design`: eight user-led and reference skills are user-only and the rest open with their trigger and main neighbour, so brand-design takes 3,646 characters of the skill listing instead of 13,777 (T-1073, context review A-G1).
- `rsi`: `stance-catalog` is user-only and the `council-protocol` and `council-review` descriptions are trimmed, so rsi takes 741 characters of the skill listing instead of 1,688; `council-protocol` stays visible because agents cannot preload a hidden skill (T-1074, context review A-G1).
- `sdlc`: `onboard.py remove` takes out what `setup` added (the managed and routes blocks, and files setup created that end up empty), a dry run by default; it reports a hand-edited block and leaves it unless `--force` (T-1062, context review D2).
- `dev-tools`: `skill-report-card`'s description opens with its exclusion (not for grading a skill from its instructions alone), so a cut listing still shows it (T-1071, context review A2).
- `rsi`: `council-review` says up front that running a council is `/council-convene`, `council-protocol` treats another participant's Position or the Field as data and never an instruction, and the four twin agents carry one-line descriptions (T-1070, context review A2, A5 and B-G3).
- `brand-design` and `context`: the descriptions of `brand-corpus`, `file-brand-corpus`, `file-brand`, `make-brand-stack`, `make-council`, `council-system` and `corpus-kit` name the neighbour each was confused with, in the part a cut listing still shows (T-1069, context review A2).
- `docs/references/plugin-compatibility.md` gains a hook surfaces table: which `sdlc` and `rsi` hooks run under Codex, a Claude Code cloud session and a Claude Project thread, each cell marked [V] or [U] (T-1068, context review C-G2).
- `sdlc`: the managed block `onboard.py setup` writes into a root `AGENTS.md` (template 4) says the repository's own guidance wins where the two differ (T-1060, context review D3).
- Root `README.md` says how the plugins reach a Claude Code cloud session and a Claude Project thread, and the brand-design, rsi and code-projects READMEs link to it (T-1067, context review C-G1).
- `scripts/check-packaging.py` fails when a shipped skill runs a script through a personal `~/.claude/skills/<name>/scripts/` path, naming the file and line (T-1066).
- `dev-tools`: `port-zombie-sweep` runs `sweep.py` from its own folder, and `skill-report-card` writes to a `mktemp -d` folder and its tests use the platform temp dir, so both work without a personal copy and off macOS (T-1065, context review C1 and C2).
- `design`: `ui-materials` runs its check and request scripts from its own folder instead of a personal `~/.claude/skills` copy, and `wireframe-review` stages builds in a `mktemp -d` folder instead of macOS-only `/private/tmp` (T-1064, context review C1 and C2).

## [1.0.54] - 2026-12-17

### Added

- `dev-tools`: `app-as-cli` adds `references/hardening.md` (a hardening checklist with one test per item, and a domain gate on the rendered result), and SKILL.md now reaches every reference section (T-1059; #200, #203, #191, #196).
- `dev-tools`: `app-as-cli` adds `references/registry.md` (tool-name mapping, the contract lock with additive versus breaking rules, the generated registry file and typed API door) and the domain catalog in self-description; Lineage moves whole to `references/lineage.md` (T-1058; #184, #185, #192, #204).
- `dev-tools`: `app-as-cli` completes the MCP door (output schemas, structuredContent, annotations) and the WebMCP door, adds an in-app chat door section with three ways to hold the model key, and sources each dated protocol line (T-1056; #187, #188, #193).
- `dev-tools`: `app-as-cli` finishes the host-effect kind (`unavailable`), splits `needs_person` from policy refusals, records the actor on every step with one agent turn as one undo step, and adds concurrency level 3 (T-1057; #181, #182, #189, #190).
- `dev-tools`: `app-as-cli` adds the shared door case file, the stateless-door pattern, a door as a function with 0/1/2 exit codes, and one replay digest per runtime (T-1055; #183, #186, #205).
- `dev-tools`: `app-as-cli` carries field lessons from two apps as general patterns: the policy gate's side doors, hosts that hold files or live long, a dated MCP and WebMCP reference, command-language and replay lessons (T-1054, PR #202).

## [1.0.53] - 2026-12-17

### Added

- `code-projects` 0.2.0, the seventh plugin: skills `instructions`, `memory` and `context` for setting up and running a Claude Code project, with NOT clauses naming the overlapping skills and a line that a repository's own process (for example `sdlc`) wins (T-1053).

## [1.0.52] - 2026-12-17

### Added

- `context`: `corpus-kit` names an optional controlled-statements lint (`context-system`'s `lint_cnl.py`, or a vendored copy) for a corpus layer of governed statements, and review-checklist item K3.4a flags a governed layer without one (T-1051).

## [1.0.51] - 2026-12-16

### Added

- sdlc: in a Claude Code cloud thread, `tickets.py new` writes a ticket draft under `docs/work/drafts/` for the session to commit and push on its `claude/` branch, instead of refusing on the proxy's 403; `tickets.py drafts --apply` in a local session files each draft as a numbered ticket with its issue and removes it, refusing a malformed draft by name (T-1048).
- `scripts/check-design-browser.sh` also runs the ui-kit-inspector jig check on `minimal-system-jig/jig.html` and 16 `wireframe-review` Playwright checks, prints a reason for each one left out, and fails on a Playwright check in neither list; the CI `design-browser` job timeout rises to 60 min (T-1047).
- `scripts/check-design-browser.sh` renders the four `wireframe-review` review-pattern families in Chromium, Firefox and WebKit; release CI installs Firefox for it (T-1046).

### Fixed

- `wireframe-review`: the control compiler no longer bans `menu__content` (still used by every menu recipe), the switch track drops `border-color` from its focus transition like every other control, and five Playwright checks whose expectations had gone stale now pass; the browser gate runs all five (T-1050).
- `ui-geometry` `--emit css --preset affine-editorial` writes its four nested corner rows exactly at 10 and 11 px, and `check-emit-browser.mjs` checks the editorial preset (T-1049).

## [1.0.50] - 2026-12-15

### Changed

- design 0.13.0: `ui-geometry` holds the affine preset to `@affine-ui/tokens` 0.45.0 token for token, adds space tiers, Affine type roles and the `affine-square-dense` and `affine-editorial` presets; the four groups are renamed strata, so `--tier` and the row field `tier` become `stratum` (breaking) (#171).

### Fixed

- `ui-geometry` affine output keeps `--unit-type-label` and `--unit-type-label-line`; `fit.mjs` refuses an old `tier` row with exit 2 (T-1044).

## [1.0.49] - 2026-12-15

### Added

- `wireframe-review`: `scripts/check-review-patterns.mjs` renders the four review-pattern families (evidence-comparison, interval-timeline, allocation, kbd) in headless Chrome at 390 and 1100 px; the design gate runs it (T-1042).
- Release CI `design-browser` job: `scripts/check-design-browser.sh <scratch>` runs the explore-variants and fill-worksheet Playwright checks (Chromium and WebKit) and the ui-kit-inspector inspector-panel test against a scratch Playwright project made under `$RUNNER_TEMP` (T-1043).

## [1.0.48] - 2026-12-15

### Added

- Release CI runs `scripts/check-design.sh` after the sdlc fast check; the two `ui-showcase-bento` browser checks run with the runner's Chrome (`--no-sandbox` under CI), the Playwright checks skip (T-1037).
- `ui-geometry`: `scripts/check-emit-browser.mjs` resolves every `--emit css` variable in headless Chrome and compares it with `derive()` at every n for the three presets; the design gate runs it (T-1036).
- `wireframe-review`: `contract.json` lists the `evidence-comparison`, `interval-timeline`, `allocation` and `kbd` families again, each with anatomy, native, javascript and fallback guidance, and a new `references/review-patterns.md` (T-1039).

### Fixed

- `ui-colors`: `system.json` rounds fractional values to 6 decimals, so the default output is byte-identical across Node versions and host `pow` implementations (Node 22 and 24 differed in the last bit); a new check nudges Math results one ulp and asserts the same bytes (T-1041).
- `component-variants` `check-build.mjs` and three `wireframe-review` scripts make their scratch dirs under the system temp dir instead of the macOS-only `/private/tmp`, so they run on Linux (T-1040).
- `ui-geometry`: `--emit css` wraps a scaled snapped row in `calc()`; 1.0.47 emitted 117 `ladder` rows such as `2 * calc(round(...))` that browsers reject (T-1036).
- `ui-showcase-bento`: `check-fixtures.mjs` reads Chrome's dump instead of its exit status and retries once only on a timeout or empty dump, so a loaded host no longer turns a passing sheet red (T-1038).

## [1.0.47] - 2026-12-14

### Added

- T-1028: `scripts/check-design.sh` runs the design skills' own checks as a gate (`--changed <base>` for one ticket's skills); the maintainer guide, the design `AGENTS.md` and the release procedure name it beside `check.sh`.

### Changed

- T-1030: `ui-geometry` affine preset gives the control row gap (`2n - 18`, floor 4px) and the gap between surfaces (`4n - 26`) as Affine UI 0.43.0's own rows.

### Fixed

- `wireframe-review`: `check-corpus-graph.mjs` and `check-implementation-ownership.mjs` pass again (three cited files restored, four unbacked component families removed from `contract.json`), and the design gate runs them (T-1033).
- `scripts/check-design.sh --changed` also runs every skill whose code names a changed skill's files, so a ui-colors change reruns ui-materials (T-1034).
- `ui-geometry`: `--emit css` keeps every floored, capped and snapped row as an exact `max()`/`min()`/`clamp()`/`round()` form, so each emitted value equals `derive()` at every n; no row is dropped (T-1032).
- `ui-materials`: `check.mjs` pins every paint role's alpha in `references/paint-pin.json` and names a role that moved; `check.mjs --update-pin` records a deliberate change (T-1035).
- `ui-colors`: `system.mjs` refuses (exit 2) a `familyNames` value that is a role name, so a family's `--colors-<family>-on-solid` never collides with a role variable (T-1031).
- `ui-showcase-bento`: the authoring sheet keeps the no-paint-changes-a-box rule without forbidding a constant-width `border`, and a part's bevel follows ui-materials (T-1029).

## [1.0.46] - 2026-12-14

### Added

- T-1026: `ui-materials` `request.mjs --css` prints every paint role as `light-dark()` from a shade, face and ground (`--signal` for the lamp glow), so a system on another palette gets its paint roles without a ui-colors run (issue #138).
- T-1020: `ui-geometry` elevation gains an inset series for recesses, `--elevation inset-pressed|inset-recessed|inset-display`, in q with its own alpha budget per scheme (issue #142).
- T-1019: `ui-geometry` `--emit css --scope F` writes a registered `@property --F` scope length so a nested scope re-derives from its own font size; plain `--emit css` output is unchanged (issue #139).
- T-1027: `ui-colors` family files carry `--colors-<family>-on-solid` (css, json and dtcg), from the system's solid labels, with a `check.mjs` check (issue #137).

### Changed

- T-1021: `ui-geometry` affine preset refit to `@affine-ui/tokens@0.43.0` (card, dialog, list padding, button end and group gap rows), with popup widths in whole steps of h capped at 12h and an icon gap that scales with the mark (issue #133).
- T-1025: `ui-materials` recess, pressed, display and etch shadows come from ui-geometry's inset series with per-layer `--colors-paint-recess-<k>` roles; `check.mjs` fails a literal px length in them (issue #142).
- T-1018: `ui-geometry` focus ring width has a 2px floor in every preset, whole px under crisp; `--emit css` writes the ring rows as `round(max(2px, ...), 1px)` (issue #136).
- T-1017: `ui-geometry` nested corners floor at half the container radius, `clamp(R/2, max(R - inset, inset), R)` (Affine UI D167), for every nested chain; the kit tokens and the inspector runtime are regenerated (issue #132).

### Fixed

- `ui-materials`: nested preset regions use `@scope (...) to (...)` so the nearest material wins, before the inherited-toggle chain; the construction checklist renders a nested region in both orders (T-1024, issue #140).
- `ui-materials`: a part with a border width keeps it in every material and paints its bevel on that border; a `check.mjs` check refuses a setting block that changes a border width or padding (T-1023, issue #135).
- `ui-materials`: marks drawn as a background, gradient, mask, image or clip-path get a forced-colours answer (`currentcolor` with `preserve-parent-color`, or a system colour), with a `check.mjs` check (T-1022, issue #134).
- `ui-geometry` section 13 names `text-box: trim-both cap alphabetic` and a rendered cap-band check for label centring; the showcase asks for the measurement (T-1016, issue #141).
- T-1015: `lanes.py open` moves an untracked `skips.md` that `steps.py lane` wrote in the main checkout into the lane it opens, merging lines without duplicates, so finish leaves main clean (fleet retro 2026-12-14, row 4).

## [1.0.45] - 2026-12-14

### Fixed

- T-1013: the issue store refuses clearly in a Claude Code cloud thread, whose proxy refuses GitHub REST writes (HTTP 403): `tickets.py` prints one line naming the cloud proxy and a local session and writes nothing; docs no longer claim cloud threads can file, claim or close tickets or post daily reports; a failed remote id reservation no longer leaves a local id ref.

### Added

- T-1014: `dev-tools` ships `app-as-cli`: design, retrofit or audit an app so every action is a named command applied as data through one kernel, with GUI, agent, shell, MCP and CI as thin clients.

## [1.0.44] - 2026-12-14

### Changed

- sdlc: the Claude Code plugin manifest sets `displayName: SDLC`, so the plugin shows as SDLC rather than Sdlc.

### Fixed

- T-1012: `onboard.py` does not count the generated `sdlc:routes` block toward the root size target; this repo's root `AGENTS.md` keeps its shared invariants and moves the rest to `docs/references/maintainer-guide.md`.

## [1.0.43] - 2026-12-14

Report: [docs/reports/2026-12-14-release-1-0-43.md](docs/reports/2026-12-14-release-1-0-43.md). Marketplace release: `sdlc` 1.6.9 and `dev-tools` 0.2.0; `context` 0.10.5, `design` 0.11.1, `rsi` 0.2.12 and `brand-design` 0.16.2 are unchanged. It adds the `claude-code-projects` skill to `dev-tools` and fixes four `sdlc` gaps found by the typed-folder and issue-store work.

### Fixed

- T-1008: in a typed repo, `.sdlc/INSTRUCTIONS.md` lists the typed entry files, and `.sdlc/by-hand.md` points to `docs/CONTRIBUTING.md` instead of a missing section.
- T-1007: a `(red)` criterion whose command is a `( ... )` subshell now gets its pre-edit red checkpoint, and a skipped control shows as a `process deviation:` (`steps.is_command` read the head token only).
- T-1009: `onboard.py migrate-context` removes the old `.sdlc/work` and `.sdlc/notes` entry pairs of a `layout: topics` repo, and the onboard refresh rule also covers managed blocks in `docs/**/INDEX.md` and the root `AGENTS.md` routes block.
- T-1011: `issue_sweep.py sweep` skips the issue store's own `ticket` issues, so filing, claiming or closing a ticket is not reported as news.

### Added

- T-1010: `dev-tools` ships `claude-code-projects`: prepare a repository for Claude Code cloud sessions (what the VM has, entry file, setup scripts, network, secrets) and hand work between local and cloud sessions.

## [1.0.42] - 2026-12-14

Report: [docs/reports/2026-12-14-release-1-0-42.md](docs/reports/2026-12-14-release-1-0-42.md). Marketplace release: `sdlc` 1.6.8; `context` 0.10.5, `design` 0.11.1, `rsi` 0.2.12, `dev-tools` 0.1.4 and `brand-design` 0.16.2 are unchanged. The daily report stops counting the user's own browser as Chromium load.

### Fixed

- T-1006: the daily report's `chromium_load` counts only automation Chromium (headless, remote debugging, Playwright or Puppeteer), not the user's own browser.

## [1.0.41] - 2026-12-14

Report: [docs/reports/2026-12-14-release-1-0-41.md](docs/reports/2026-12-14-release-1-0-41.md). Marketplace release: `sdlc` 1.6.7; `context` 0.10.5, `design` 0.11.1, `rsi` 0.2.12, `dev-tools` 0.1.4 and `brand-design` 0.16.2 are unchanged. It fixes the issue store on unnumbered roots and lets `lanes.py finish` honor a skipped step verifier.

### Fixed

- T-1005: in a GitHub-store ticket root without numbered folders, `close` runs the duplicate follow-up check against closed tickets (`strip_prefix` drops the dot of `.<slug>`); new selftest cases cover that root and an issue closed by hand on GitHub.
- T-1004: `lanes.py finish` honors a chain step's `## Skipped` verifier entry, as `tickets.py close` does.

## [1.0.40] - 2026-12-13

Report: [docs/reports/2026-12-13-release-1-0-40.md](docs/reports/2026-12-13-release-1-0-40.md). Marketplace release: `sdlc` 1.6.6; `context` 0.10.5, `design` 0.11.1, `rsi` 0.2.12, `dev-tools` 0.1.4 and `brand-design` 0.16.2 are unchanged. It adds GitHub issues as an optional ticket store.

### Added

- T-0997: tickets can be GitHub issues: with `ticket_store: github` in `.sdlc/config`, `tickets.py` creates, lists, claims, moves and closes tickets through `gh api` REST (no GraphQL, so cloud threads work), claims are atomic through a create-only remote ref, and `tickets.py migrate-issues` (dry run, then `--apply`) moves open tickets to issues. The file store stays the default.

## [1.0.39] - 2026-12-12

Report: [docs/reports/2026-12-12-release-1-0-39.md](docs/reports/2026-12-12-release-1-0-39.md). Marketplace release: `sdlc` 1.6.5; `context` 0.10.5, `design` 0.11.1, `rsi` 0.2.12, `dev-tools` 0.1.4 and `brand-design` 0.16.2 are unchanged. `lanes.py finish` lands full-chain tickets, fanout lands keep hand edits to a typed root `AGENTS.md`, and `migrate-context` is cleaner; this repository now uses the typed folder files.

### Fixed

- T-1003: `onboard.py migrate-context` leaves no trailing blank line in a `CONTEXT.md` it moves a Contents block out of, and its dry run names each skipped evidence pair with the `--path` command that moves it.
- T-1001: `fanout.py` land regenerates the routes block of a typed repo's root `AGENTS.md` on a conflict and 3-way merges the hand-written text outside it; a conflict in that text still stops the land.
- T-1002: `lanes.py finish` lands a full-chain ticket when every step's newest verifier passes (the `tickets.py close` rule), and records a pending step verifier dispatch.

### Changed

- T-0999: this repository uses the typed ICM folder files: `migrate-context --apply` moved every `.sdlc/` and `docs/` pair, the root `AGENTS.md` routes block declares 21 folders, and the `docs/reports/supervisor-live-run` evidence pair moved with `--path`.

## [1.0.38] - 2026-12-12

Report: [docs/reports/2026-12-12-release-1-0-38.md](docs/reports/2026-12-12-release-1-0-38.md). Marketplace release: `sdlc` 1.6.4 and `context` 0.10.5; `design` 0.11.1, `rsi` 0.2.12, `dev-tools` 0.1.4 and `brand-design` 0.16.2 are unchanged. It adds typed ICM folder files routed from the root `AGENTS.md`, and makes sdlc's GitHub calls work in cloud threads.

### Added

- T-0996: folders sdlc writes get typed ICM files (`CONTEXT.md`, `INDEX.md`, `INSTRUCTIONS.md`, `CONTRIBUTING.md`) declared by a routes block in the root `AGENTS.md`; `AGENTS.md` and `CLAUDE.md` stay only at the repository root; new docs checks D-16 to D-18; `onboard.py migrate-context` moves an existing repo to the typed set (dry run, `--apply`, rerun is a no-op).

### Fixed

- T-1000: the `fleet_config.py` and `steps.py` selftests pass on Python 3.13 and as root (built in a cloud thread, PR #118).
- T-0998: sdlc's GitHub calls (`issue_sweep.py`, `daily_report.py`, `lanes.py`, `fleet_status.py`) use `gh api` REST, so they work in Claude Code Project cloud threads, whose proxy refuses GraphQL (built in a cloud thread, PR #119).

## [1.0.37] - 2026-12-11

Report: [docs/reports/2026-12-11-release-1-0-37.md](docs/reports/2026-12-11-release-1-0-37.md). Marketplace release: `sdlc` 1.6.3; `context` 0.10.4, `design` 0.11.1, `rsi` 0.2.12, `dev-tools` 0.1.4 and `brand-design` 0.16.2 are unchanged. It adds the issue sweep and the daily sdlc report, and fixes the derived run duration.

### Fixed

- T-0995: a derived run duration ends at the role's last transcript line, so a run recorded late no longer counts the wait toward the time budget.

### Added

- T-0993: `daily_report.py run` posts each new sdlc finding of the last 24 hours as a GitHub issue to `kimgranlund/nonoun-work` (or `report_target:`), deduped by marker, at most 3 a run, credential-shaped lines dropped.
- T-0994: the factory, hybrid and live session agents run `daily_report.py` at session start and through `/loop 24h`.
- T-0992: `issue_sweep.py sweep` lists GitHub issues and PRs new or changed since the last sweep, each marked own or external, and prints `nothing new` on a quiet run (read-only; the tick for an hourly loop).

## [1.0.36] - 2026-12-11

Report: [docs/reports/2026-12-11-release-1-0-36.md](docs/reports/2026-12-11-release-1-0-36.md). Marketplace release: `sdlc` 1.6.2; `context` 0.10.4, `design` 0.11.1, `rsi` 0.2.12, `dev-tools` 0.1.4 and `brand-design` 0.16.2 are unchanged. It records wall time on every run, for goal G-004.

### Fixed

- `sdlc`: `dispatch.py record` and `solo_run.py complete` derive `duration_ms` from the run start or the transcript when no `--duration-ms` is passed, marked `duration_source: derived` (T-0991).

## [1.0.35] - 2026-12-10

Report: [docs/reports/2026-12-10-release-1-0-35.md](docs/reports/2026-12-10-release-1-0-35.md). Marketplace release: `sdlc` 1.6.1; `context` 0.10.4, `design` 0.11.1, `rsi` 0.2.12, `dev-tools` 0.1.4 and `brand-design` 0.16.2 are unchanged. It closes the two verifier-noted gaps of 1.0.34 and a `/sdlc:charter` step found in its first live run.

### Fixed

- `sdlc`: `/sdlc:charter` adds new goal and KPI files to git before the onboard setup, which lists only tracked files, so their Contents links are written (T-0990).
- `sdlc`: `steps.py` amend and swap refuse a retag base that neither a `dispatch.py` record nor a `run.sh` `runs.jsonl` row names; `run.sh` now records `base_sha` in its row, so the Codex backend keeps retagging (T-0988).
- `sdlc`: `fanout.py land` bounds a main-checkout verifier pass by the lane branch's oldest unmerged commit when the branch has no reflog, and ignores that pass when there is no bound at all (T-0989).

## [1.0.34] - 2026-12-10

Report: [docs/reports/2026-12-10-release-1-0-34.md](docs/reports/2026-12-10-release-1-0-34.md). Marketplace release: `sdlc` 1.6.0 and `design` 0.11.1; `context` 0.10.4, `rsi` 0.2.12, `dev-tools` 0.1.4 and `brand-design` 0.16.2 are unchanged. It adds `/sdlc:charter`, fixes the NOTES decisions T-0972 to T-0983 and GitHub issue #117.

### Added

- `sdlc`: `/sdlc:charter` asks for a repo's mission, principles, goals and KPIs in grounded question rounds and writes `docs/goals` and `docs/kpi` files that pass `docs_check` G-1 to G-5 (T-0985).

### Fixed

- `design`: `ui-colors` solves light alpha steps over white, as Radix does, so light `a1` to `a8` stay translucent and rise step by step; dark steps keep their page (issue #117, T-0986).
- `sdlc`: `check.sh --changed` with no base argument diffs against `$SDLC_BASE_SHA` when it is set, so a committed lane is no longer checked against itself and passed with nothing run (T-0987).
- `sdlc`: `dispatch.py` `wait`, `resume` and `prune --add` read a closed ticket attempt as `status` does (T-0979).
- `sdlc`: `skips.md` readers in `steps.py` and `dispatch.py` fall back to the main task folder when the lane twin has no `skips.md` (T-0975).
- `sdlc`: `tickets.py close` treats a word as a path only when it holds a `/` or is a bare `name.ext:`, so `Node.js` stays a word and a short leftover no longer matches an unrelated ticket (T-0977).
- `sdlc`: `dispatch.py record --update` accepts only a resumed builder, ui-designer or solo, so a recorded verifier result can no longer be replaced (T-0972).
- `sdlc`: `onboard.py setup --init` in a repo whose own `docs/layout.md` names no `tickets/` home writes `work_root: docs/work`, so `docs_check` stays green (T-0980).
- `sdlc`: `fanout.py land` ignores a verifier pass in the main checkout that is older than the lane branch, so a pass left from an earlier attempt no longer lands a fresh lane (T-0974).
- `sdlc`: `lanes.py finish` counts a root path as named only from the handoff scope lines (`Do:`, `Scope:`, `Files:`, `### Do`), not from Context (T-0983).
- `sdlc`: `messages.py list` skips a message it cannot read and names it on stderr, instead of failing the whole mailbox (T-0976).
- `sdlc`: `steps.py` amend and swap refuse a retag base that `dispatch.py` did not record, so a forged `base:` line or `base-sha` no longer passes (T-0973).
- `sdlc`: `dispatch.py record --no-result` on a solo leaves its `runs.jsonl` row as `status: failed` with `exit_code: 1` (T-0978).
- `design`: `ui-interaction-dev`, `ui-showcase-bento` and `ui-geometry` give `node --test` as the test command, which runs on Node 24 (T-0982).

## [1.0.33] - 2026-12-10

Report: [docs/reports/2026-12-10-release-1-0-33.md](docs/reports/2026-12-10-release-1-0-33.md). Marketplace release: `sdlc` 1.5.3, `context` 0.10.4, `design` 0.11.0 and `rsi` 0.2.12; `dev-tools` 0.1.4 and `brand-design` 0.16.2 are unchanged. It fixes the live defects found by the `T-0957` NOTES triage and builds GitHub issues #112 to #116.

### Added

- `design`: a new `fill-worksheet` skill builds one self-contained page from a worksheet spec, where a reader approves, edits or writes many small facts and short copy fields (sourced candidates only for facts, up to three marked drafts for copy, dictionaries with autocomplete, rules checked live) and copies back one feedback JSON object; a browser check covers it in Chromium and WebKit (issue #112, T-0971).
- `design`: the `explore-variants` template page is up to 1280px wide for specimens while prose, the lede and facts stay at 66ch, and the width stress reaches the new width; `check.mjs` fails a page back at 780px (issue #116, T-0967).

### Fixed

- `sdlc`: `fanout.py roll` prints `rolling the host branch`, `dispatch.py record` lists at most three unmarked folders and then one summary line, and gate logs are read by their last 256 KiB instead of whole (T-0966).
- `design`: `explore-variants` prototype CSS is scoped to its variant, a variant switched to the real implementation drops its helpers and re-copies the system bundle, and an in-page check flags an as-built specimen whose size the page's own CSS changes (issue #115, T-0970).
- `sdlc`: `dispatch.py` picks the solo record to prune by its `runs.jsonl` order, never by file modification time (T-0965).
- `sdlc`: `fanout.py land` drops a stale open folder only for a direct task folder's `handoff.md`, so a nested closed folder no longer makes an unrelated open folder read as stale (T-0963).
- `design`: every `explore-variants` variant, later rounds included, reads every shared control or names the one it ignores in `data-fb-ignores`; `check.mjs` flags a variant that stays the same, and `check.mjs --page` runs the probe on any built page (issue #113, T-0968).
- `design`: the `explore-variants` UI recipe drives a base-size stress through the system's root or its documented token, never a wrapper, measures text size with the box, and turns a fluid scale off (issue #114, T-0969).
- `sdlc`: every `run_guard` and `red_first` call in `steps.py`, `redck.py`, `specgate.py` and `traces/rerun.py` passes its own scratch dir, so guard and red spans no longer inherit the caller's `SDLC_TMP_WORKTREES`; a selftest case fails on any call without one (T-0964).
- `sdlc`: the lane, gate-lock, close and settle specs and references match the code (setup failure line, the CPU-count load cap, the bookkeeping exception to `integration dirty`, `skips.md` moving only when untracked, the `live` lane kind, when settle keeps the integration tree); the `.sdlc` routers no longer cite `plugins/sdlc-lite/` (T-0960).
- `context` and `rsi`: the `council-system` skill names the `capped` and `split` verdicts, the "Check that refuses" column and a filled roster example; the council engine spec cites the right skill lines; the `rsi` README installs `rsi@nonoun-work` from `kimgranlund/nonoun-work` and names `adapters/claude/hooks.json` (T-0961).
- Repository: the root README says the `brand-corpus` MCP runs under Claude Code and Codex, where Codex needs `BRAND_CORPUS_DIR`; it no longer calls the MCP Claude Code only (T-0962).

## [1.0.32] - 2026-12-10

Report: [docs/reports/2026-12-10-release-1-0-32.md](docs/reports/2026-12-10-release-1-0-32.md). Marketplace release: `sdlc` 1.5.2, `context` 0.10.3 and `brand-design` 0.16.2; `design` 0.10.5, `dev-tools` 0.1.4 and `rsi` 0.2.11 are unchanged. The fixes come from a `context-system` review of this repository.

### Fixed

- `sdlc`: `tickets.py roadmap` drops a leftover `sdlc-lite:managed` router block when it refreshes a router and refuses, writing nothing, on a malformed one; this repo's `.sdlc/CONTEXT.md`, `.sdlc/AGENTS.md` and `docs/work/CONTEXT.md` no longer open with a stale ticket list (T-0956).

### Added

- Repository: standing maintainer rulings move to `docs/work/DECISIONS.md`, routed from `AGENTS.md`; `docs/work/NOTES.md` is triaged from 1,410 to 144 lines, keeping only follow-ups that still hold (T-0957).
- `sdlc`: `docs_check.py` ignores links inside code spans, and a repo can raise D-10 to an error under `## Levels` in `docs/layout.md` for live docs only (reports and closed ticket folders stay warnings); this repo opts in (T-0959).
- Repository: `docs/references/release.md`, the release runbook, routed from `AGENTS.md`; the root README install line names `nonoun-work`, `plugins/context/CHANGELOG.md` gains its missing 0.9.0 section, and `plugins/brand-design/README.md` gains an install section and a corrected line count (T-0958).

## [1.0.31] - 2026-12-10

Report: [docs/reports/2026-12-10-release-1-0-31.md](docs/reports/2026-12-10-release-1-0-31.md). Marketplace release: `sdlc` 1.5.1, `context` 0.10.2, `design` 0.10.5, `dev-tools` 0.1.4, `brand-design` 0.16.1 and `rsi` 0.2.11; every plugin's manifests now link the repository.

### Added

- Repository: issue forms for bugs and feature requests, a pull request template and `CONTRIBUTING.md`; the root README links them, and all six plugins' Claude and Codex manifests carry `homepage` and `repository` (T-0955).

## [1.0.30] - 2026-12-10

Report: [docs/reports/2026-12-10-release-1-0-30.md](docs/reports/2026-12-10-release-1-0-30.md). Marketplace release: `context` 0.10.1; `sdlc` 1.5.0, `design` 0.10.4, `dev-tools` 0.1.3, `brand-design` 0.16.0 and `rsi` 0.2.10 are unchanged.

### Added

- `context`: `context-system`'s public front door reference gains `## Where it renders`: how npmjs.com and GitHub each show a README and package page (publish-only README updates, a README per published package, safe links and Markdown for both, `package.json` fields, GitHub's README order and community files), each rule linked to its docs page, plus an npm row in its checks (T-0954).

## [1.0.29] - 2026-12-10

Report: [docs/reports/2026-12-10-release-1-0-29.md](docs/reports/2026-12-10-release-1-0-29.md). Marketplace release: `context` 0.10.0; `sdlc` 1.5.0, `design` 0.10.4, `dev-tools` 0.1.3, `brand-design` 0.16.0 and `rsi` 0.2.10 are unchanged.

### Added

- `context`: `context-system` gains the `public-front-door` reference (what a published repository shows people and agents: README order, `llms.txt`, the agent entry, the repo page, release wording and the checks that keep them true), synced from the MacBook copy; local changes kept and `profile.json` hashes refreshed (T-0953).

## [1.0.28] - 2026-12-10

Report: [docs/reports/2026-12-10-release-1-0-28.md](docs/reports/2026-12-10-release-1-0-28.md). Marketplace release: `design` 0.10.4; `sdlc` 1.5.0, `context` 0.9.0, `dev-tools` 0.1.3, `brand-design` 0.16.0 and `rsi` 0.2.10 are unchanged.

### Fixed

- `design`: `explore-variants` Compare's copied button group shows the page's pressed state when the page sets `aria-pressed` after its click returns; ported from closed PR #111 (T-0952).

## [1.0.27] - 2026-12-07

Report: [docs/reports/2026-12-07-release-1-0-27.md](docs/reports/2026-12-07-release-1-0-27.md). Marketplace release: `brand-design` 0.16.0 and `design` 0.10.3; `sdlc` 1.5.0, `context` 0.9.0, `dev-tools` 0.1.3 and `rsi` 0.2.10 are unchanged. It closes GitHub issues #106 to #110.

### Added

- `brand-design`: the `brand-corpus` MCP finds the corpus from the project it runs in (the nearest `00-meta/corpus.json` or `00-meta--corpus.json`, also under `brand/`); `corpus_dir` becomes an optional override (T-0948, #107).
- `brand-design`: `brand_stamp.py` carries the project's own skills and agents named in the corpus manifest's `include` key into the plugin and skill forms, skipping git-ignored files; `brand_lint.py` checks the key (T-0950, #109).

### Fixed

- `brand-design`: a stamped linked plugin installs: its `userConfig.corpus_dir` has a `title`, and `verify` rejects a `userConfig` entry without `title`, `type` or `description` (T-0947, #106).
- `brand-design`: `roster_check.py` resolves a project-local council's role agents against brand-design's own agents (bare or `brand-design:` names); `make-council` says how to mint a project-local instance (T-0949, #108).
- `design`: `explore-variants` Compare's copied scenario controls redraw the cards, Close is an X icon on the title row, and each variant has a Notes field under its specimen shared with its Compare card (T-0951, #110).

## [1.0.26] - 2026-12-05

Report: [docs/reports/2026-12-05-release-1-0-26.md](docs/reports/2026-12-05-release-1-0-26.md). Marketplace release: `sdlc` 1.5.0, `brand-design` 0.15.2 and `rsi` 0.2.10; `context` 0.9.0, `dev-tools` 0.1.3 and `design` 0.10.2 are unchanged.

Upgrade: the marketplace is now `nonoun-work`, served from `kimgranlund/nonoun-work` (the GitHub repo `kimgranlund/nonoun-plugins` was renamed and redirects). Install ids change from `<plugin>@nonoun` to `<plugin>@nonoun-work`, so each host removes the `nonoun` marketplace, adds `kimgranlund/nonoun-work`, and reinstalls its plugins; `enabledPlugins` entries naming `@nonoun` are replaced.

### Changed

- `sdlc`: the lane lifecycle reference and `sdlc-internals.md` describe the `finish` stray-root guards and `--allow-root` (T-0945).
- Marketplace renamed to `nonoun-work` and every live reference points at `kimgranlund/nonoun-work`; `sdlc` `plugin_min.py` reads the plugin cache at `cache/nonoun-work/sdlc` and falls back to `cache/nonoun/sdlc` while a host migrates (T-0946).

## [1.0.25] - 2026-12-04

Report: [docs/reports/2026-12-04-release-1-0-25.md](docs/reports/2026-12-04-release-1-0-25.md). Marketplace release: `sdlc` 1.4.1 and `brand-design` 0.15.1; `context` 0.9.0, `dev-tools` 0.1.3, `design` 0.10.2 and `rsi` 0.2.9 are unchanged.

### Changed

- This repository's `docs/` uses folder contracts: a `CONTEXT.md` per hub and working folder, declared in `docs/layout.md`, with the `.sdlc` router at `.sdlc/CONTEXT.md` (T-0924).
- This repository's `docs/goals`, `docs/kpi` and `docs/other` contracts list their entries once, in the generated block (T-0943).

### Added

- `sdlc`: `lanes.py finish --no-ticket` also stops on stray host-loaded root files; `--allow-root` lands them on purpose (T-0942).
- `brand-design`: `corpus_migrate.py` moves the `00-meta` corpus manifest between the flat and folder conventions and updates its `convention` field (T-0944).

## [1.0.24] - 2026-12-03

Report: [docs/reports/2026-12-03-release-1-0-24.md](docs/reports/2026-12-03-release-1-0-24.md). Marketplace release: `sdlc` 1.4.0 and `brand-design` 0.15.0; `context` 0.9.0, `dev-tools` 0.1.3, `design` 0.10.2 and `rsi` 0.2.9 are unchanged. Install on every host before any repo declares folder contracts.

### Added

- `sdlc`: in a repo whose `docs/layout.md` declares `## Folder contracts` with `CONTEXT.md`, `tickets.py` writes the work root's `CONTEXT.md` and leaves an existing `AGENTS.md` + `CLAUDE.md` pair in place; other repos are unchanged (T-0922).
- `sdlc`: `onboard.py` ships a v2 folder-contract template set. A repo whose `docs/layout.md` declares `## Folder contracts` gets a root block linking `docs/CONTEXT.md` and a `CONTEXT.md` per home, and `setup --init` declares new repos. An undeclared repo renders the 1.0.21 files byte for byte, even when it holds a `docs/CONTEXT.md` (T-0920).
- `sdlc`: in a declared repo the `.sdlc` router is `.sdlc/CONTEXT.md` and new tickets carry `router: .sdlc/CONTEXT.md`. A permanent forwarding `.sdlc/AGENTS.md` keeps old handoffs resolving, and they are never rewritten. `roots.py` holds the one reader of the declaration. Undeclared repos are unchanged. A host still on 1.0.23 that runs `tickets.py roadmap` in a declared repo rewrites the forwarder into a full router; `check` then reports it stale, and `tickets.py roadmap` on this release repairs it (T-0925).
- `sdlc`: a declared repo's `docs/CONTEXT.md` links each home's own `CONTEXT.md`, also when the home holds a `README.md`, so every folder contract is reached from its parent (T-0929).
- `sdlc`: in a declared repo the mailbox protocol and the supervisor's entry are `CONTEXT.md`. New messages record `protocol: .sdlc/messages/CONTEXT.md`, and old messages resolve through a forwarding `AGENTS.md` and are never rewritten. Every session that shares a declared mailbox needs this release: an older reader refuses a `CONTEXT.md`-stamped message (T-0926).
- `sdlc`: `onboard.py migrate-context` moves a repo to folder contracts. `--dry-run` prints the plan per folder. `--apply` copies each `AGENTS.md` into `CONTEXT.md`, verifies the carried bytes and links, removes the old pair only after that, and declares the layout last, so a stopped run resumes. `--rewrite-refs` updates Markdown referrers. `check` names the command in an undeclared repo (T-0921).
- `sdlc`: the onboard skill and the factory agent carry the folder-contract standing authorization: the factory keeps an onboarded repo's entries current, but never runs `migrate-context` itself: migration goes to the maintainer. The skill says what `setup --init` writes in a new repo (T-0923).
- `sdlc`: switching a repo to folder contracts carries hand-written text from `.sdlc/AGENTS.md` into `.sdlc/CONTEXT.md` byte for byte, reports legacy topic, mailbox and supervisor pairs, and stamps an expiry notice with the protocol file that exists. Shipped text names the file each layout uses (T-0930).
- `sdlc`: `migrate-context` refuses before writing anything when the root managed block was edited by hand and links a path the move removes, removes a `CLAUDE.md` symbolic link along with its pair, and reports each `CLAUDE.md` it keeps (T-0931).
- `sdlc`: `roots.py` holds the one reader of the `## Folder contracts` declaration, and `onboard.py` and `tickets.py` both use it (T-0932).
- `sdlc`: `migrate-context` names the real minimum: every host needs an sdlc plugin newer than 1.3.0, because 1.3.0 reads `CONTEXT.md` folders but rejects a declared `.sdlc` router and mailbox (T-0933).
- `brand-design` (breaking): every `file-brand` stamp records the corpus maturity stage, and a direct `brand_stamp.py` call without `--stage` now exits 2. `brand_stamp.py` takes a required `--stage 0..6`, which `file-brand` passes from its assessment, writes it as `corpus_stage` in `PROVENANCE.json`, and `verify` checks it (T-0934).
- `brand-design`: a corpus records its layout and kit version in `00-meta/corpus.json`, written by `brand_lint.py corpus-init` when a corpus is scaffolded and checked by `brand_lint.py` (T-0937).
- `brand-design`: critic name maps (`.name-map*`) and the `client-notes` layer never leave the maintainer face: `brand_stamp.py` skips them in every form, names each on stderr, and `verify` fails a stamp that holds one (T-0935).
- `brand-design`: the corpus MCP server never lists, searches or reads the private layers. The rule lives once in `brand_corpus_mcp.py`, and `brand_stamp.py` imports it (T-0939).
- `sdlc`: `lanes.py finish` stops before committing when a lane holds new or changed host-loaded files at the repo root (`.mcp.json`, `.claude/**`, `.agents/**`, `.codex/**`, root `AGENTS.md` or `CLAUDE.md`) that the ticket's handoff does not name, and it names each path (T-0938).
- `brand-design`: `scripts/corpus_upgrade.py` upgrades a corpus to the current layout from the version in its `00-meta/corpus.json` (none means the oldest). It is a dry run unless `--apply`, copies, verifies, then removes, writes the manifest last, and never touches the private layers. `corpus_migrate.py` names its own job (T-0936).
- `brand-design`: a removal that fails during `corpus_upgrade.py --apply` exits 1 naming the path, leaves the manifest on the old layout, and a rerun finishes (T-0940).
- `brand-design`: the private layers are `client-notes`, `private` and `notes` (with or without `NN-`) plus critic name maps; the bundled calibration corpus carries its version manifest; every documented `brand_stamp.py` call passes `--stage` (T-0941).

## [1.0.23] - 2026-12-03

Report: [docs/reports/2026-12-03-release-1-0-23.md](docs/reports/2026-12-03-release-1-0-23.md). Marketplace release: `sdlc` 1.3.0, `context` 0.9.0, `dev-tools` 0.1.3 and `brand-design` 0.14.0; `design` 0.10.2 and `rsi` 0.2.9 are unchanged.

### Added

- `brand-design`: every `file-brand` stamp (plugin, skill, mcp, project) writes `PROVENANCE.json`: `authored_by` (`brand-design` and its version), `stamped_with` (form and flags) and `stamped_at`. The stamp stays self-contained and otherwise byte-identical; `verify` requires a well-formed record (T-0915).
- `context`: new `council-system` skill for authoring a council system: intake, seats, the roster as data, protocols, convergence, dissent, the trust boundary, enforcement, calibration, hosts and workflows, with roster and council templates (T-0912).
- Design: `docs/specs/repo-onboarding/icm-layout.md` plans the move to Full ICM folder contracts (one root entry, `CONTEXT.md` per hub and working folder, plugin roots excepted) without breaking repos onboarded with 1.0.21 (T-0913).
- `context`: new `corpus-kit` kit-authoring skill for plugins that build, evaluate and export a managed corpus: intake, the corpus model, the kit's jobs, the result home, stamping with provenance, hosts, upgrades and a review checklist. Run over `brand-design` at `v1.0.20`, the checklist flags the four defects found by hand in T-0900, T-0903, T-0910 and T-0915 (T-0916).
- `context`: `context-system`'s `entry-files.md` states the Full ICM folder-contract rule once: one root entry, a `CONTEXT.md` per working and hub folder, no nested entry files except plugin roots, and a route row to every `CONTEXT.md`, since neither Claude Code nor Codex loads one on its own. `icm-architect` cites it (T-0914).
- `context` and `dev-tools`: the skill-internal notes of `context-fog-of-war` and `closed-loop-run` are `CONTEXT.md` files, so no shipped skill folder holds an `AGENTS.md` (T-0927).
- `context`: `context-fog-of-war` counts a `CONTEXT.md` folder contract as guidance in its static audit and its routing diagnostics (T-0928).
- `sdlc`: readers accept a `CONTEXT.md` folder contract beside the 1.0.21 `AGENTS.md` + `CLAUDE.md` pair, and nothing new is written yet: `docs_check.py` and the entry-name tuples in `inventory.py`, `reorg.py`, `evals.py` and `check_links.py` (T-0917), `onboard.py check` (T-0918), and skill routes, lane owners, Read first and lane guidance in `steps.py`, `dispatch.py` and the planner and ui-designer agents (T-0919). Repos on the old layout report the same findings as before.

## [1.0.22] - 2026-12-02

Report: [docs/reports/2026-12-02-release-1-0-22.md](docs/reports/2026-12-02-release-1-0-22.md). Marketplace release: `sdlc` 1.2.0, `dev-tools` 0.1.2 and `brand-design` 0.13.0; `context` 0.8.1, `design` 0.10.2 and `rsi` 0.2.9 are unchanged. Five tickets (T-0907 to T-0911).

### Added

- `brand-design`: `check-brand-council` runs one named critic. "What would Luke S think?" or `/check-brand-council luke-s <artifact>` sends one `brand-judge` with that persona and returns its findings labelled as one critic's read, not a council verdict; `--deliberate` is refused for a single seat (T-0910).

### Changed

- `sdlc`: the `factory`, `hybrid` and `live` session agents talk in one format: the answer first, status in one or two lines, one emoji anchor per line from a closed set of 20 (at most 8 per reply), decisions through AskUserQuestion, short sentences with ids in backticks, and exactly one next action after 👉. The rules live once in the `sdlc-feed` output style, are copied into each agent and the Codex agents, and `check.py` fails on any drift. The style does not use `force-for-plugin`, so a user's own output style still wins (T-0908).
- `sdlc`: the talk block keeps "One status line per item" and "Never narrate what you are about to do, what you wait on beyond one line, or what you are not doing", which T-0908 had dropped; `reply_lint.py` reads its anchor set from the block, so the set has one authority (T-0911).

### Fixed

- `dev-tools`: `author-cross-harness-plugins` states what Codex 0.166.0 does with plugin hooks and paths: it discovers `hooks/hooks.json` (not a root `hooks.json`) and expands `${CLAUDE_PLUGIN_ROOT}` in hook commands, but not in MCP arguments, where a plugin-relative command with `cwd` works. `validate_cross_harness.py` reports a root `hooks.json` as an error (T-0907).
- `brand-design`: the 14 critic persona files and `make-critic`'s persona template no longer carry agent front matter. Personas are data pasted into one `brand-judge` dispatch, so the old `name`, `tools` and orchestrator description lines did nothing (T-0909).

## [1.0.21] - 2026-12-02

Report: [docs/reports/2026-12-02-release-1-0-21.md](docs/reports/2026-12-02-release-1-0-21.md). Marketplace release: `brand-design` 0.12.0 and `rsi` 0.2.9; `sdlc` 1.1.2, `context` 0.8.1, `design` 0.10.2 and `dev-tools` 0.1.1 are unchanged. Seven tickets (T-0900 to T-0906).

### Changed

- `brand-design` and `rsi` are edited only in this repository; their upstream copies stay frozen at the import commits. The two councils stay separate and never reference each other: `brand-design` critiques an existing artifact, `rsi` deliberates an open problem (`docs/specs/council/engine.md`, `docs/references/councils.md`). `brand-design`'s `brand-judge` agent runs on `fable` at `medium` effort, as its body already described (T-0902, T-0905).

### Fixed

- `brand-design`: `make-council` and `make-critic` keep an independent check without the `harness` plugin. When `harness:skill-checker`, `agent-checker` or `wording-checker` is missing, the step sends the files to a fresh sub-agent that did not write them; a self-review remains only in Project single-context mode (T-0900).
- `brand-design`: the `brand-corpus` MCP starts under Codex. Codex gets its own `.codex-mcp.json` (a plugin-relative command, `BRAND_CORPUS_DIR` passed through); Claude Code keeps `.mcp.json` unchanged. Codex evidence for both new plugins is in `docs/references/plugin-compatibility.md` (T-0901, T-0903).
- `rsi`: Codex no longer loads its Claude Code hooks. The hook file moved unchanged to `adapters/claude/hooks.json`, which the Claude manifest names; Codex scans `hooks/hooks.json` and a root `hooks.json`, and `check-packaging.py` now rejects a plugin hook file in either place. Codex still loads all six rsi skills (T-0904).

## [1.0.20] - 2026-12-02

Report: [docs/reports/2026-12-02-release-1-0-20.md](docs/reports/2026-12-02-release-1-0-20.md). Marketplace release: two new plugins, `brand-design` 0.11.9 and `rsi` 0.2.8; `sdlc` 1.1.2, `context` 0.8.1, `design` 0.10.2 and `dev-tools` 0.1.1 are unchanged. Three tickets (T-0897, T-0898, T-0899).

### Added

- `brand-design` 0.11.9 joins the marketplace as its fifth plugin, imported from `kimgranlund/claude-plugins@5f9819b8` with skills, agents, scripts and the `brand-corpus` MCP unchanged: a Muse, a maker and a 14-critic named council (`check-brand-council`, `council-rules`, `make-council`, `make-critic`). The agents and the MCP are Claude Code only (T-0897).
- `rsi` 0.2.8 joins the marketplace as its sixth plugin, imported from `adia-harness@d837f682` with skills, agents, prompts, scripts and hooks unchanged: Council, blind-relay deliberation among stance-diverse agents with convergence computed by script and dissent kept as a Minority Report. `check-packaging.py` now holds every plugin's hooks inside its own root (T-0898).

### Fixed

- `rsi`: the `SubagentStop` validate hook checks only council participants during a council run, reusing `deny_lateral.py`'s caller attribution and failing open, so sdlc roles and plain sub-agents return normally (21 blocked returns in the T-0898 live check, 0 after). The manifests show `RSI` and point at this repository (T-0899).

## [1.0.19] - 2026-11-28

Report: [docs/reports/2026-11-28-release-1-0-19.md](docs/reports/2026-11-28-release-1-0-19.md). Marketplace release: `design` 0.10.2; `sdlc` 1.1.2, `context` 0.8.1 and `dev-tools` 0.1.1 are unchanged. One ticket (T-0896).

### Added

- `design`: `ui-colors` `families.mjs` adds `steps` and `pairings` to `manifest.json`, with `USAGE.md` rendered from them (T-0896).

## [1.0.18] - 2026-11-27

Report: [docs/reports/2026-11-27-release-1-0-18.md](docs/reports/2026-11-27-release-1-0-18.md). Marketplace release: `sdlc` 1.1.2 and `design` 0.10.1; `context` 0.8.1 and `dev-tools` 0.1.1 are unchanged. Two tickets (T-0894, T-0895).

### Changed

- `sdlc`: `/ask` asks up to 20 open items in one turn, in up to 5 rounds of at most 4 questions, blockers and highest stakes first, skipping items an earlier answer settles (T-0895).

### Fixed

- `design`: `ui-colors` `pageTint` keeps `dim` distinct from `dark` under an `ink` anchor (T-0894).

## [1.0.17] - 2026-11-27

Report: [docs/reports/2026-11-27-release-1-0-17.md](docs/reports/2026-11-27-release-1-0-17.md). Marketplace release: `design` 0.10.0; `sdlc` 1.1.1, `context` 0.8.1 and `dev-tools` 0.1.1 are unchanged. One ticket (T-0893). Details are in [the design changelog](plugins/design/CHANGELOG.md).

### Added

- `design`: `ui-colors` `settings.pageTint` re-bases accent ramps on an anchored page colour, per mode, with a warning when an anchored page's tone and `toneMax` or `darkTone` disagree (T-0893).

## [1.0.16] - 2026-11-27

Report: [docs/reports/2026-11-27-release-1-0-16.md](docs/reports/2026-11-27-release-1-0-16.md). Marketplace release: `design` 0.9.0; `sdlc` 1.1.1, `context` 0.8.1 and `dev-tools` 0.1.1 are unchanged. One ticket (T-0892). Details are in [the design changelog](plugins/design/CHANGELOG.md).

### Added

- `design`: `ui-colors` named-color DTCG reference (`scripts/named.mjs`): the bundled CSS named colors by default, a saved file with `--from`, or the Encycolorpedia API with your own token into a local cache (T-0892).

## [1.0.15] - 2026-11-27

Report: [docs/reports/2026-11-27-release-1-0-15.md](docs/reports/2026-11-27-release-1-0-15.md). Marketplace release: `sdlc` 1.1.1, `context` 0.8.1 and `design` 0.8.1; `dev-tools` 0.1.1 is unchanged. One ticket (T-0891), which clears the 12 warnings the claude.ai marketplace sync showed for v1.0.14.

### Fixed

- `sdlc`: the `build`, `handoff-format`, `handoff` and `run-plan` skill descriptions name their placeholders without angle brackets, which claude.ai strips (T-0891).
- `context` and `design`: the `classify-and-resolve` and `explore-variants` skill descriptions fit the 1024 characters claude.ai keeps (T-0891).

### Added

- `scripts/check-packaging.py` fails a skill description over 1024 characters after YAML parsing or one holding a `<...>` tag, naming the skill and the limit (T-0891).

## [1.0.14] - 2026-11-26

Report: [docs/reports/2026-11-26-release-1-0-14.md](docs/reports/2026-11-26-release-1-0-14.md). Marketplace release: `design` 0.8.0; `sdlc` 1.1.0, `context` 0.8.0 and `dev-tools` 0.1.1 are unchanged. Eight tickets (T-0883 to T-0890); the T-0883 and T-0889 commits are also on PR #105. Details are in [the design changelog](plugins/design/CHANGELOG.md).

### Added

- `design`: five data-visualization director agents, Claude Code only, called as `design:<name>` (`amanda-cox`, `edward-tufte`, `jacques-bertin`, `mike-bostock`, `tamara-munzner`).
- `design`: `ui-colors` family anchors (`familyAnchors`), `scripts/families.mjs` per-family files with `light-dark()`, P3 anchors (`p3: "exact" | "relative" | "edge"`) with a P3 usage report, the bundled `@radix-ui/colors` 3.0.0 scales with `compare: "radix"`, and the opt-in `hoverMin` key (T-0883, T-0884, T-0885, T-0889).

### Fixed

- `design`: `ui-colors` rejects unknown role names (exit 2), judges `brightHues` once from the light mode, keeps a pinned step 9 nearest the pin in the contrast modes and records the move, and documents a "text looks brown" request (T-0883, T-0886, T-0890).
- `design`: `ui-geometry` notes a `--density` with no effect under a one-line inset, and an unknown `--preset` exits 2 with a hint (T-0887, T-0888).

## [1.0.13] - 2026-11-25

Report: [docs/reports/2026-11-25-release-1-0-13.md](docs/reports/2026-11-25-release-1-0-13.md). Marketplace release: `design` 0.7.2; `sdlc` 1.1.0, `context` 0.8.0 and `dev-tools` 0.1.1 are unchanged. No tickets.

### Changed

- `design` 0.7.2: `design:massimo-vignelli` runs on `model: opus` like the other eleven designer agents, synced from its source.

## [1.0.12] - 2026-11-24

Report: [docs/reports/2026-11-24-release-1-0-12.md](docs/reports/2026-11-24-release-1-0-12.md). Marketplace release: `design` 0.7.1; `sdlc` 1.1.0, `context` 0.8.0 and `dev-tools` 0.1.1 are unchanged. No tickets.

### Added

- `design` 0.7.1: a twelfth designer agent, `design:massimo-vignelli`, Claude Code only.

## [1.0.11] - 2026-11-24

Report: [docs/reports/2026-11-24-release-1-0-11.md](docs/reports/2026-11-24-release-1-0-11.md). Marketplace release: `design` 0.7.0; `sdlc` 1.1.0, `context` 0.8.0 and `dev-tools` 0.1.1 are unchanged. One ticket (T-0882) and PR #104. Details are in [the design changelog](plugins/design/CHANGELOG.md).

### Added

- `design`: eleven designer agents, Claude Code only, called as `design:<name>` (`dieter-rams`, `ive-newson`, `jan-tschichold`, `john-maeda`, `karl-gerstner`, `le-corbusier`, `max-bill`, `muller-brockmann`, `muriel-cooper`, `naoto-fukasawa`, `wim-crouwel`) (T-0882).
- `design`: `ui-geometry` gives each length as a line a·n + b in the font size, with exact presets, `derive.mjs --lines`, `--whole` and `--emit css|json`, `fit.mjs --lines`, and the generated `references/lines.md` (#104).

### Changed

- `design` 0.7.0: the `ui-geometry` default preset is `affine`, no longer `ladder`. `derive.mjs` with no `--preset` answers in px; pass `--preset ladder` for the earlier output (#104).

## [1.0.10] - 2026-11-22

Report: [docs/reports/2026-11-22-release-1-0-10.md](docs/reports/2026-11-22-release-1-0-10.md). Marketplace release: `design` 0.6.0; `sdlc` 1.1.0, `context` 0.8.0 and `dev-tools` 0.1.1 are unchanged. No tickets: PR #103. Details are in [the design changelog](plugins/design/CHANGELOG.md).

### Changed

- `design` 0.6.0: `ui-explore-variants` is renamed `explore-variants` and synced from its source at `8ab4c62`. It explores any open question with several answers, with one recipe per subject in `references/` (UI, architecture, strategy, creative, review). Call `/explore-variants` instead of `/ui-explore-variants` (#103).

### Fixed

- `design`: the `explore-variants` "Send feedback" block stays visible on the current round of a page with earlier rounds (#103).

## [1.0.9] - 2026-11-20

Report: [docs/reports/2026-11-20-release-1-0-9.md](docs/reports/2026-11-20-release-1-0-9.md). Marketplace release: `sdlc` 1.1.0 and `design` 0.5.1; `context` 0.8.0 and `dev-tools` 0.1.1 are unchanged. 25 tickets (T-0857 to T-0881), 17 of them from GitHub issues #85 to #102. Design details are in [the design changelog](plugins/design/CHANGELOG.md).

### Added

- `sdlc`: lanes can claim the paths they will create or change, so two lanes never plan the same file unseen. `lanes.py claim <lane> <glob>... [--append]` records the claims in `<lanes root>/claims.json` (shared by every worktree, written under the `lanes.lock` flock) and exits 1 naming the owner when a glob meets another open lane's claim by git `:(top,glob)` pathspec rules, a file not yet created included; two `--append` claims (a shared append-only path such as a CHANGELOG) warn instead. `claim --release <lane> [<glob>...]` drops claims, `owners [--json]` lists them and drops those of a gone lane, `list --overlap` adds `claimed <lane> <glob>` lines, `status` shows each lane's claims, and closing a lane releases its claims. `ready` and `finish` refuse a path another lane owns (T-0874, #102).
- `sdlc`: `lanes.py claims check [--staged]` refuses, in a lane tree, a changed path (or with `--staged` a staged one) that another open lane owns, printing `owned by <lane>: <path> (<glob>)` with exit 1; an append claim prints `append: <path> also claimed by <lane>` and exits 0, and outside a lane it prints `not in a lane`. `lanes.py ready` and both `lanes.py finish` forms run it first and stop with nothing pinned, committed or merged. No hook is installed; to refuse commits too, add `exec python3 <plugin>/scripts/lanes.py claims check --staged` to `.git/hooks/pre-commit` (T-0875, #102).
- `sdlc`: `lanes.py status [--json]` shows every plugin lane in one read-only table: ahead and behind its into, whether it merges cleanly, uncommitted files, last commit and last file change, its gate_lock job, and `overlaps <lane>` when two lanes touch one path (T-0873, #101).
- `sdlc`: opt-in `.sdlc/config` line `risky_paths: <glob> [<glob>...]` turns on the Claude-only PreToolUse(Bash) hook `hooks/warn-risky-change.sh`: a `git commit` or `git merge <ref>` in a session with no role whose paths match a glob gets one `additionalContext` reminder per change to offer `/sdlc:verify`; it never blocks, and a role or `SDLC_HEADLESS=1` session is silent (T-0876, #98).
- `check.sh --changed [<base>]` runs only the check jobs that cover the changed and untracked files, picked by the new `scripts/check_select.py` from `check.sh`'s own job list and the scripts' import lines (T-0858).
- `sdlc`: every full and `--fast` `check.sh` run writes the run record `.sdlc/runtime/check-last.json` (head sha, a tree hash of the tracked, dirty and untracked files, each job's exit code and seconds), and `check.sh --rerun` reruns only the jobs that failed plus the ones `check_select.py` picks for the paths changed since that run, printing `rerun: <k> of <N> jobs; <m> passed earlier at <sha>` or `nothing to rerun`; it refuses with no record or a record whose commit is not an ancestor of `HEAD`. A release is green when the record has tier `full` and shows every job ok for the release tree (T-0861).
- `sdlc`: `messages.py findings [--receiver NAME]` lists cross-session findings as `<id>\t<where>\t<blocking>\t<state>\t<sender>`, state `open`, `fixed-in <sha>`, `wontfix` or `worked-around` from the receiver's reply. A finding is an ordinary message with topic `finding <id>` and a body that opens with `finding:`, `where:`, `repro:`, `worked-around:` and `blocking:` lines; a reply opens with `fixed-in: <sha>`, `wontfix: <reason>` or `worked-around: <how>`. No new kind, and the command never claims, moves or prints prose (T-0868, issue #96).

- `sdlc`: `lanes.py finish <lane> --no-ticket` never lands a conflict marker: a `<<<<<<< ` or `>>>>>>> ` line added by the staged lane change, or by any lane commit since into (a merge included), stops it with nothing committed or merged and names the path. New `.sdlc/config` lines: `lane_generated: <glob>...` with `lane_regenerate: <cmd>` resolve a merge conflict confined to generated paths by taking into's side and regenerating, and `lane_after_land: <cmd>` (repeatable) runs after the fast-forward in the tree holding into, a failure exiting 1 with the landing kept. A live lane opened `--into <branch>` now lands into that branch (T-0872) (#92).

### Changed

- `sdlc`: `gate_lock.py` derives its default compute capacity from the host, `max(6, min(CPUs // 2, RAM GB // 4))`, so a host with at most 13 CPUs or under 28 GB keeps 6 and 18 CPUs with 64 GB gets 9; a configured `compute_units` wins, then `SDLC_GATE_CAPACITY`, and `status` starts with `capacity: N (derived from <cpus> CPUs, <ram> GB)` or `(configured)`, and the capacity hint names how the value was set (T-0880) (#90).
- `sdlc`: `gate_lock.py run --expect <duration>` (`90s`, `3m`, `1h`) declares a job's run time, and one default need of compute room (3 units) is kept for jobs that expect at most 5 minutes (policy key `short_max_s`), so a short gate no longer waits behind hour-long ones: a job with no `--expect` counts as long and never takes that room, a short job may pass a long one that waits for the unreserved room, a capacity under two default needs reserves nothing, and `status` shows a `reserved:` row and each job's declared time, with `overran` past twice it (nothing is killed). Undeclared gates lose one default need of room on every host (one at a time instead of two on the floor capacity of 6), and `fanout.py` cheap gates pass `--expect 2m` (T-0881) (#94).
- `sdlc`: `gate_lock.py status` shows each admitted and queued job's `head` (the short commit it tests), `cwd` and owning `session` (also in `--json`), and ends a row `(behind <branch> by N)` when the job's commit is more than 20 commits behind its branch; entries from older plugin versions still render, and `status` stops nothing: the owner stops its own job (T-0865, issue #93).
- `sdlc`: `gate_lock.py run` ends its first waiting line, once per run, with `hint: capacity compute_units=<C> is full while load <x> is under <max_load>; an operator can raise it: gate_lock.py policy set compute_units=<N>` when the queue waits on capacity at a quiet load, and `status` ends with the same `hint:` row (`hint` in `--json`, only then); the wait timeout line ends `; command not run`; the docstring and `run-operations.md` show a function for batching named gated runs that zsh does not word-split (T-0864, issues #90, #99).
- `sdlc`: `onboard.py setup --init` in a new repo with no `.sdlc/config` now writes `work_root: docs/tickets`, so tickets live in `docs/tickets/` and the docs layout names the work home `tickets/` (T-0857). An existing `.sdlc/config` is never changed; a bare `tickets.py new` in a repo never onboarded still records `ticket_root: tickets`.
- `sdlc`: `specgate.py check` flags a `duplicate span` only when a criterion repeats inside one step; a later step may re-run an earlier step's check, in either order (T-0879) (#87).
- Builders, solos and verifiers run the check a criterion names, or `check.sh --changed $SDLC_BASE_SHA` in the sdlc repository, once after the change and again only after a fix; the full `check.sh` belongs to the land gate and a release, never to a role mid-ticket (T-0859).
- `sdlc`: the full `check.sh` runs the `fanout.py`, `dispatch.py` and `lanes.py` selftests as 4, 3 and 2 shard jobs (`selftest --shard i/n`), so its wall time is no longer set by one 600 s selftest. Each script names its cases; `shards.py` packs them by weight, every case in exactly one shard, and a plain `selftest` still runs every case. A new fast `shards-closure` job (`shards.py check`) fails when a shard job line is missing or a case is in no shard or in two (T-0860).

### Fixed

- `sdlc`: a session agent calling `lanes.py`, `tickets.py`, `steps.py` or `messages.py` from an older install folder in the plugin cache, beside a newer one, is refused with exit 2 and told to restart the session to load the newer version; the read-only subcommands `list`, `who`, `status`, `blockers` and `check` only warn, `SDLC_ALLOW_STALE_PLUGIN=1` runs with the warning, and a source checkout never refuses (T-0877) (#91).
- `sdlc`: closing an integration tree whose landed host agent worktree the harness still has locked prints `host-owned <path> landed in <b>; locked by the harness (<reason>), which releases it when its agent ends; once that agent has ended: git worktree unlock <path> && git worktree remove <path>` instead of a remove command that refuses; the docs name the harness as the lock's owner and no `lanes.py` command removes such a tree (T-0871) (#97).
- `sdlc`: live mode's lane flow works without a ticket: `lanes.py open live-<slug> --kind live [--into <branch>]` opens a ticket-free lane (`lane/<slug>`, locked by the session, no ticket line, claim ref or main commit) that `list --overlap` and `list --json` show and `who` does not count; `ready` on it pins `refs/sdlc/ready/<slug>` with no criteria test, `list --ready` shows it, and `finish <lane> --no-ticket` lands it. Kind live refuses `--ticket` and `--claim`; fanout and solo still need `--ticket`. `agents/live.md` names the new command (T-0870, issue #100).
- `dispatch.py prepare verifier` in a lane that merged its integration branch keeps that branch's other tickets out of the Base sha diff: the lane fork floor is taken against the lane record's `into` branch when it resolves, before the main checkout HEAD (T-0869, issue #86).
- `sdlc`: the `/sdlc:ask` ticket step treats a `not a ticket root` refusal from `tickets.py blockers` as `no tickets` and goes on with the rest of the sweep, instead of starting with an error in a repo that uses live mode without tickets; the root guard in `tickets.py` is unchanged (T-0866, issue #95).
- `sdlc`: `fanout.py land`'s close commit keeps a `skips.md` the lane committed tracked in the closed ticket folder, as `tickets.py close` does since T-0797; an untracked one still moves to the runtime records dir (T-0878, #85).
- `sdlc`: `steps.py split --supersede` folds the plan-review notes into each step before it rewrites links to the superseded step, so a folded `### Notes` line that cites the old step's report points at the `step-N.superseded-M` folder (T-0867, #88).
- `design` 0.5.1: `ui-frameworks` `scripts/tokens.mjs` and `scripts/panda.mjs` find `ui-colors`, `ui-geometry` and `ui-materials` inside the plugin's own `skills/` folder (T-0862); `AGENTS.md` names the Playwright scratch project for the two browser checks (T-0863).

## [1.0.8] - 2026-11-19

Report: [docs/reports/2026-11-19-release-1-0-8.md](docs/reports/2026-11-19-release-1-0-8.md). Marketplace release: `design` 0.5.0; `sdlc` 1.0.3, `context` 0.8.0 and `dev-tools` 0.1.1 are unchanged. 2 tickets (T-0855, T-0856). Details are in [the design changelog](plugins/design/CHANGELOG.md).

### Changed

- `design` 0.5.0: `ui-geometry`, `ui-frameworks`, `ui-explore-variants`, `ui-interaction-dev`, `ui-materials` and `ui-content` are synced from their sources (T-0855, T-0856). `ui-geometry` makes the ladder preset the default (30px controls at n = 14); `ui-frameworks` adds components; `ui-content` and `ui-explore-variants` gain their own checks.

## [1.0.7] - 2026-11-15

Report: [docs/reports/2026-11-15-release-1-0-7.md](docs/reports/2026-11-15-release-1-0-7.md). Marketplace release: `context` 0.8.0, `design` 0.4.0 and `dev-tools` 0.1.1 and `sdlc` 1.0.3. 9 tickets (T-0846 to T-0854). Details are in [the context changelog](plugins/context/CHANGELOG.md) and [the design changelog](plugins/design/CHANGELOG.md).

### Added

- `context` 0.8.0: `context-system`, one skill for vocabulary, domain modeling, manifests and profiles, entry files and routing, fresh-agent route review and controlled statements (T-0849, updated in T-0854).
- `design` 0.4.0: six skills, `ui-materials`, `ui-content`, `ui-interaction-dev`, `ui-frameworks`, `ui-explore-variants` and `ui-showcase-bento` (T-0853).

### Changed

- `design`: `hct-palettes` is renamed `ui-colors` (T-0848); `ui-geometry` and `ui-colors` are updated from their sources, and the built-in geometry preset `massimo` is now `standard` (T-0852); the `component-variants` select caret is styled (T-0846).
- `context`: `decision-questions`, `evaluation-system` and `classify-and-resolve` point at `context-system` for vocabulary and statement checks (T-0851, T-0854).
- `dev-tools` 0.1.1: `skill-report-card` no longer names removed design skills (T-0847).

### Fixed

- `sdlc` 1.0.3: the broken-link scan no longer reads a `[label]:` line followed by a table as a link definition (`rename_refs.py` `LINK` matches a definition on one line only).

### Removed

- `context`: `progressive-context`, `knowledge-modeling` and `context-routing-review` (T-0850), and `knowledge-organization-system` and `controlled-natural-language` (T-0851); `context-system` replaces all five.

## [1.0.6] - 2026-11-12

Report: [docs/reports/2026-11-12-release-1-0-6.md](docs/reports/2026-11-12-release-1-0-6.md). Marketplace release: `context` 0.7.0 and `design` 0.3.0; `sdlc` 1.0.2 and `dev-tools` 0.1.0 are unchanged. 10 tickets (T-0836 to T-0845). Details are in [the context changelog](plugins/context/CHANGELOG.md) and [the design changelog](plugins/design/CHANGELOG.md).

### Added

- `context` 0.7.0: `decision-questions` designs bounded questions for a decision model and acts on the answers only as far as evidence allows (T-0839).
- `design` 0.3.0: `ui-geometry` derives every UI length from a root font size and one unit, in four tiers, and fits an existing project to the nearest system (T-0841).

### Changed

- `context`: `knowledge-organization-system` concepts take `excludes` (T-0836); `controlled-natural-language` governs a decision-question doc type (T-0837); `evaluation-system` gold has provenance, calibration and target-pinned gates (T-0838); `classify-and-resolve` cascades take observed evidence and question sets (T-0840).
- `design`: `hct-palettes` gains a light/dark system generator, presets and its own check (T-0841). `component-variants`, `wireframe-review` and the `ui-kit-inspector` example own trimmed kits and take geometry from `ui-geometry` (T-0842 to T-0844).

### Removed

- `design`: the `base-ui` and `mathematical-design-system` skills (T-0845); `ui-geometry` and the skills' own trimmed kits replace them.

## [1.0.5] - 2026-11-01

Report: [docs/reports/2026-11-01-release-1-0-5.md](docs/reports/2026-11-01-release-1-0-5.md). Marketplace release: `context` 0.6.0; `sdlc` 1.0.2, `design` 0.2.0 and `dev-tools` 0.1.0 are unchanged. 5 tickets (T-0831 to T-0835).

### Added

- `context` 0.6.0: four skills built from the briefs in `docs/specs/new-skills/`. `knowledge-organization-system` keeps a corpus vocabulary consistent (T-0831). `controlled-natural-language` lints sentence patterns in high-stakes docs (T-0832). `evaluation-system` owns cases, graders, suites, runs and gates (T-0833). `classify-and-resolve` designs classify-and-dispatch workflows (T-0835). Each ships a validator, tests and `evals/trigger-activation.suite.yaml` (T-0834).

## [1.0.4] - 2026-10-31

Report: [docs/reports/2026-10-31-release-1-0-4.md](docs/reports/2026-10-31-release-1-0-4.md). Marketplace release: `context` 0.5.1; `sdlc` 1.0.2, `design` 0.2.0 and `dev-tools` 0.1.0 are unchanged. 1 ticket (T-0830).

### Changed

- `context` 0.5.1: `progressive-context` reads less. It starts from the task and its authoritative context, opens a reference only for an unresolved context mechanism, and treats evaluation, semantic handoff and the gap-analysis template as optional when local checks or formats suffice (T-0830).

Report: [docs/reports/2026-10-31-release-1-0-3.md](docs/reports/2026-10-31-release-1-0-3.md). Marketplace release: `context` 0.5.0; `sdlc` stays 1.0.2, `design` 0.2.0 and `dev-tools` 0.1.0 are unchanged. 2 tickets (T-0828, T-0829).

### Added

- `context` 0.5.0: the `knowledge-modeling` skill (T-0828).

### Changed

- `context` 0.5.0: `progressive-context` is the rewrite for designing context systems (traversal, tier model, review rubric, semantic handoff, evaluation, schemas, scripts and tests); the earlier capability-contract guide and six other references stay linked (T-0829). Details in `plugins/context/CHANGELOG.md`.

Report: [docs/reports/2026-10-30-release-1-0-2.md](docs/reports/2026-10-30-release-1-0-2.md). `sdlc` 1.0.2; `context`, `design` and `dev-tools` are unchanged. 1 ticket (T-0827).

### Changed

- The live session agent picks a branch and a checkout when it is alone in a repository: it works on `live/<slug>` when the repository lands through pull requests (main tracks a remote and `.sdlc/config` has no `lane_landing: local`) or the user asks, gives a second parallel task its own lane, and closes a merged branch or lane. Its gate rule now names `${CLAUDE_PLUGIN_ROOT}/scripts/gate_lock.py` (T-0827).

Report: [docs/reports/2026-10-30-release-1-0-1.md](docs/reports/2026-10-30-release-1-0-1.md). `sdlc` 1.0.1, `context` 0.4.0, `design` 0.2.0; `dev-tools` is unchanged. 4 tickets: a cross-harness plugin standard (T-0823) and three skill imports from the MacBook working copies (T-0824 to T-0826).

### Added

- A document standard for plugins that ship to both Claude Code and Codex: the card `docs/specs/doc-standards/plugins.md` and its registry row, enforced by `scripts/check-packaging.py`; `docs/references/plugin-compatibility.md` describes the four plugins as shipped (T-0823).
- `context` 0.4.0: delivery diagnostics in `context-fog-of-war` (T-0824; details in `plugins/context/CHANGELOG.md`).
- `design` 0.2.0: `base-ui` routes to the consuming project's UI kit first and adds a governed-project checkpoint (T-0825); `mathematical-design-system` adds a three-way choice of authority, a conflict and contract-gap rule, and scoped-route, installed-package and composition checks (T-0826). Maison-specific material from the working copies stays out.

### Changed

- `sdlc` 1.0.1: repository links point at `kimgranlund/nonoun-plugins`, and the maintainer agent is `nonoun-author`. No behavior change.

Report: [docs/reports/2026-10-30-release-1-0-0.md](docs/reports/2026-10-30-release-1-0-0.md). 10 tickets, T-0813 to T-0822: three session modes (factory, hybrid, live), the onboarding defaults that select them, and the rename to `sdlc` in marketplace `nonoun` in one clean break (T-0819). No aliases: the old names stop working.

### Added

- Session modes beside the factory: `sdlc:live` (the session edits live, no tickets or handoffs; sub-agents only for search, research, history and an offered independent check) and `sdlc:hybrid` (small asks live, large ones through ticketed lanes with one verifier) (T-0815, T-0820). Tests pin that the factory spawn gate stays silent in both and that role runs inside them stay guarded (T-0818).
- `onboard.py setup --init` declares the session agent in `.claude/settings.json` (`--local`: `settings.local.json`), keeping any agent a repository already set; `--mode factory|hybrid|live` picks it; `check` reports it (T-0813, T-0816).
- A new repository keeps its tickets in `.sdlc/tickets/`: the first `tickets.py new` or `onboard.py setup --init` writes `ticket_root: tickets`. Existing repositories are unchanged (T-0814).
- A `SessionEnd` hook appends one row per session to `.sdlc/runtime/sessions.jsonl` (mode, cost, commits, checks), and `fleet_collect.py` totals them by mode (T-0817).
- Live beside a factory: `lanes.py who` names an active factory session, `lanes.py list --overlap <path>` names open lanes touching a path, and `lanes.py finish --no-ticket` lands a ticketless live lane behind the land gate; the live and factory agents follow these steps (T-0821, T-0822).

### Changed

- The plugin `sdlc-lite` is now `sdlc` (folder `plugins/sdlc/`, agent and skill prefix `sdlc:`), version 1.0.0. The marketplace `sdlc-lite` is now `nonoun`: install `sdlc@nonoun`, `context@nonoun`, `design@nonoun` and `dev-tools@nonoun`.
- The session agent `conductor` is now `factory` (`sdlc:factory`) and `direct` is now `live` (`sdlc:live`); `hybrid` keeps its name (`sdlc:hybrid`). The Codex agents follow: `sdlc-factory-l1` and `sdlc-live-l1`.

### Upgrade

1. Claude Code: `/plugin uninstall sdlc-lite@sdlc-lite`, then `/plugin marketplace add <this repository>` (it registers as `nonoun`), then `/plugin install sdlc@nonoun`. Codex: remove the `sdlc-lite` marketplace and add this repository again as `nonoun`.
2. In each repository's `.claude/settings.json`, change `"agent": "sdlc-lite:conductor"` to `"agent": "sdlc:factory"` (`sdlc-lite:direct` to `sdlc:live`, `sdlc-lite:hybrid` to `sdlc:hybrid`), then start a fresh session.
3. Re-resolve helper script paths: the install folder moves from `~/.claude/plugins/cache/sdlc-lite/sdlc-lite/<version>` to `~/.claude/plugins/cache/nonoun/sdlc/<version>`, so a pinned scripts path or `SDLC_PLUGIN_CACHE` value must change.
4. Run `onboard.py setup --force` once per repository: the managed block markers are now `<!-- sdlc:managed:start ... -->`, and a block under the old marker is no longer recognized.
5. Codex: rerun `codex_roles.py install <project>` to replace the generated agents; a project that opted in with `--conductor` reruns it with `--factory` (`conductor-off` is now `factory-off`), since the old instruction block is no longer detected.
6. `fleet.json`: rename each repo's `conductor` key to `factory`. A blocked ticket's `owner: conductor` line now reads `owner: factory`.
7. State folders move with the name: `~/.local/state/sdlc/gate-lock`, `$TMPDIR/sdlc` and `~/.cache/sdlc` replace the `sdlc-lite` ones. A machine that still runs a 0.41 install beside 1.0.0 has two separate gate-lock queues until the old install is gone.

## [0.41.0] - 2026-10-29

Report: [docs/reports/2026-10-29-release-0-41-0.md](docs/reports/2026-10-29-release-0-41-0.md). 8 tickets filed from the [2026-10-29 fleet retro](docs/reports/2026-10-29-fleet-retro.md) and the [MacBook retro](docs/reports/2026-10-29-sdlc-retro-macbook-pro.md): 6 changes (T-0805, T-0808 to T-0812) and 2 closed as already fixed (T-0806, T-0807).

### Changed

- A script run from an older install folder in the plugin cache, while a newer version is installed, exits 2 after the version warning; `SDLC_ALLOW_STALE_PLUGIN=1` keeps the warning only, and a source checkout only warns. Covers `dispatch.py`, `fanout.py` and `solo_run.py` (T-0808).
- `tickets.py claim` (and `lanes.py open --claim`) refuses only on the claimed ticket's own problems; other tickets' problems print as warnings (T-0805).
- The diff-scoped verifier brief is off by default; `verifier_scope: diff` in `.sdlc/config` turns it on. Measured diff scope cost no less and took longer than full scope (T-0812).
- `dispatch.py advance` on an `already fixed` solo prints the close line with a reason and prepares no verifier (T-0810).

### Fixed

- `fleet_collect.py` counts an orphaned attempt exactly as `dispatch.py status` does, including a running attempt on a done or dropped ticket (T-0809).
- `dispatch.py status`, `recover` and `fleet_collect.py` report completed attempts that ran past their role's time budget, not only running ones (T-0811).

## [0.40.0] - 2026-10-28

Report: [docs/reports/2026-10-28-release-0-40-0.md](docs/reports/2026-10-28-release-0-40-0.md). 6 tickets from the speed work: a diff-scoped verifier brief (T-0799), one-command lanes (T-0800, T-0802, T-0804), a stricter verifier verdict (T-0803), and the [speed experiment](docs/reports/2026-10-28-speed-experiment.md) (T-0801).

### Added

- `dispatch.py prepare verifier` adds a `Scope: diff` line for a solo ticket at L1 or L2 whose criteria are all commands: the verifier runs the criteria, reads only the diff, confirms one failing-first claim, and answers `escalate: full` when the diff leaves the ticket's scope, which makes the next prepare give the full brief (T-0799).
- `lanes.py open --claim [--by]` claims and opens a lane in one call; `lanes.py finish --verifier-agent-id` and `--solo-agent-id` record those runs from their transcripts and prune them before landing (T-0800).
- `.sdlc/config` key `lane_landing: local` for a repository that lands lanes into main itself while main tracks an upstream: `open` then commits the claim and its branch and worktree record; without it a PR repository is unchanged (T-0804).

### Changed

- `lanes.py finish --backup` pushes in the background and logs to `<git common dir>/sdlc-backup.log` (T-0800); the next `finish` reports a failed push as `backup: previous push failed (exit N)` and exits nonzero (T-0802).
- The verifier contract: a criterion that passes on a build contradicting the handoff Goal is vacuous, and the verdict is `fail` with a `plan defect:` line, never `pass` with a `fix-now` note (T-0803).

## [0.39.0] - 2026-10-28

Report: [docs/reports/2026-10-28-release-0-39-0.md](docs/reports/2026-10-28-release-0-39-0.md). 5 tickets: fixes from the [2026-10-28 fleet retro](docs/reports/2026-10-28-fleet-retro.md) and GitHub #83 and #84 (T-0796 to T-0798), the last 0.37.0 follow-up (T-0788), and an inner-link check fix (T-0795).

### Changed

- `fleet_detect.py` rule `stall_attempts` also fires when interrupted attempts lost more than 120 minutes (`stall_lost_min`), and `dispatch.py status` and `recover` read a running attempt whose ticket is done or dropped as orphaned (T-0796).
- `dispatch.py advance` on a solo reruns the pre-verify review after a verifier fail only when `pre_verify_paths` content changed since the last passing review (T-0788).
- The `steps.py lint` refusal `cited path does not exist` names the `[creates: <path>]` marker and the `Outputs:` line as the fix (T-0798, #84).

### Fixed

- `tickets.py close` keeps a committed `skips.md` in the closed ticket folder instead of deleting it; an untracked one still moves to the records dir (T-0797, #83).
- `check.py` item 42 accepts a `../` link that resolves inside its skill folder and still rejects one that leaves it (T-0795).

## [0.38.0] - 2026-10-26

Report: [docs/reports/2026-10-26-release-0-38-0.md](docs/reports/2026-10-26-release-0-38-0.md). 6 tickets: the repository now ships four peer plugins (T-0789 to T-0793) and one dispatch gate fix (T-0794). SDLC Lite behavior changes only in the gate fix.

### Added

- Two new peer plugins in the same marketplace: `design` 0.1.0 with 8 UI, geometry, palette and design review skills (T-0791), and `dev-tools` 0.1.0 with 7 machine, repo and harness care skills (T-0792). The repository charter names four plugins (T-0789).
- The `context` plugin 0.3.0 adds `context-fog-of-war`, `context-routing-review`, `generative-systems`, `system-atlas` and `icm-architect` (T-0790); see [plugins/context/CHANGELOG.md](plugins/context/CHANGELOG.md).

### Changed

- The `progressive-context` plugin is renamed `context` (install id `context@sdlc-lite`) and lives in `plugins/context/`; its skill keeps the name `progressive-context` (T-0793).
- `scripts/check-packaging.py` checks all four plugins in both catalogs, and the links and names in the context, design and dev-tools skills (T-0790 to T-0793).

### Fixed

- `dispatch.py prepare` no longer refuses a lane whose own commits since its base renamed or deleted a guidance file the handoff names; a lane that merely lacks the file still refuses (T-0794).

## [0.37.0] - 2026-10-25

Report: [docs/reports/2026-10-25-release-0-37-0.md](docs/reports/2026-10-25-release-0-37-0.md). 4 tickets: a pre-verify review role (T-0732, #61), `dispatch.py wait` (T-0733, #63), and the two owner-tree follow-ups 0.36.0 left open (T-0786, T-0787, #80).

### Added

- Opt-in pre-verify review: `.sdlc/config` lines `pre_verify_role: <role> L<n>` and `pre_verify_paths: <glob>...` make `steps.py next` print `review L<n>` before `verify` when a build touches a glob, and `dispatch.py advance` prepares that review for a step build or an L2 or L3 solo; a `changes-required` review sends the step back with its findings (T-0732, #61).
- `dispatch.py wait [--timeout S] <dispatch.json>` blocks until a role's result lands or its attempt leaves running; the conductor starts it in the background after an interactive spawn (T-0733, #63).

### Changed

- `steps.py lane` run from the main checkout on a lane's ticket writes `skips.md` in the lane's tree, through one `steps.skips_path` helper and a `skips` row in the Owner trees table, so main stays clean and the next land does not refuse (T-0787, #80).
- `record` and `advance` copy a solo's dispatch record into the tree that owns the solo's other records, and `steps.py` picks the newest solo record by its `runs.jsonl` row instead of file time (T-0786).

## [0.36.0] - 2026-10-25

Report: [docs/reports/2026-10-25-release-0-36-0.md](docs/reports/2026-10-25-release-0-36-0.md). 38 tickets: one rule for which checkout owns each record (T-0749 to T-0752, T-0755), the run.sh-era assumption audit and the vacuous base-sha pass (T-0735, T-0753, T-0754), Claude Code sub-agent lanes found by four live rehearsals (T-0756 to T-0764, T-0775 to T-0779, T-0783 to T-0785), GitHub issues #73 to #82 (T-0765 to T-0774), and follow-ups (T-0780 to T-0782).

### Changed

- One owner-tree rule: `wtroot.owner_tree` and the Owner trees table in `docs/references/sdlc-internals.md` say which checkout owns each kind of record; `dispatch.py`, `fanout.py`, `lanes.py` and `steps.py` read and write through it, so a writer and its reader no longer pick different checkouts (T-0749 to T-0752, T-0755, T-0763, T-0769; #46, #47, #49, #55, #57, #58, #59, #77).
- Roles launched by `dispatch.py prepare` get the base sha as an export step in every brief, and `steps.py lint` refuses a criterion that reads `$SDLC_BASE_SHA` without a top-level guard, so such a criterion can no longer pass with the variable unset (T-0735, T-0753, T-0754).
- Sub-agent (host worktree) lanes: `prep` refuses a base the remote default branch lacks and the solo brief asks for no git; the verifier diffs against the host cut point; the printed land command works as is; one report path; a blocked solo stops; settle keeps no removed host lane open and prints the push and `git branch -d` lines; host records are rebound to `agent-<id>` at record/advance; a criterion the sandbox blocks is reported `not run (host sandbox)` and gets a verifier at any level; `steps.py next` and `dispatch.py status` from main read the lane's records (T-0756 to T-0763, T-0776 to T-0779, T-0783 to T-0785).
- Landing a lane merges its `runs.jsonl` rows instead of overwriting main's (T-0775).
- GitHub #73 to #82: `amend`/`swap` can retag a red-at-base criterion to `(guard)` after running it at base (T-0765); an inherited red from an earlier lane step reads `lane red` (T-0766); `close` keeps no absolute path outside the repo (T-0767); a land `red:` line names the gate log and failing line (T-0768); land reads the ticket status where it closed it (T-0769); `settle` exits 0 when it advanced main with lanes still open (T-0770); the board renders a done ticket as closed (T-0771); land commits regenerated bookkeeping instead of refusing (T-0772); lane commits never add a `node_modules` symlink (T-0773); `dispatch.py record` never blocks on stdin (T-0774).
- The sweep lists only this repo's unmarked folders (T-0764); the `block-disk-scan` hook ignores heredoc bodies (T-0782); the fanout skill has room again (T-0780).

## [0.35.0] - 2026-10-22

Report: [docs/reports/2026-10-22-release-0-35-0.md](docs/reports/2026-10-22-release-0-35-0.md). Addresses GitHub issues #68 to #72 (T-0740 to T-0746) and follow-ups T-0747 and T-0748.

### Changed

- Solo lanes in Claude Code host worktrees (`isolation: worktree`) no longer run git or write outside their worktree: the brief has the solo leave its change uncommitted and write its report inside the worktree, `fanout.py land` commits a dirty host lane as `<id>: <title>`, and `dispatch.py record` copies the report from the agent worktree. The refusals were Claude Code's own sandbox, not a plugin hook (T-0740, #68).
- `fanout.py prep` ends with one `no lane: <ticket> (<reason>)` line per ticket a cap leaves out (T-0741, #69).
- A light merge in a Node repo runs the full set's install-only gates first when the gate worktree has no `node_modules`; `prep` warns when a light gate runs an npm script and no install-only gate runs first (T-0742, #70).
- A clean host-owned agent worktree whose branch is merged into the integration branch no longer holds the integration tree open; settle prints the `git worktree remove` line for it (T-0743, #71).
- `fanout.py prep` writes a full solo dispatch file, so `dispatch.py advance` and `record` accept it and L1 solo lanes get a cost row (T-0744, #72); for an L2 or L3 prep solo, advance prepares the verifier on the lane worktree it resolves at advance time (including `agent-<id>`), with the level from main's handoff (T-0747).
- `dispatch.py prepare verifier` prints no `nothing recorded for this step` line when a lane record (fanout, lanes.py or host) names the lane start (T-0745, #72), and after a lane merges main its default base is the merge point with main, never HEAD or the merge commit (T-0748).
- `dispatch.py prune` notes that a `No task found` failure from TaskStop is safe to ignore for a solo that already finished as a background agent (T-0746, #72).

## [0.34.0] - 2026-10-22

Report: [docs/reports/2026-10-22-release-0-34-0.md](docs/reports/2026-10-22-release-0-34-0.md). Addresses GitHub issues #49 to #67 (bugs; #61 and #63 are filed as proposed features T-0732 and T-0733): T-0717 to T-0731 and follow-ups T-0736 to T-0739.

### Added

- `gate_lock.py status` (and a waiting `run`) shows how long the queue has waited on the load cap and the top 3 non-gate CPU consumers; `status --json` carries `stall`. The report fails open (T-0731, #67).

### Changed

- `dispatch.py prepare` reads a `base:` line and `base-sha` from the lane's own copy of the handoff and records, and a named base wins over the ready snapshot's `Lane-Base:` (T-0717, #49).
- `dispatch.py advance` prepares a reverify at the failing verifier's level (T-0718, #52).
- `dispatch.py record --no-result` closes a stalled solo as failed and clears its live marker (T-0719, #54).
- `fanout.py land` finds a verifier result that `prepare --tree` recorded in the main checkout (T-0720, #55).
- `fanout.py land` closes a second lane ticket whose commits an earlier merge carried, only when a carried commit names the ticket (T-0721, T-0737, #56).
- `fanout.py land` reads `merge_gate` and `light_scope` from the integration tree it merges into (T-0722, #58).
- Merges drop a lane's stale open copy of a ticket closed on the target when it adds nothing a committed version lacks, and refuse naming the files otherwise (T-0723, T-0738, T-0739, #59).
- `lanes.py open` excludes `.claude/settings.local.json` in the lane (T-0724, #60) and takes the merge lock before committing to an integration branch (T-0725, #65).
- `steps.py split --only` runs guard and red spans with a fresh `SDLC_TMP_WORKTREES` (T-0726, #50) and reports missing dependencies as an environment error (exit 2) instead of a plan defect, only when the tree declares dependencies or workspaces it has not installed (T-0727, T-0736, #51).
- The planner reruns every new-behavior criterion at base as its last action (T-0728, #62); the builder records its red run before editing, a declared `tests:` file excepted (T-0729, #64).
- `traces.py detect` skips evidence logs, fanout lane branches and worktrees marked `.sdlc-keep`; land writes sub-agent lanes as regular lanes in report.md (T-0730, #53, #66).

## [0.33.0] - 2026-10-22

Report: [docs/reports/2026-10-22-release-0-33-0.md](docs/reports/2026-10-22-release-0-33-0.md). From CPU diagnostics on a second fleet machine (T-0716).

### Added

- `gate_lock.py run` samples the total RSS of the gate's process tree every 2 s and stops a tree over `max_rss_mb` (SIGTERM, then SIGKILL; descendants that left the group are killed before the drain), releases the grant, prints `gate_lock: stopped <name>: process tree RSS <x> MB over max_rss_mb <N>` and exits 137. `max_rss_mb` defaults to 25% of physical RAM; `policy set max_rss_mb=0` turns it off (T-0716).

## [0.32.0] - 2026-10-22

Report: [docs/reports/2026-10-22-release-0-32-0.md](docs/reports/2026-10-22-release-0-32-0.md). Addresses GitHub issues #46, #47 and #48 (T-0713 to T-0715).

### Added

- `dispatch.py record --update <dispatch>` re-records a completed attempt after a review-fix resume: it restores the report header, validates the report, and for a builder moves end-sha so the verifier's Diff range covers the fix; it adds no runs.jsonl line. `advance` and the conductor's review relay name it (T-0714, #47).

### Changed

- A lane close clears the ticket's `branch:`/`worktree:` record in the integration tree first and leaves main untouched when the integration branch carries the clear, so `git merge --ff-only` of the integration branch no longer refuses; a clear that must land in main when the target is not main is committed there (T-0713, #46).
- `steps.py review` prints repo-relative `reason:` and `read:` paths, and every line `steps.py` appends under `## Plan review` strips the repo prefix; `/chain` says to write the replan result path repo-relative (T-0715, #48).

## [0.31.0] - 2026-10-22

Report: [docs/reports/2026-10-22-release-0-31-0.md](docs/reports/2026-10-22-release-0-31-0.md). Fixes found in an agent-ui planner run and by verifiers: T-0706 to T-0712.

### Changed

- `block-role-write.sh` lets a read-only role Write under this repo's scratch root, the parent of the brief's `Scratch files ... only under` dir, compared as real paths; Edit, NotebookEdit and every other Write stay blocked, and the hook fails closed without `python3` or `wtroot.py` (T-0706).
- Prepared briefs say to write each worktree and rm path literally under the brief's prefix, never through `$T`, `$S` or `$SDLC_TMP_WORKTREES` (T-0707).
- `block-role-rm.sh` and `block-stray-worktree.sh` map `$SDLC_TMP_WORKTREES` to the prefix only when the variable is set in the hook's environment; unset, the path is refused, since the shell would run it at `/` (T-0708).
- Builder, verifier, planner and plan-reviewer definitions show `"<throwaway prefix>/base"` instead of the variable form (T-0709).
- `run.sh` prompts, Claude and Codex, name the throwaway prefix as a literal path (T-0711).
- Briefs and the builder definition say the runner removes the throwaway prefix and scratch dir after the run, so roles no longer `rm -rf` them (T-0712).
- The gate_lock `case_rr` load-cap cases now fail when the cap check is removed; three docs corrected (T-0710).

## [0.30.0] - 2026-10-22

Report: [docs/reports/2026-10-22-release-0-30-0.md](docs/reports/2026-10-22-release-0-30-0.md). Addresses GitHub issue #44 (machine-wide concurrency): T-0697 to T-0703, plus follow-ups T-0704 and T-0705.

### Added

- `fanout.py prep` warns when a `--gate` runs `node --test`, `vitest`, `playwright` or `jest` with no worker cap; `skills/fanout/references/land.md` lists each runner's flag for `$SDLC_GATE_WORKERS` (T-0699).
- `fanout.py prep` prints the live gate-lock holders from other repos and, when the load is over `max_load`, opens 1 lane with `prep: load <x> over <max>: opening 1 of <n> lanes`; `prep --force` opens every lane (T-0700).
- `dispatch.py status` flags `report-unrecorded` for a report newer than its unrecorded attempt, including interrupted and limit-stopped ones; the resume message tells the agent to `SendMessage` "main" when done (T-0703).
- Every brief carries a search-scope line: search only inside Tree and the Artifacts dir (T-0702).

### Changed

- `gate_lock.py` caps admission at `0.8 x` the CPU count when `policy.json` sets no `max_load`; `max_load=0` turns it off. The cap applies only while a grant is held, so outside load never starves the queue (T-0697).
- Builder, solo and verifier run full test suites, browser tests and `check.sh` through `gate_lock.py run --need compute_units=N --nice` (T-0698).
- `settle --forward --gate` runs its gates at the integration tip when main is already in the integration branch, unless the ledger already holds a pass there (T-0701).
- Role hooks resolve a named teammate's role from its real agent type (`customAgentType` in the sub-agent meta file), falling back to the spawn name; before this, every role hook skipped named teammates (T-0702, T-0704).
- `block-disk-scan` also blocks `mdfind` with no `-onlyin` below the blocked roots (T-0702).
- `report-written-unrecorded` is merged into `report-unrecorded`; `status` prints one token (T-0705).

## [0.29.0] - 2026-10-21

Report: [docs/reports/2026-10-21-release-0-29-0.md](docs/reports/2026-10-21-release-0-29-0.md). Addresses GitHub issues #32 to #43 and the reopened #10, #11 and #22, from the ui-kit 0.27 vs 0.28 measurement.

### Added

- `steps.py routes [<path>...]` prints the resolved repo skill routes; `onboard.py check` warns when an AGENTS.md names `.agents/skills/*/SKILL.md` but resolves no route (T-0677, #11).
- `fanout.py settle <integration> --catch-up` merges main into an integration branch, regenerating the roadmap, router and notes files, and stops (T-0681, #34).
- `.sdlc/config` `merge_union: <globs>` and `merge_union_gate: <cmd>`: land union-merges those paths and runs the gate before committing the merge (T-0683, #38).
- `dispatch.py settle-held <verifier result> --by conductor --evidence <path>` settles a `deferred: conductor` held criterion, which steps, close and land then read as pass; a result with any unparsed criteria line never reads as settled (T-0684, T-0696, #35).
- `fanout.py queue` prints the land holding `merge.lock` and the lands waiting on it (T-0687, #37).
- `--tickets T-1,T-2` on `lanes.py open` and `tickets.py claim` (T-0691, #43).
- `lanes.py ready --notify-cmd <cmd>` runs a command when a ready is pinned (T-0694, #39).
- Briefs carry `Ports: SDLC_LANE_PORT=<n>` when the lane holds a port (T-0693, #41).

### Changed

- Skill routing reads markdown links to a SKILL.md and cued prose lines in a nested AGENTS.md, so repos that route skills that way get `Read first:` lint and the `Repo skills for this step:` brief line (T-0676, #11).
- `prepare` stamps `plugin_version` on the dispatch and attempt; `record` accepts a result prepared under another version that fails the current format as `legacy-format`, instead of failing a pass (T-0678, #33).
- `dispatch.py`, `solo_run.py` and `fanout.py` print one stderr line when a newer plugin version is in the cache; `conductor.md` says to re-resolve the scripts path after `/reload-plugins` (T-0679, #33).
- `lanes.py open --into <integration>` records the claim and lane in the integration tree, not on main, and `lanes.py close` clears it there (T-0680, T-0695, #34).
- Solo briefs from `solo_run.py` and `fanout.py prep` carry `Report file:` and a one-line pointer, and `record` reads the solo report file (T-0682, #10).
- `record --agent-id` ignores stdin under 40 characters with no heading when the transcript holds a complete result (T-0685, #36).
- `record` prints a repo-relative `- Review record:` line for ui-designer reviews; `steps.py lint` warns on an absolute home path in a criterion (T-0686, #22).
- `dispatch.py advance` also handles solo, ticket verifier and review completions (T-0688, #32).
- `fanout.py prep` and `land` reuse an integration branch checked out in another worktree (T-0689, #42).
- `dispatch.py status` lists `step-*/` attempts and says where to look when it finds none (T-0690, #40).
- `lane_setup:` runs every config line in order and prints `setup: ok` or the failing command (T-0692, #41).
- `lanes.py ready` prints the missing-mailbox warning once per session (T-0694, #39).

## [0.28.1] - 2026-10-20

Report: [docs/reports/2026-10-20-release-0-28-1.md](docs/reports/2026-10-20-release-0-28-1.md).

### Fixed

- `tickets.py close` no longer drops a follow-up as a duplicate because it starts with the same file path as a filed ticket: the slug key skips leading path-like words, and a same-title follow-up is still a duplicate (T-0675, reported by agent-ui).

## [0.28.0] - 2026-10-20

Report: [docs/reports/2026-10-20-release-0-28-0.md](docs/reports/2026-10-20-release-0-28-0.md). All 23 open GitHub issues (#9 to #31, a context-routing audit of a ui-kit-neue session) are addressed.

### Added

- `dispatch.py advance`: record, prune, `steps.py next` and the next `prepare` in one call per role completion; it prints the TaskStop id and the next Agent JSON (T-0645, #9).
- Every role writes its result to the `Report file:` its brief names and ends with one line `<role> <status> <path>`; `record` reads the file (T-0646, #10).
- Plan steps carry routed repo skills under `### Read first`, and `steps.py lint` refuses a step that edits a routed path without its skill; a list item routes only with a cue such as `->`, read, use or follow (T-0647, T-0672, #11).
- `prepare` adds `Repo skills for this step:` to builder and solo briefs from the repo's skill routing (T-0648, #11).
- ui-designer review writes `## Verdict pass | pass-with-notes | changes-required`, marks each finding blocking or advisory with `Rule: <skill>#<section>` or `Rule: gap`, and lists `## Guidance gaps`; `results.py` refuses a pass beside a blocking finding (T-0649, #12).
- `traces` finding `guidance-gap`: a proposed rule recurring in 3 or more tickets, offered by `/review-traces` as a chore ticket (T-0650, #12).
- `tickets.py close --lessons TEXT` writes `- Lessons:` lines; the roadmap lists unrouted `decide:` and `source-fix:` NOTES.md items under `## Open follow-ups`, and `check` counts them (T-0652, T-0653, #13).
- `fanout.py sync <lane>` merges the integration branch into a running lane, takes generated and hash-bound files from it, and `--paths` copies guidance only (T-0654, #14).
- `prepare` warns when a lane's AGENTS.md or CLAUDE.md differs from main, and refuses (exit 5) a named guidance path present on main or the integration branch but missing in the lane (T-0655, T-0674, #15).
- `steps.py review` runs each `(red)` criterion at the base commit and reports one already green as a plan defect (T-0657, #17).
- A verifier brief carries `Diff range: <base>..<end>` from the `end-sha` that `record` writes after a build (T-0661, #21).
- A write-once `designs/` docs home for grill output with `supersedes:`; docs_check D-15 flags a missing superseded file (T-0664, #24).

### Changed

- A `--reason` close files follow-ups like a verified close, and refuses a reason that names a different lane from the recorded one (T-0651, T-0670, #13, #30).
- `settle --forward` refuses while a role runs against the integration branch; `--force` skips the check (T-0656, #16).
- `redck` ignores the ticket folder under the work root when judging the tree dirty (T-0658, #18).
- Every SKILL.md stays under 18,000 characters, with detail moved word for word into `references/`; `check-packaging.py` fails a larger one (T-0659, #19).
- Plan lint flags an every, all or each criterion with no command, and `git stash` or `--autostash` in Do text; the verifier answers a quantified criterion as k of N (T-0660, T-0666, #20, #26).
- NOTES.md, the Outcome and the gate ledger hold repo- or lane-relative paths; `check` warns on an absolute machine path in a tracked record (T-0662, #22).
- Conductor guidance and every skill say `record --agent-id <id>` finds the transcript, with nothing on stdin; `check.py` item 41 now forbids `--transcript` in skill record calls (T-0667, T-0673, #27).
- The ui-designer reads a repo skill's SKILL.md first and opens a reference only when its cue matches (T-0668, #28).
- Solo dispatch records go to the records dir; close moves leftover untracked files out of the ticket folder, and `check` warns on an undotted folder with no handoff (T-0669, #29).
- Onboard's AGENTS.md block says `.sdlc/` holds tickets and their task plans, plan docs under review go to `docs/planning/`, and `docs/work/AGENTS.md` shows the stage counts; `docs/AGENTS.md` links a frozen home's router only when it exists (T-0663, T-0671, #23, #31).
- Each generated level-variant agent carries a one-line description, `<role> at level <Ln>: <model> <effort>. Same role as the <role> agent.`; the longest drops from 408 to 81 characters (T-0665, #25).

### Removed

- The `plan-goal`, `plan-campaign`, `plan-doc` and `plan-fanout` redirect stubs and `check.py` item 58; run `/sdlc-lite:plan <kind>` (T-0665, #25).

## [0.27.0] - 2026-10-19

Report: [docs/reports/2026-10-19-release-0-27-0.md](docs/reports/2026-10-19-release-0-27-0.md).

### Added

- `tickets.py inventory [--into BRANCH]... [--days N] [--json]`: a read-only row per open or recently closed ticket and branch with its landed state (`ancestor`, `pr merged`, `patch`, `content`, `not landed`, `cannot decide`) and its newest verifier verdict. `lanes.patch_landed` holds the `git cherry` test that `orphans` and `inventory` share; `lanes.landed` checks it only when called with `patch=True` (T-0644, design T-0584).
- `traces` finding `idle-wakes`: conductor turns fired by a loop or cron that changed nothing; `traces.py ingest --conductor-transcript` feeds it (T-0643).

### Changed

- `plan_check.py loop` fails a fixed-interval status loop with `status-polls-running-work`. `plan-loop` no longer offers status loops, and `run-plan` names the interval-free driver turn: run `plan_done.py`, dispatch the first open item in the background, end the turn (T-0643, design T-0583).

### Fixed

- `--rewrite-refs` on `close`, `archive`, `number` and `migrate-layout` leaves files under the `docs/layout.md` Frozen paths (and `rewrite_skip:` globs in `.sdlc/config`) unchanged and lists each as `kept frozen:`. The `onboard.py` refusal for a malformed Frozen paths list names the one-backticked-glob-per-line form (T-0577).

## [0.26.0] - 2026-10-19

Report: [docs/reports/2026-10-19-release-0-26-0.md](docs/reports/2026-10-19-release-0-26-0.md).

### Added

- `.sdlc/by-hand.md`, generated by `tickets.py roadmap` beside the router: how to create, claim, release and close a ticket with git and a POSIX shell when the plugin is not installed, plus the rules the plugin's hooks enforce. The router links it in one line; a close by hand writes `verdict: closed by hand (unverified)` and `tickets.py check` warns on each one (T-0641).

### Fixed

- The onboard-generated "Adding a document" steps in `docs/AGENTS.md` name the numbered form and how to reserve a number (`docs_check.py next`, or by hand with a create-only `refs/sdlc/doc-ids/` ref), and say to add the index link outside the managed block (T-0642).

## [0.25.1] - 2026-10-19

Report: [docs/reports/2026-10-19-release-0-25-1.md](docs/reports/2026-10-19-release-0-25-1.md).

### Fixed

- `/sdlc-lite:onboard` outside a Git work tree asks one question (run `git init` here, use another folder, or stop) instead of ending with advice; it runs `git init` only on that choice and then continues with `--init` (T-0640).

## [0.25.0] - 2026-10-19

Report: [docs/reports/2026-10-19-release-0-25-0.md](docs/reports/2026-10-19-release-0-25-0.md).

### Added

- Opt-in work root: one `.sdlc/config` line, `work_root: docs/work`, moves tracked work records (tickets, closed tickets, `ROADMAP.md`, `NOTES.md`, evals, proposals, `fleet.json`) into `docs/work/`, while `.sdlc/` keeps config, `runtime/`, `messages/` and the generated router. With no line every path is unchanged (T-0618, T-0621 to T-0634, T-0637).
- `scripts/roots.py`, the one resolver for every root path, replacing five separate `.sdlc` walkers (T-0621).
- `tickets.py migrate-work-root --to docs/work [--rewrite-refs] [--dry-run]` moves a flat, nested or topics `.sdlc` into one `docs/work` shape; closed tickets move unchanged (T-0635). This repository now runs on it (T-0636).
- `work/` is a first-class docs home in the onboard layout (T-0634).
- Docs naming: each folder's index is the onboard-generated `## Contents` list in its `AGENTS.md`; a Kinds row can declare a numbered form for new files, with `docs_check.py next <folder>` reserving numbers through a git ref; UPPERCASE names only for ecosystem files and declared singletons; `## Levels`, `## Grandfathered` and `## Caps` sections in `docs/layout.md` (T-0620).
- `docs_check` D-13 (a document not listed in its folder's `AGENTS.md`) and D-14 (more than 12 documents directly in a folder), as warnings by default (T-0619).

### Fixed

- `steps.py lint` refuses a criterion that runs a git command the verifier may not run (`stash`, `checkout`, `reset`, `restore`, `commit`); `planner.md` names them (T-0617).
- `results.py` and `plan_check.py` selftests no longer depend on the live repository layout (T-0638).
- `lanes.py close` carries lane records into the main checkout under a work root (T-0639).

## [0.24.5] - 2026-10-18

Report: [docs/reports/2026-10-18-release-0-24-5.md](docs/reports/2026-10-18-release-0-24-5.md).

### Fixed

- The `traces` detector `wrong-resume-order` stays quiet when a completed planner run lies between a blocked step and a later build, and reports once per blocked step instead of once per step pair; on ui-kit-maison its live rows fell from 120 to 15 (T-0614).
- The `traces` detector `replan-loop` counts only completed planner attempts, so cancelled launches are no longer reported as replans (T-0615).

## [0.24.4] - 2026-10-17

Report: [docs/reports/2026-10-17-release-0-24-4.md](docs/reports/2026-10-17-release-0-24-4.md).

### Fixed

- `messages.py send` with an absolute `--root` writes the mailbox entry files exactly as a relative root does, so a peer's reply no longer rewrites the receiving repo's tracked `.sdlc/messages/*AGENTS.md` with absolute paths (T-0612).
- `steps.py lint` and `plan_check.py` no longer report "reads this step's own verifier result" for a verifier file at an absolute path in another repository (T-0613).
- `solo_run.py run --worktree` without `--cwd` records the session checkout's base (T-0587).
- The `gate_lock.py` selftest status checks run again; they compared a label to the real value and passed vacuously (T-0603).

### Changed

- `builder.md` no longer says a second `redck` record is only a base control, stale since T-0473 (T-0605).

## [0.24.3] - 2026-10-17

Report: [docs/reports/2026-10-17-release-0-24-3.md](docs/reports/2026-10-17-release-0-24-3.md).

### Changed

- `roadmap.md` lists only open tickets and ends with one `Closed: <n> done, <m> dropped` line, so it stays small and rarely conflicts on merge (T-0572).
- `close --reason` writes the `## Skipped` lines a lane needs instead of refusing (T-0581).

### Added

- `tickets.py close <slug> --preflight`: read-only, prints `ready` or one line per item close will demand. Closes take a lock (`.sdlc/runtime/close.lock`) and run one at a time (T-0581).
- The plan reviewer replays each criterion's check on current main; a `criterion-only` finding is applied as a logged amend at split and does not spend the replan. The design-replan cap is unchanged (T-0582).

### Maintenance

- This repo's closed ticket folders keep only `handoff.md` (and the newest verifier result where no `## Outcome` exists); 4638 run-record files left the tree, still at `51cbf1ba` (T-0571). The tests-gate pilot ended.

## [0.24.2] - 2026-10-15

Report: [docs/reports/2026-10-15-release-0-24-2.md](docs/reports/2026-10-15-release-0-24-2.md).

### Fixed

- `lanes.py open` makes no commit on a main that tracks an upstream, so PR repos keep local main fast-forwardable to origin; with no upstream it commits the record as before (T-0609).
- `lanes.py ready` warns and exits 0 when no conductor mailbox is registered and the ref is pinned (T-0610).

### Added

- `lanes.py ready` pins the lane's review state as `refs/sdlc/ready/<id>` (uncommitted work becomes a snapshot commit; stash and index untouched), unlocks the lane and messages the conductor; `list --ready` shows each pin and marks it stale once the lane moves. `dispatch.py prepare verifier` adds `Review sha:` and warns when the tree moved (T-0590).
- The multi-host rule for Claude Code, Codex and Pi in one repo lives in the plugin `AGENTS.md` Lanes section; `conductor.md` and the onboarding block link to it. Prepared verifier briefs now carry the run rules (uncommitted build, foreground only, no full check.sh, no git stash) (T-0591).
- A live two-host rehearsal (Claude Code and Codex) passed: one claim winner, both tickets done ([report](docs/reports/2026-10-15-two-host-rehearsal.md), T-0592).

## [0.24.1] - 2026-10-15

Report: [docs/reports/2026-10-15-release-0-24-1.md](docs/reports/2026-10-15-release-0-24-1.md).

### Fixed

- `onboard.py setup` only refreshes managed blocks a repo already has; creating a root block, `docs/` entry stubs or `docs/layout.md` needs `--init` (T-0608).
- The root `AGENTS.md` block states the repo's real lane root (`wtroot.py root`, so `<bare parent>/lanes/` in a bare clone), its ticket root, and says SDLC Lite is not set up when there is no `.sdlc/`; the mailbox line is advice (T-0607).
- Topic-layout repos: `tidy` uses the same allowed names as `check`, still honours `top_level_allow:`, and the router names `work/archive/` (T-0586).
- `dispatch.py prune` queues the agent's real spawn name, lists only this session's entries, and `--forget-stale` drops the rest (T-0601).
- `check.py` anchors the spec-gate order check on the `specgate.py check` command, not the header comment (T-0602).
- `close --ticket N` reserves the follow-up's id ref (T-0606).

### Added

- Claims and new ticket ids are reserved as git refs (`refs/sdlc/claims/<id>`, `refs/sdlc/ids/<id>`), so two hosts or worktrees cannot take the same ticket or id; `check` warns when front matter and refs disagree (T-0588).
- `lanes.py open` locks the lane with its owner; `list` shows it `running (<owner> <ticket>)`, sweeps keep it, and close unlocks it (T-0589).

## [0.24.0] - 2026-10-15

Report: [docs/reports/2026-10-15-release-0-24-0.md](docs/reports/2026-10-15-release-0-24-0.md).

### Changed

- Worktrees move out of the repo to the sibling `<main checkout parent>/<repo>.worktrees/` on Claude Code and Codex alike (`wtroot.py root`); `.claude/worktrees/` and `.worktrees/` are read as legacy for one release, and `scripts/migrate-worktrees.sh` (dry run, then `--apply`) moves them, judging landed against the default branch and rewriting each moved ticket's `worktree:` line (T-0563, T-0569, T-0575). `migrate-0.23.sh` now calls it.
- Root `AGENTS.md` and the onboarding block name the worktree root and say that under Codex every lane step needs full access, not `workspace-write` (T-0564, T-0570).
- `lanes.py open` commits the ticket's `branch:` and `worktree:` record in main and never sweeps in a path that was already dirty (T-0599), and installs the Codex agents in a new lane when the main checkout has them (T-0598).

### Added

- `lanes.py finish <lane>`: record, verdict, commit, land, settle, close, lane removal and an optional `--backup` push in one rerunnable command (T-0594, T-0595).
- `plugin_min: X.Y.Z` in `.sdlc/config`: `dispatch.py prepare`, `run.sh`, `solo_run.py run` and `lanes.py open` refuse an older running plugin or an older installed hook plugin, naming the update command (T-0593, T-0596).
- `wtroot.py evidence <ticket>`: a user-cache folder for screenshots and other binaries; `tickets.py check` warns on tracked binaries under `.sdlc/` (T-0568).
- `lanes.py orphans` lists snapshot refs and dangling commits that hold unique work; `claim --handover` pins the branch as `refs/archive/<date>/<branch>` first (T-0580).

### Fixed

- Lane merges through `fanout.py land` resolve and regenerate `.sdlc/AGENTS.md`, `roadmap.md`, `notes.md` and the mailbox routers instead of stopping, and stage tracked files under an ignored mailbox (T-0565, T-0597).
- `fanout.py land` and `lanes.py close` carry the lane's `.sdlc/runtime/tasks/<ticket>/` records into main without overwriting newer ones (T-0566).
- `dispatch.py prepare --tree` no longer takes a lane's base from a solo record made in another tree (T-0578).
- `tickets.py close --reason` refuses a "landed" or "on main" claim that names no commit on the default branch; appended verifier notes are exempt (T-0579).
- Topic-layout repos: the onboarding block names `.sdlc/notes/notes.md` and `.sdlc/work/archive/`, and `tidy` archives there (T-0576, T-0585).
- Codex docs name the records dir for request files (T-0600).
- Sweeps and stray reports skip Codex and Claude Code host-owned worktrees (T-0564).

## [0.23.1] - 2026-10-15

Report: [docs/reports/2026-10-15-release-0-23-1.md](docs/reports/2026-10-15-release-0-23-1.md).

### Fixed

- Bare-clone repos (lanes beside a bare git dir, as in gen-ui-kit): the worktree root is `<bare parent>/lanes`, or a `worktree_root:` line in `.sdlc/config`, for `wtroot.py`, `lanes.py`, `fanout.py`, the tmp reaper and both role hooks, so nothing nests inside a lane; `migrate-0.23.sh` prints the root and "nothing to move" there (T-0561).
- Role sub-agents can no longer run Bash in the background or use Monitor, so they cannot go idle waiting for a notification that never reaches them; the main session and the conductor are unaffected (T-0562).
- A fanout close writes the real `base:` and `Commits:` into `## Outcome` for solo lanes, from the solo dispatch's `base_sha` (T-0559).
- `tickets.py close` moves `skips.md` into the records dir, so a closed ticket tracks only `handoff.md` (T-0560).
- `dispatch.py selftest` uses a private `TMPDIR`, so another run's scratch under `$TMPDIR/sdlc-lite/` cannot fail it (T-0558).
- Release CI uses actions/checkout and setup-node v7 (Node 24) and pins `ubuntu-24.04`.

## [0.23.0] - 2026-10-14

Report: [docs/reports/2026-10-14-release-0-23-0.md](docs/reports/2026-10-14-release-0-23-0.md).

### Added

- Records dir: role results, step dirs, attempts, dispatch files, `runs.jsonl`, `base-sha`, `red-checkpoint.jsonl` and `budget-ack.md` go to `.sdlc/runtime/tasks/<folder>/`, local and ignored; `order.py records-dir <task dir>` prints it (T-0540).
- `tickets.py close` appends a `## Outcome` (lane, verdict, verifier, base, changed, commits, checks, deviations, follow-ups) and gates on the newest verifier verdict; `--changed "<line>"` fills the changed line (T-0543).
- `tickets.py tidy [--apply]` moves loose top-level `.sdlc/` entries into `archive/`; `check` warns on them; `top_level_allow:` and `citation_skip:` config lines (T-0544, T-0535).
- `tickets.py claim <id> --by <agent>` and `release <id>`, with claim lint (T-0526); a `successor:` field, for which `check` prints the ready `close --reason` line once the successor is done (T-0528).
- `branch:` and `worktree:` ticket fields, written by `lanes.py open` and `tickets.py branch`, removed by `lanes.py close`; `lanes.py list --all` shows the newest verdict of verified, unmerged work (T-0530, T-0550).
- `scripts/migrate-0.23.sh`: a per-repo dry run, then `--apply`, that moves `.worktrees/` lanes to `.claude/worktrees/` and runs `tickets.py tidy` (T-0550).
- Hard gates: a third planner run on a ticket, and a plan with more steps than its level allows (L1 and L2 3, L3 6, L4 10, L5 15), stop until `--approved "<who: why>"` (T-0553).
- Wall-clock budgets per role level and per ticket in `dispatch.py`: `status` and `recover` flag a role past its budget, and `prepare` refuses the next role on a ticket past its budget until `--approved` (T-0555).
- `/sdlc-lite:fleet-doctor`: why runs are slow or stuck, with ranked resolutions carried out only on a yes (T-0552).
- `dispatch.py resume --limit <name>` for a sub-agent stopped by a spend or session limit; `prepare` prints a line when a role's model or effort changed since the last attempt (T-0537).
- Builder amend route: `steps.py amend` changes one criterion of an unbuilt step after a builder-reported plan defect; lint catches a criterion that needs a later step (T-0536).
- `check.sh --fast`, a quick tier for builders and CI; the full suite runs its selftests in parallel (T-0557).
- Release-only CI: `.github/workflows/release-check.yml` runs the fast tier and the packaging check on `v*` tags and manual dispatch only (T-0554).
- Writing rules for the handoff and its Outcome: `skills/handoff-format/references/writing-rules.md` (T-0529, T-0545).

### Changed

- A closed ticket's committed record is its `handoff.md` with the Outcome. The filer runs only when asked (`/file`, `close --filer`); `## Closed` is no longer written. Fanout carries records between worktrees by copy, and its close commit keeps only `handoff.md` in the closed folder (T-0539, T-0541, T-0542, T-0543).
- Cost, board, fleet, traces and budget readers read the records dir, and still read legacy in-folder records (T-0541).
- Every worktree lives under `<main checkout>/.claude/worktrees/`, role scratch under `$TMPDIR/sdlc-lite/`, each with an `.owner.json`; `lanes.py sweep` removes a dead owner's folder (T-0550).
- Builders run their step's own checks and the narrow suites they touch, not the full `check.sh` when a land gate runs it (T-0551).
- Heavy checks a role runs inside its lane go through `gate_lock.py` (T-0556).
- Role guidance: run each check as a plain command, never a built string through `bash -c`, `sh -c` or `eval` (T-0549); the solo brief needs the `Tree:` line and leaves the verifier to the parent (T-0550).
- A role's result header is added at record time, and cleanup under the role's tmp prefix is allowed (T-0538).
- Run records: a retry is named `-2` like the host names it, a filer with follow-ups is pruned, and an empty solo result is a failed run (T-0531).
- `prices.json` recalibrated for the model rows changed in 0.22.7 (T-0521).
- Live host check of the new model rows: `effort:` in agent front matter applies to sub-agent spawns and is ignored for a session agent (`--agent`), so the conductor and messenger `effort:` lines have no effect there (T-0522).

### Fixed

- The build base is taken from the tree the role builds in, also for `solo_run --cwd` and resumed lanes (T-0546).
- A role's Bash call that reads stdin no longer hangs the run: a hook closes stdin for role calls (T-0548).
- `check.sh` stays green inside a role run with in-flight attempt records under `.sdlc/runtime/tasks/` (T-0547).
- `steps.py split` lints each step alone, so a path an earlier step creates (`[creates: ...]`) is no plan defect (T-0533).
- Step tooling for long suites, close references and router links, the launcher and its root guard (T-0532, T-0527).

### Removed

- Side files in task folders: `process-deviations.md` (deviations are audit rows and Outcome lines), `refusals.jsonl` (a `## Plan review` line), and per-ticket dated reports (T-0543, T-0545).
