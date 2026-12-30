# SDLC notes, 30 December 2026

At `18815c632`, 121 notes met the selection rule. Verdict totals were still true (19), gone (68), a choice (23), cannot tell (11).

Each note belongs to the first plugin or repository path recognized below. SDLC includes its former name. Line numbers refer to `docs/work/NOTES.md` at that commit. Code locations refer to the same snapshot. Short paths in the tables start at `plugins/sdlc/scripts/`.

```bash
python3 - <<'PY'
import re
count = 0
for line in open('docs/work/NOTES.md'):
    if re.match('^- (fix-now|decide):', line):
        ref = re.search(r'plugins/[\w-]+|(?<![\w/])(?:scripts|docs|\.github)/', line)
        name = ref[0] if ref else ''
        group = 'sdlc' if name in ('plugins/sdlc','plugins/sdlc-lite') else 'design' if name in ('plugins/design','plugins/brand-design') else 'rest'
        count += group == 'sdlc'
print(count)
PY
```

## Suggested tickets in order of user impact

| Line | Goal | Files |
|---:|---|---|
| 1953 | Preserve foreign and locked worktrees under the current run prefix. | run.sh, wtroot.py |
| 188 | Require explicit scope for host files so examples cannot authorize changes. | lane_landing.py, lanes_tests/landing.py |
| 2281 | Suppress release advice when other claims cannot be read. | tickets.py, ticket_issues.py |
| 2233 | Reject missing command diagnostics even when a later exit hides the status. | steps.py |
| 2234 | Distinguish shell parse failures from real assertion failures. | steps.py |
| 580 | Keep draft names out of ticket discovery so users can check the project. | tickets.py |
| 2124 | Make cleanup preserve other sessions’ lanes at the point of use. | ../agents/factory.md |
| 2011 | Record the reviewed commit for Codex and enforce the same freshness rule. | run.sh, lane_ready.py |
| 2110 | Include the hook regression job when its dispatch dependency changes. | check_select.py |
| 2235 | Surface unusable negative tests during plan review. | steps.py |

## Findings

| Line | Note | Verdict | Evidence or open question |
|---:|---|---|---|
| 1953 | Run cleanup forcibly removes nested worktrees without checking ownership | still true | Static inspection only. `sed -n '590,596p' plugins/sdlc/scripts/run.sh` printed the prefix check, double force and recursive removal. No destructive run. |
| 188 | Context examples count as permission to land host configuration | still true | From scripts, `python3 -B -c 'import lane_landing as l; print(l.named_in("Context example .mcp.json", ".mcp.json"))'` printed True. lane_landing.py:246 reads the entire handoff. |
| 2281 | Failed claim lookup suggests releasing a potentially shared issue | still true | Probe C printed “tickets.py mark 43 free” without knowing the other owners. |
| 2233 | A later failure masks an absent command | still true | Probe A printed no refusals and exit 1 for the first span. |
| 2234 | Shell syntax errors count as red evidence | still true | Probe A printed no refusals and exit 2 for the second span. |
| 580 | A draft named handoff breaks ticket checks | still true | Probe D printed “drafts: missing id, status, priority, depends, created”. |
| 2124 | Factory cleanup instructions omit the other session exception | still true | ../agents/factory.md:63 gives an unconditional apply step. ../references/while-work-runs.md:66 has the exception. |
| 2011 | Codex verification can lack the review commit required for finish | still true | Static check from scripts. `grep -n review_sha run.sh lane_ready.py` printed only lane_ready.py matches, including the dispatch record lookup at 118. The absent SHA refusal is at 125. |
| 2110 | Dispatch edits miss the hook selftest | still true | From scripts, `python3 -B -c 'import check_select as c; print("hook-selftest" in c.Selector(c.PLUGIN).select(["plugins/sdlc/scripts/dispatch.py"]))'` printed False. |
| 2235 | Plan review discards execution refusals | still true | Static inspection. `sed -n '4207,4212p' plugins/sdlc/scripts/steps.py` printed a bare red_first call and a return filtered to rc == 0. |
| 2211 | Glossary checks warn inside indented and wrapped code | still true | Probe B printed 2 findings. |
| 1872 | Raw solo launch instructions omit worktree setup | still true | ../agents/solo.md:45 describes launcher creation but omits the manual prerequisite. |
| 2205 | Receipt help omits the uncovered successor condition | still true | fanout.py:168 promises reuse by tree and command. gate_receipt.py:883 requires a rerun before an uncovered successor. |
| 2072 | Factory instructions omit the protected gate files setting | still true | ../agents/factory.md:61 discusses land_gate alone. |
| 2283 | Release appends the issue number after a warning | still true | Static check. `sed -n '2772p' plugins/sdlc/scripts/tickets.py` printed a return appending the issue to all accumulated output. |
| 2123 | Factory leaves the post-verification writing boundary unclear | still true | ../agents/factory.md:88 ends the instruction while verification is running. Line 61 still checks freshness. |
| 581 | Draft coverage misses the flat layout allowlist | still true | tickets.py:11058 tests docs/work/drafts only. TOP_ALLOWED applies to flat roots at 1092. |
| 1970 | Matching ticket branch metadata lacks a positive reopening case | still true | lanes_tests/opening.py:744 tests explicit branch arguments and mismatched metadata. |
| 2541 | Factory does not specify the question list format | still true | ../agents/factory.md:82 calls for a round but leaves presentation to the skill. |
| 8 | Dotted names lost their prefix during duplicate detection | gone | tickets.py:6928 tests Node.js and path tails. |
| 24 | Any completed role can update its result | a choice | dispatch.py:2479. Decide which roles may resume. |
| 32 | Status excludes solo runs without attempt files | a choice | dispatch.py:1255 uses the attempt ledger. Decide whether to include solo history. |
| 36 | An earlier branch could supply a stale pass | gone | fanout.py:2717 bounds the fallback by branch birth. |
| 58 | The handoff may select an older baseline | a choice | steps.py:1149 accepts an ancestor. Decide who controls that input. |
| 62 | Gate scanners loaded entire logs | gone | fanout.py:2120 and 2143 read bounded tails. |
| 78 | Older skip records disappeared after lane creation | gone | steps.py:1140 adds a reader fallback. |
| 82 | Waiting and lookup treated orphaned attempts as running | gone | dispatch.py:1105 and 1309 use attempt_state_at. |
| 86 | Closure documentation omitted tracked skips | gone | tickets.py:4776 distinguishes tracked files. |
| 95 | Initial setup selected the wrong existing work home | gone | onboard.py:5454 checks filing under docs/work. |
| 134 | Older clients rejected newer mailbox stamps | cannot tell | Need the exact older reader and mixed-version mailbox. |
| 141 | Removal test missed the retained text warning | gone | onboard.py:5752 builds the expected diagnostic. |
| 372 | Setup tested the wrong layout template | gone | onboard.py:5446 uses LAYOUT_TEMPLATE. |
| 373 | Managed refresh omitted generated typed lists | gone | ../skills/onboard/SKILL.md:81 covers generated lists. |
| 375 | Router includes an extra watcher pointer | a choice | tickets.py:3732. Decide whether discoverability warrants the extra line. |
| 376 | Typed procedures listed obsolete entry files | gone | tickets.py:8383 checks the corrected list. |
| 377 | Typed instructions linked to a missing section | gone | tickets.py:3627 directs users to CONTRIBUTING.md. |
| 382 | Checkpoints missed commands beginning with parentheses | gone | steps.py:5868 tests subshell commands. |
| 383 | Migration skipped legacy topics pairs | gone | onboard.py:2882 includes both legacy folders. |
| 413 | Check header gave obsolete fixture counts | gone | check.sh:2 now describes the cases without counts. |
| 414 | Issue tests omitted unnumbered and manually closed tickets | gone | ticket_issues.py:1392 and 1406 cover both. |
| 652 | Removal preserves files outside managed ownership | a choice | Choose whether exact restoration should include settings and mailboxes created at setup. |
| 653 | Extra space before removal section | gone | onboard.py:3365 follows the normal two blank lines. |
| 1295 | Missing run logs broke benchmark arithmetic | gone | bench-summary.sh:24 guards the read. |
| 1300 | Selection help omitted rename handling | gone | check.sh:18 names --no-renames. |
| 1339 | Digest also matches the first title segment | a choice | digest.py:268. Decide whether to keep this fallback. |
| 1405 | Remote cleanup failures lacked a test | gone | ticket_issues.py:1774 exercises uncertain deletion. |
| 1406 | Uncertain reservation outcomes could leave silent remote claims | gone | tickets.py:4271 tracks uncertain requests. |
| 1410 | Typed template revision stayed at five | gone | onboard.py:502 now declares seven. |
| 1411 | Codex initialization defaults to factory without settings | a choice | onboard.py:30. Decide whether Claude mode should affect Codex. |
| 1425 | Release failures gave only a remote error | gone | ticket_issues.py:1839 requires recovery instructions. |
| 1426 | Failed claim cleanup prevented local closure | gone | ticket_issues.py:1870 expects completion with a warning. |
| 1641 | Digest rejected pending CI values | gone | fixtures/digest.schema.json:100 and 102 allow null. |
| 1646 | Empty question scope exposed unrelated tasks | gone | ../skills/open-questions/SKILL.md:22 now specifies the current task. |
| 1654 | Removal check missed commands after heredocs | gone | ../hooks/block-role-rm.sh:146 and 262 separate commands from bodies. |
| 1668 | Closure succeeds with a cleanup warning | a choice | ticket_issues.py:1870. Decide whether remote housekeeping must block local completion. |
| 1741 | Escaped quotes defeated command parsing | gone | ../hooks/block-role-rm.sh:165 handles escaped quotes. |
| 1742 | Removal check missed compound shell constructs | gone | ../hooks/block-role-rm.sh:23 and 65 cover nested commands. |
| 1780 | Headerless headlines lose informal passes | a choice | Decide whether historical readers should allow commentary after a verdict. |
| 1781 | Stricter validation lowered historical pass counts | a choice | Choose whether to annotate old series at the validation change. |
| 1804 | Explicit closure missed user files and live processes | gone | lane_closing.py:916 invokes the shared tree_block guards at 558–573. |
| 1810 | Temporary cleanup pruned unrelated registrations | gone | fanout.py:1420 and run.sh:46 limit cleanup to owned paths. |
| 1827 | Benchmark instructions recommended global pruning | gone | ../skills/bench/SKILL.md:32 expressly forbids it. |
| 1828 | Ignored file traversal entered top level dependencies | gone | lane_closing.py:398 skips disposable roots. |
| 1835 | Setup reportedly introduced eleven broken references | cannot tell | Need the original link checker configuration and fixture to compare both backends. |
| 1865 | CI could substitute for uncommitted local changes | gone | ../references/local-first.md:11 requires a clean tree. |
| 1866 | Partial reuse skipped required build products | gone | gate_receipt.py:883 tests an uncovered successor. |
| 1873 | Generated adapters count as executable changes | a choice | results.py:511. Decide whether to exempt generated TOML. |
| 1885 | Rollback tests covered deletion alone | gone | changelog.py:674 injects replacement failure. |
| 1922 | Sweep help described an obsolete ownership filter | gone | wtroot.py:69 states the actual scope. |
| 1923 | Refused retirement could leave carried records | gone | lane_closing.py:969 and 980 undo the copy. |
| 1924 | Dispatch hid preserved scratch folders | gone | dispatch.py:1795 handles kept entries. |
| 1925 | Reapers ignored protected worktrees | gone | dispatch.py:1831 calls scratch_block and reap-tmp-worktrees.sh:15 specifies unforced removal. |
| 1937 | A symlink cannot itself be the worktree root | a choice | lane_opening.py:401 advises naming its target. Decide whether to support aliases. |
| 1939 | Migration and lane tests ran slowly | cannot tell | Need comparable hardware, shard definitions and the original load. |
| 1952 | Import list omitted destination and path checks | gone | wtroot.py:82 names both. |
| 1954 | Reaper help omitted protected folders | gone | fanout.py:294 lists exceptions. |
| 1961 | Untracked targets accepted merges from unrelated remotes | gone | lane_closing.py:209 rejects ambiguous repositories. |
| 1984 | Ticket lanes may retire despite path claims | a choice | lane_closing.py:91. Decide whether completed tickets should retain automatic claims. |
| 2029 | Ticket opening example omitted the claim flag | gone | ../references/worktrees.md:68 includes --claim. |
| 2030 | Commands table omitted verification and finish | gone | ../references/worktrees.md:69 and 70 include both. |
| 2031 | Conflict recovery suggested discarding edits | gone | lane_landing.py:642 handles open merges before retry. |
| 2032 | Manual finish commits could bypass scope checks | gone | lane_landing.py:711 checks claims on manual edits with write areas enabled. |
| 2033 | Resolution identical to main counts as no change | a choice | Choose whether claims should cover conflict work or delivered differences. |
| 2034 | Settle repeated a successful unchanged gate | gone | lane_landing.py:94 documents the reuse condition. |
| 2042 | Packaging selftests were absent from the gate | gone | check.sh:187 registers them. |
| 2043 | Hook rejected the new temporary root | gone | ../hooks/block-stray-worktree.sh:47 follows wtroot. |
| 2053 | Changed verifier output was repriced without refusal | gone | dispatch.py:2259 now refuses it. |
| 2062 | Checks removed inside surviving cases can go unseen | a choice | loosened.py:32 documents this boundary. Decide whether to count inner assertions. |
| 2071 | Gate file removals went unreported | gone | loosened.py:262 reads gate_files. |
| 2073 | Initial receipt reuse may escape the no-ticket test | cannot tell | lanes_tests/landing.py:827 seeds a receipt. Need a mutation that isolates the first invocation. |
| 2078 | Agent edits missed packaging validation | gone | check_select.py:86 makes packaging universal. |
| 2102 | Solo dispatch left scratch directories | gone | dispatch.py:2726 provides solo cleanup. |
| 2103 | Some launch paths may omit useful prompt guidance | cannot tell | Need equivalent prompt captures for prep, Codex and direct execution. |
| 2125 | Locked finished lanes stay off the removal list | a choice | ../references/while-work-runs.md:66. Decide whether to mention explicit closure in preview guidance. |
| 2133 | Successful ticket warnings were swallowed | gone | lane_shared.py:478 collects warnings and open issues. |
| 2134 | Releasing one shared ticket cleared another claim | gone | tickets.py:2877 checks other claims first. |
| 2143 | A moved fault table might escape removal detection | cannot tell | Need a cross-module table mutation. File aggregation in loosened.py:11 alone cannot establish symbol resolution. |
| 2144 | Partial lane registration might still pass | cannot tell | Need a partial registration mutation against the current dynamic discovery in lanes_tests/__init__.py:14. Empty registration is now rejected. |
| 2145 | Empty selftests passed shard validation | gone | shards.py:164 rejects an empty full list. |
| 2161 | Worktree guide omitted grouped test directories | gone | ../references/worktrees.md:214 includes the folder rule. |
| 2167 | Lane edits missed migration tests | gone | check_select.py:210 and the current selection returned migrate-worktrees for lanes.py and lane_closing.py. |
| 2226 | Squashed lanes retain area claims | a choice | ../references/worktrees.md:260. Decide whether external merge evidence should release areas before closure. |
| 2227 | Rebasing also leaves area claims active | a choice | ../references/worktrees.md:375 explains why identical files cannot prove ancestry. Choose a trusted alternative. |
| 2228 | Lane listing may omit malformed area warnings | cannot tell | Need the failing area declaration and its active settings location. |
| 2259 | Conflict commits could change unrelated generated files | gone | lane_landing.py:725 checks extras before generated file exemptions. |
| 2260 | Manual conflict commits may bypass marker and weakening checks | cannot tell | Need an end-to-end hand resolution with planted markers and a changed assertion. |
| 2261 | A hand merge might bypass protected gate checks | cannot tell | Need a reproducible conflicting gate file and a manually resolved integration tree. |
| 2279 | Successful ticket operations may warn about stale roadmaps | a choice | tickets.py:3429 gives a retry. Decide whether refresh failure should affect exit status. |
| 2288 | Reruns skipped packaging for agent edits | gone | check_select.py:477 uses the selector with universal packaging at 86. |
| 2327 | Interrupted landing may misclassify a generated roadmap change | cannot tell | Need a controlled interruption between the merge and the commits record. |
| 2342 | Settings validation was outside protected gate files | gone | Root AGENTS.md:93 now covers settings_check.py through the suffix glob. |
| 2343 | Shell record discovery depends on Python | a choice | records.sh:18 declares the dependency. Decide whether to require Python on every host. |
| 2348 | Changelog advice pointed to the wrong settings file | gone | changelog.py:103 uses the active settings location. |
| 2361 | A first check could expose runtime records | gone | check_select.py:419 creates the folder with roots.make. |
| 2427 | A booking identifier grants access during quiet time | a choice | gate_lock.py:705. Choose between transferable bookings and owner-only use. |
| 2428 | Booking length and horizon are policy choices | a choice | gate_lock.py:140. Confirm the maximum duration and advance window. |
| 2540 | List fences swallowed following questions | gone | task_paths.py:207 recognizes a list prefix. |
| 2606 | Installed agents lacked the review form route | gone | ../skills/sdlc/SKILL.md:14 points to the form. |
| 2607 | Alphabetic commit IDs broke settings comparison | gone | settings_check.py:159 checks all-letter candidates. |
| 2665 | Answer retries are limited by the shell | a choice | onboard.sh:14. Decide whether direct Python callers need the same cap. |
| 2669 | A stray backtick concealed release failures | gone | digest.py:1193 checks both the failure and the escaped pipe. |

## Reproduction

Run A through C from `plugins/sdlc/scripts`. The issue store in C is offline. No probe modifies a real issue.

```bash
python3 -B - <<'PY'
import tempfile, steps, docs_check as d, tickets as t
with tempfile.TemporaryDirectory() as folder:
    results = []
    spans = [(1, './absent-probe && : || exit 1', 5), (2, 'for i in', 5)]
    print('A', steps.red_first(spans, None, folder, None, results), results)
d.tracked_markdown = lambda root: ['example.md']
class Repo:
    root = '.'
    def text(self, name):
        return '| term | aliases |\n| New | `oldword` |' if name == d.GLOSSARY else '    oldword\nUse `wrapped\noldword`'
print('B', len(d.alias_rule(Repo(), set())))
t.labels_allowed = lambda root: True
def unavailable(*args):
    raise t.Fail('offline')
t.claimed_sources = unavailable
print('C', t.label_sources(None, {'source_issues':['43']}, 'release'))
PY
```

Run D at the repository root.

```bash
python3 -B - <<'PY'
import subprocess, tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    (root / '.sdlc').mkdir()
    (root / '.sdlc/config').write_text('work_root: docs/work\n')
    drafts = root / 'docs/work/drafts'
    drafts.mkdir(parents=True)
    (drafts / 'handoff.md').write_text('---\ntype: bug\nslug: handoff\ntitle: Example\nsize: L2\n---\n')
    subprocess.run(['python3', '-B', 'plugins/sdlc/scripts/tickets.py', '--root', str(root / '.sdlc'), 'check'])
PY
```
