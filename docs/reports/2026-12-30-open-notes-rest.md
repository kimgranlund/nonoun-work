# Other repository notes, 30 December 2026

At `c12f5eae1`, 118 notes met the selection rule. Verdict totals were still true (11), gone (54), a choice (13), cannot tell (40).

Each note belongs to the first plugin or repository path recognized below. SDLC includes its former name. Line numbers refer to `docs/work/NOTES.md` at that commit. Code locations refer to the same snapshot. Paths start at the repository root.

```bash
python3 - <<'PY'
import re
count = 0
for line in open('docs/work/NOTES.md'):
    if re.match('^- (fix-now|decide):', line):
        ref = re.search(r'plugins/[\w-]+|(?<![\w/])(?:scripts|docs|\.github)/', line)
        name = ref[0] if ref else ''
        group = 'sdlc' if name in ('plugins/sdlc','plugins/sdlc-lite') else 'design' if name in ('plugins/design','plugins/brand-design') else 'rest'
        count += group == 'rest'
print(count)
PY
```

## Suggested tickets in order of user impact

| Line | Goal | Files |
|---:|---|---|
| 2066 | Protect the task path checker when a lane edits both it and its inputs. | AGENTS.md, plugins/sdlc/scripts/task_paths.py |
| 2187 | Specify the alternate reviewer when a workflow was built with the default reviewer model. | plugins/code-projects/skills/instructions/SKILL.md |
| 2212 | Align documented automatic choices with lane selection and explain explicit fix requests. | docs/specs/sdlc/solo-lane/solo-lane-contract.md, docs/references/maintainer-guide.md |
| 2092 | Explain what the reader record captures and what it cannot attribute. | docs/references/maintainer-guide.md |
| 1438 | Give users the current per-plan state locator and legacy fallback. | docs/planning/compaction-prompt.md |
| 2449 | Warn when a distinctive one-word answer appears without an explicit exclusion. | plugins/context/skills/context-system/scripts/trials.py |
| 2186 | Tell users whether the pickup prompt includes or links to the unfinished work brief. | plugins/code-projects/skills/memory/SKILL.md, plugins/code-projects/skills/transfer/references/targets.md |
| 2557 | Make both review tasks discoverable from the skill description and trigger examples. | plugins/context/skills/context-system/SKILL.md |
| 2067 | Explain which selftests also judge other files and need protection. | docs/references/sdlc-internals.md |
| 1976 | Point authors to the shared skill independence rule from both guides. | plugins/context/AGENTS.md, plugins/code-projects/AGENTS.md |

## Findings

| Line | Note | Verdict | Evidence or open question |
|---:|---|---|---|
| 2066 | A skill checker remains outside protected gate paths | still true | Path probe below printed task_paths.py False and plan_check.py True. plugins/sdlc/scripts/task_paths.py:596 reads skill files. |
| 2187 | Workflow review may select the builder model | still true | plugins/code-projects/skills/instructions/SKILL.md:58 forbids reuse. Line 61 assigns a fixed model with no fallback. |
| 2212 | Solo contract lists fix among automatic routes | still true | docs/specs/sdlc/solo-lane/solo-lane-contract.md:8 lists fix. plugins/sdlc/scripts/steps.py:4351 lists lean instead. |
| 2092 | Reader guidance omits recorded file changes | still true | docs/references/maintainer-guide.md:91 describes shell limits without explaining tree_changed in plugins/sdlc/scripts/dispatch.py:192. |
| 1438 | Compaction plan points only to the old state filename | still true | docs/planning/compaction-prompt.md:39 names plan-state.json. plugins/sdlc/scripts/plan_done.py:28 names the keyed file. |
| 2449 | Single word answers can appear in trial questions undetected | still true | Trial probe below printed None for Pine and identified it only with an explicit exclusion. |
| 2186 | Fresh session instructions do not connect the brief and pickup prompt | still true | plugins/code-projects/skills/memory/SKILL.md:53 requires a brief. plugins/code-projects/skills/transfer/references/targets.md:64 specifies a pickup prompt. |
| 2557 | Context description omits two available review routes | still true | plugins/context/skills/context-system/SKILL.md:3–6 omits the old wording and enforcement routes at 30–31. |
| 2067 | Gate documentation assumes selftests read only their own code | still true | docs/references/sdlc-internals.md:296 omits the skill file read at plugins/sdlc/scripts/task_paths.py:596. |
| 1976 | Plugin maintenance describes cross-plugin links only | still true | plugins/context/AGENTS.md:32 and plugins/code-projects/AGENTS.md:16 omit the rule for peers in one plugin. |
| 972 | Before and after comparison covers only one capability | still true | plugins/context/skills/system-atlas/references/capability-maturity.md:121 has C1 columns only. |
| 20 | Load cap default described as off | gone | docs/specs/sdlc/gate-lock-admission.md:208 gives the CPU default. |
| 103 | Council evidence confused model invocation with mandatory invocation | gone | docs/specs/council/engine.md:140 now names the invoked pair. |
| 107 | README omitted Codex corpus support | gone | README.md:11 lists both hosts. |
| 115 | Dissent instructions omitted split decisions | gone | plugins/context/skills/council-system/SKILL.md:125 names split and capped. |
| 116 | Enforcement guidance named the wrong column | gone | plugins/context/skills/council-system/references/enforcement.md:7 names column three. |
| 170 | Untracked host files appeared in a lane | cannot tell | Need the original untracked inventory. A commit cannot reconstruct it. |
| 374 | Too few pre-edit controls for migration | cannot tell | Need the original checkpoint log and criterion mapping. |
| 381 | Migration controls were incomplete in the third step | cannot tell | Need the step-specific checkpoint records. |
| 583 | A checkpoint may have recorded a missing command | cannot tell | Need the original transcript. Current plugins/sdlc/scripts/steps.py rejects exit 127 at line 1397. |
| 598 | Probe count understated default permissions | gone | docs/reports/2026-12-17-context-review.md:22 gives 37. |
| 599 | Tool breakdown missed filename searches | gone | docs/reports/2026-12-17-context-review.md:24 lists all three tools. |
| 600 | Hook count conflated commands with blockers | gone | docs/reports/2026-12-17-context-review.md:151 separates 14 commands and 11 blockers. |
| 601 | Scored cells lacked qualification | gone | docs/reports/2026-12-17-context-review.md:73 qualifies those scores. |
| 602 | Installed inventory included personal descriptions | gone | 786f4eceb redacted the listing. |
| 611 | Manifest vocabulary may need explicit gesture requirements | a choice | Choose whether to declare gestures per action or infer them from capabilities. |
| 664 | Starting inventory totals differed | cannot tell | Need the exact starting revision and original counting convention. |
| 822 | Shared writer example reported an unexecuted leg | gone | plugins/dev-tools/skills/flaky-gates/references/diagnose-before-blaming-load.md:88 says not run. |
| 835 | Pipeline example identifier differed from the draft | gone | plugins/sdlc/skills/plan-verification/references/pipeline-fidelity.md:7 names the shared canonical identifier. |
| 836 | Pipeline evidence needed explicit boundaries | gone | plugins/sdlc/skills/plan-verification/references/pipeline-fidelity.md:24 and 35 specify bytes and tolerances. |
| 837 | Pipeline comparison needed distinct failure locations | gone | plugins/sdlc/skills/plan-verification/references/pipeline-fidelity.md:57 separates failures. |
| 838 | Matching preview could hide lost editability | gone | plugins/sdlc/skills/plan-verification/references/pipeline-fidelity.md:47 requires edits and resizing. |
| 839 | Historical command block recorded success | cannot tell | Original execution logs needed to attest that run. |
| 953 | Recognition needed separation from coherence | gone | plugins/brand-design/skills/brand-rubrics/references/rubric-visual-identity.md:80 distinguishes coherence. |
| 954 | Unmeasured recognition risked changing the denominator | gone | plugins/brand-design/skills/brand-rubrics/references/rubric-visual-identity.md:100 keeps five. |
| 955 | Worked comparison needed consistent evidence | gone | plugins/brand-design/skills/brand-rubrics/references/rubric-visual-identity.md:106 fixes observations across columns. |
| 956 | Recognition evidence needed a study owner | gone | plugins/brand-design/skills/brand-rubrics/references/rubric-visual-identity.md:143 names an owner and review date. |
| 957 | Scoring example needed both erroneous interpretations | gone | plugins/brand-design/skills/brand-rubrics/references/rubric-visual-identity.md:123 lists the traps. |
| 958 | Documented negative results needed a cap | gone | plugins/brand-design/skills/brand-rubrics/references/rubric-visual-identity.md:113 and 116 show the cap. |
| 959 | Calibration results were recorded only as historical evidence | cannot tell | Need the original fixture versions and run log. |
| 961 | Builder evidence was absent | cannot tell | Need the original builder report with its failing control. |
| 962 | Evidence terms awaited a separate rollout decision | cannot tell | Need the final accepted rollout vocabulary and comparison. |
| 966 | Diagram mixed dispatch with maturity | gone | plugins/context/skills/system-atlas/references/capability-maturity.md:100–103 uses labelled edges. |
| 967 | Downgrade cited an unlisted test | gone | plugins/context/skills/system-atlas/references/capability-maturity.md:123 uses the application and demo log. |
| 968 | Capability status needed separate execution evidence | gone | plugins/context/skills/system-atlas/references/capability-maturity.md:89 shows shipped and simulated separately. |
| 969 | Synthetic inventory needed distinct evidence paths | gone | plugins/context/skills/system-atlas/references/capability-maturity.md:89–94 lists the six cases. |
| 970 | Monochrome diagram inspection unverified | cannot tell | Need the rendered monochrome page and diagram. |
| 971 | Removal and restoration are narrative evidence | a choice | Decide whether the worked example needs a runnable fixture. |
| 977 | Trigger wording changed in the short description | a choice | Decide whether semantic coverage suffices or each phrase must match literally. |
| 984 | Historical description budget left little capacity | cannot tell | Need the exact historical host limit and inventory before the later skill was added. |
| 989 | Browser skip reporting has incomplete host evidence | cannot tell | Need a skipped run on a host without the dependency and an installed-host comparison. |
| 1022 | Listener cleanup mutations can be equivalent | a choice | Choose whether explicit closure needs a separate assertion before garbage collection. |
| 1023 | Historical process check had no output | cannot tell | Need the original process and checkpoint records. |
| 1103 | Recording proof lacked builder evidence | cannot tell | Need the original builder report and completion record. |
| 1186 | Late completion could masquerade as on-time success | gone | scripts/test-design-browser.sh:119 preserves timeout status. |
| 1195 | Stale input retry could not be pasted | gone | scripts/test-design-browser.sh:305 executes the printed retry. |
| 1222 | Frame waits had a fixed short timeout | gone | plugins/dev-tools/skills/browser-extension-verify/scripts/verify-frames.mjs:68 now accepts an override. |
| 1223 | Native frame walkthrough unverified | cannot tell | Need the installed browser extension and host permissions. |
| 1360 | Digest fixture reportedly overflowed on mobile | cannot tell | Need a rendered fixture at 390 CSS pixels. |
| 1427 | Claim cleanup lacked outcome-aware instructions | gone | plugins/sdlc/scripts/ticket_issues.py:1839 and 1870 check recovery and warnings. |
| 1428 | Failed remote creation may misclassify a reservation | cannot tell | Need separate simulated collision, validation and lost-response traces. |
| 1437 | Plan state reference omitted legacy migration | gone | docs/references/sdlc-internals.md:201 describes the keyed file and migration. |
| 1497 | Clipboard change note understated verification | gone | CHANGELOG.md:375 includes both dimensions and scales. |
| 1498 | Live browser coverage unconfirmed | cannot tell | Need the original target, browser and run evidence. |
| 1499 | Historical process check reported no deviations | cannot tell | Need the original checkpoint and command output. |
| 1508 | Sweep prints process identifiers and command hints | a choice | Decide whether the presentation needs to change before exercising live processes. |
| 1509 | Earlier packaging and diff checks reported success | cannot tell | Need the matching build log to verify historical status. |
| 1585 | Keyboard assertion may permit the native menu | cannot tell | Need a real browser with native menu behavior and focus inspection. |
| 1669 | Release without a claim differs between stores | a choice | Choose whether file and GitHub stores should share idempotence. |
| 1820 | Historical commit statement may be misleading | cannot tell | Need the referenced working tree and run transcript at that moment. |
| 1826 | Cleanup documentation omitted protected prefixes | gone | docs/references/sdlc-internals.md:13 now states the scratch_block exception. |
| 1849 | Negative run evidence missing | cannot tell | Need the original run log from the producing session. |
| 1854 | Reference links were requested outside acceptance criteria | cannot tell | Need the exact intended foundation and verification destinations. |
| 1880 | Temporary root conflicted with current worktree hook | gone | plugins/sdlc/hooks/block-stray-worktree.sh:47 uses the configured root. |
| 1915 | Failure evidence supplied only by reference | cannot tell | Need the original test transcript and corresponding report. |
| 1927 | Installed hook rejected the temporary location | cannot tell | Need the affected installed hook and host configuration. |
| 1942 | Cached hook rejected another verifier workspace | cannot tell | Need the cached version and exact workspace settings. |
| 1971 | Verifier location disagreed with repository hook | gone | plugins/sdlc/hooks/block-stray-worktree.sh:18 names the current temporary root. |
| 1977 | Council exception includes additional skills | a choice | scripts/skill-independence.json:13 includes critic creation. Decide which members must ship together. |
| 1988 | Write areas plan called shipped work unbuilt | gone | docs/planning/sdlc/write-areas.md:7 lists implemented rules. |
| 2006 | Plan listed review pinning as pending | gone | docs/planning/sdlc/write-areas.md:7 includes rule six. |
| 2024 | Voice edits bypassed the shared copy check | gone | scripts/check-design.sh:188 selects changes in either skill. |
| 2068 | Scope of nested gate commands needs interpretation | a choice | Choose whether protection covers test targets or only commands acting as judges. |
| 2077 | Access rules lacked protection | gone | AGENTS.md:93 covers both root files via scripts/*. |
| 2151 | Input requests require user invocation | a choice | plugins/dev-tools/skills/input-request/SKILL.md:4. Decide whether agents should suggest this explicitly. |
| 2159 | Moving test tables may create a false warning | cannot tell | Need a table relocation mutation against current lane modules. |
| 2172 | Landing modes disagreed on six rules | gone | docs/references/sdlc-internals.md:223 records the T-1331 alignment. |
| 2181 | Separate knowledge files appeared to allow multiple word lists | gone | plugins/code-projects/skills/instructions/references/owner-threads.md:136 identifies the lexicon as the one list. |
| 2204 | Gate specification understated when earlier commands rerun | gone | docs/specs/sdlc/gate-lock-admission.md:254 now checks all later gates. |
| 2229 | Bare clone may choose the first sorted lane | cannot tell | Need the original bare checkout ordering and target configuration. |
| 2246 | Anatomy scripts lacked a protected path | gone | AGENTS.md:93 covers check scripts through **/check*.mjs. |
| 2332 | Standalone save example excluded its imports | gone | plugins/dev-tools/skills/app-as-cli/scripts/halfway_save_proof.py:14 puts imports after the marker. |
| 2349 | Bare setup cited only the legacy configuration | gone | plugins/dev-tools/skills/git-bare-repo-setup/SKILL.md:35 names project settings. |
| 2360 | Root instructions were stale | gone | AGENTS.md:32 carries the managed block. `python3 -B plugins/sdlc/scripts/onboard.py check` printed current AGENTS.md and current AGENTS.md routes block, overall exit 1 with unrelated planning index edits reported. |
| 2367 | Work index doubled the documentation path | gone | docs/work/CONTEXT.md:3–4 now uses local folders. |
| 2368 | Ticket schema named only legacy area settings | gone | docs/assets/schemas/ticket.json:81 includes the root block. |
| 2370 | A landing might still write legacy state | cannot tell | Need a landing with migrated settings and a trace of the writer. |
| 2426 | Quiet time promise overlooked older clients | gone | CHANGELOG.md:59 limits the guarantee to compatible clients. |
| 2429 | Quiet time listing omits project-specific checks | a choice | Decide whether each project should supply a separate activity source. |
| 2461 | Fast release checks could lack YAML support | gone | .github/workflows/release-check.yml:33 probes and installs the dependency. |
| 2471 | Cancellation support expanded the original kit scope | a choice | Decide whether the optional signal belongs in the public compatibility promise. |
| 2472 | Tool advice lacked source distinctions | gone | plugins/dev-tools/skills/model-gateway/references/tools.md:3 distinguishes advice and links provider pages. |
| 2473 | Alternative provider compatibility overstated testing | gone | plugins/dev-tools/skills/model-gateway/references/alternatives.md:24 says no trial was made. |
| 2486 | Existing enum fields now expose allowed values | a choice | Decide whether compatibility covers element counts or field behavior. |
| 2496 | Path detector missed formatted placeholders | gone | plugins/dev-tools/skills/repo-organization/scripts/path_mentions.py:50–52 recognize fields and percent expressions. |
| 2522 | Trial omitted checks requiring local installation | cannot tell | Need the original trial environment and browser inventory. |
| 2523 | Sanitized evidence was pending | cannot tell | Need the approved public evidence attachments from both trials. |
| 2529 | Real release rehearsal unverified | cannot tell | Need the full release log on Node 22. Broad gates are outside this report. |
| 2548 | Public guidance may reference a private project | cannot tell | Need the owner's public naming decision. No project identifiers reproduced. |
| 2549 | Outstanding media limitations awaited acceptance | cannot tell | Need the maintainer's explicit decision for those limitations. |
| 2584 | New files escaped variation checks | gone | plugins/dev-tools/skills/repo-organization/scripts/compare_outputs.py:227 includes added files in varies. |
| 2586 | Larger overrun relied on earlier authorization | cannot tell | Need the actual authorization and the scope it covered. |
| 2605 | Review thread summary omits project-specific checks | a choice | plugins/sdlc/scripts/messages.py:2133 discloses exclusions. Decide whether to make local rule discovery part of the command. |
| 2638 | Historical analytics trial may have sent requests | cannot tell | Need the original network trace. No external traffic was generated to reproduce it. |
| 2639 | Analytics coverage required owner acceptance | cannot tell | Need the maintainer's decision about the stated limitations. |
| 2640 | Duplicate analytics loaders produced no finding | gone | plugins/dev-tools/skills/google-analytics/scripts/audit.mjs:351 reports duplicate loads together. |
| 2654 | Clean package installation was unverified | cannot tell | Need a clean installation log pinned to the exact release under review. |
| 2655 | Acceptance of unresolved checks was outstanding | cannot tell | Need direct maintainer acceptance for that trial. |

## Reproduction

Run from the repository root. Compare a one-word answer with and without an explicit exclusion. Then check whether the protected path patterns cover a script that reads skill text.

```bash
python3 -B - <<'PY'
import sys
sys.path.insert(0,'plugins/context/skills/context-system/scripts')
from trials import gives_away
task = dict(ask='Would Pine work?', conclusion='Pine', givesAway=[], support=[])
print(gives_away(task))
task['givesAway'] = ['Pine']
print(gives_away(task))
PY
python3 -B - <<'PY'
import subprocess
patterns = next(l.split()[1:] for l in open('AGENTS.md') if l.startswith('gate_files:'))
paths = subprocess.check_output(['git','ls-files','--',*[':(top,glob)'+p for p in patterns]],text=True).splitlines()
for f in ['task_paths.py','plan_check.py']:
    print(f,'plugins/sdlc/scripts/'+f in paths)
PY
```
