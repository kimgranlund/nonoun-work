---
doc-type: report
---

# What remains of 56 open notes, 30 December 2026

[V] Five problems reproduced at `3d961426e`, including one with a previous renderer. The most costly can direct a second lane into the first. Ten problems are gone, 13 observations reflect choices and 28 historical questions cannot be settled from the records.

I took the rows marked “cannot tell” in [SDLC](2026-12-30-open-notes-sdlc.md), [design](2026-12-30-open-notes-design.md) and [the rest](2026-12-30-open-notes-rest.md). T-1515 covers SDLC lines 2073, 2143, 2144, 2260, 2261 and 2327. Numbers below are original NOTES line numbers at the revisions in those reports. I checked the notes including their follow-ups, tracked files and relevant implementations. Run folders, local caches and untracked files cannot be recovered from a Git tree.

“Gone” applies to the stated case today. “Choice” identifies a documented limit or decision. “Cannot be settled any more” concerns the original observation with the available records. A fresh host run can establish current behavior only. [U] The cost order and proposed criteria are judgments.

## Proposed tickets in order of user cost

1. **2229 · Keep a bare clone's target stable.** In lane_shared.py and lane_opening.py, resolve the intended main branch independently of worktree ordering or require an explicit target when ambiguous. Open twice with the main tree sorting last. Both must target main. Preserve an explicit target.
2. **2671 · Explain incompatible digest versions.** A mixed installation loses the entire page. In digest.py and the ship-digest guide, name the minimum matching renderer before handing off extended JSON. Test a legacy payload and one with release notes. Keep strict validation and give an upgrade path without dropping data.
3. **2483 · Protect worksheet text insertion.** In fill-worksheet assets/places.js call the element method through its prototype. Test both control names below in scripts/check.mjs. A preview must load and update after typing without an exception.
4. **2228 · Show invalid areas in lane listings.** In lane_view.py and lanes_tests/claims.py, show the parser's diagnostic even with no open lanes. Keep valid listings and machine-readable output intact. Ignore disabled area settings.
5. **2245 · Qualify the grid name warning.** In ui-anatomy page-rules.mjs and its page-check guide, distinguish a legacy name from no name. Test the summary-only grid, an unnamed grid and one with an explicit label. Keep the recommendation to use supported naming methods.

## Observations

### SDLC

| Line | Verdict | Evidence |
|---|---|---|
| 134 | choice | The ICM layout specification requires all shared-mailbox readers to understand the stamp before declaration. The current messages.py list loop skips and reports an unknown stamp. The fix starts at T-0976. |
| 1835 | cannot be settled any more | Both backends created guidance on setup --init with scripts/example.py. Three mentions of absent roadmap or notes files describe generated output and where to write. No original checker or rules identify which prose counted as eleven errors. |
| 1939 | cannot be settled any more | The note measured four concurrent jobs and explicitly lacked an isolated measurement. No load trace separates contention from a regression. |
| 2103 | choice | solo_run.py puts deletion guidance in the subagent prompt. The direct command takes the brief after inner_loop_brief, and fanout.py prep uses SOLO_SUBAGENT_PROMPT. These are different launch contracts. The note supplies no blocked command. |
| 2228 | fault today | With areas enabled, list succeeds silently. Open rejects the same line because it names no path. |

### Design

| Line | Verdict | Evidence |
|---|---|---|
| 1848 | cannot be settled any more | probe.mjs accepts all three engines. The note gives no Firefox or WebKit log or build for the original trial. See A. |
| 2080 | cannot be settled any more | The reviewer still instructs Glob to use the plugin root. No host transcript shows what the installed agent saw. See B. |
| 2196 | choice | The native-radio row in element.md specifically cites Chromium. WebKit keyboard settings and focus in that session are unknown. See C. |
| 2245 | fault today | Chromium 156 exposed a grid named Sales. The rule reported “a grid without a name”. The obsolete attribute is excluded by policy, but the message overstates the result. See C. |
| 2397 | choice | With an invalid font and the example catalogue at 1280 × 720, I scrolled each of seven headings to the top. The warning ended 872 px above the viewport on row two. proof.md specifies one message above the rows and disabled type lines. See D. |
| 2437 | cannot be settled any more | The handover guide now shows an unconfirmed result in case 3. The note gives only examples of the seven remarks and points to an untracked solo report. |
| 2483 | fault today | Both names build. Only the matching name throws at frame load. See C. |
| 2485 | choice | worksheet.css sets 64 px of bottom scroll margin on record controls to clear the bar. The original note accepted the focus shift. See D. |
| 2501 | choice | Chromium found the 699/700 px boundary under narrow-window only after adding 650 px. The separate container check caught it by default. conditions.md explicitly describes this sampling limit. See D. |
| 2633 | gone | The local WebKit row in press.md now explicitly names shared worker requests and the misleading “nothing changed” result. The network limitation remains. See E. |
| 2671 | fault today | The renderer before T-1399 rejects one extra release field. The current renderer accepts the same file. This is a version mismatch only. |

### Other notes

| Line | Verdict | Evidence |
|---|---|---|
| 170 | cannot be settled any more | The original inventory was untracked. Today's case_finish_stray_root checks undeclared host files but cannot attest to what was removed then. |
| 374 | gone | The redck selftest recorded the T-1007 parenthesized command as a pre-edit control. |
| 381 | gone | The companion test skipped that control and received a deviation naming it. |
| 583 | gone | redck recorded a missing command with exit 127 as not run. Its control distinguishes an executed program returning 127. |
| 664 | choice | The note records the T-1081 decision to leave the count alone because it did not affect the verdict. |
| 839 | cannot be settled any more | Gate 5 records exits and a diff base but no matching execution transcript. Running on that base would miss the working changes. |
| 959 | choice | T-1109 gate 7 says the edits read neither calibration dimension. The follow-up retained the selftest observation for history only. |
| 961 | cannot be settled any more | Gate 9 offers the verifier's counts only. The missing builder control cannot be attributed to the builder from those counts. |
| 962 | gone | #299 is closed. The rollout table in team-operations-by-phase.md now has Owner, State and Review date. The evidence gap in evaluation-posture.md names the study, owner and review date. |
| 970 | choice | The T-1104 example uses text tags in capability-maturity.md. The verification note limits acceptance to the documented example. No historical monochrome render is claimed. |
| 984 | gone | The T-1144 release entry raised the budget to 2,200 characters and included the embedded-app wording. |
| 989 | choice | Without a project, verify.mjs printed a reason, outstanding command and unverified status. The loader and skill define that skip. The note records no action on environment details. See F. |
| 1023 | cannot be settled any more | The note records empty output. No matching checkpoint identifies the controls audited. |
| 1103 | cannot be settled any more | The recording note gives a test total and replay reference. Neither recovers the missing builder record at review time. |
| 1223 | cannot be settled any more | Step 7 of embedded-frames.md separates installed-host checks from fixtures. No app build or host session was recorded. See F. |
| 1360 | gone | The real December 19 JSON built successfully. Chromium reported 390 px document width at a 390 px viewport in both themes. See C. |
| 1428 | gone | The claim-post case passed. It distinguishes unrelated HTTP 422, a lost response with a retained reservation, and collision on retry. Recovery is explicit. |
| 1498 | cannot be settled any more | The note actually records a Chromium fixture pass at two scales. It lacks native permission and toolbar observations. See F. |
| 1499 | cannot be settled any more | The empty deviations result belongs to that build. No tracked per-attempt audit establishes why it was empty. |
| 1509 | cannot be settled any more | The diff base survives but the packaging output and uncommitted tree used for the check do not. |
| 1585 | choice | check-fit-browser.mjs accepts either an open desktop menu or a step. Mobile emulation must step. fit.md explains the macOS behavior. See G. |
| 1820 | cannot be settled any more | Both commits 785ad7a6f and 9f2e3e4b2 exist. No timestamped report establishes the checkout when the statement was made. |
| 1849 | cannot be settled any more | The addendum was the only cited control for partSelector. The tracked tree has no corresponding red-runs log. |
| 1854 | choice | The archaeology and comparison references still lack the requested cross-links. The note explicitly separates the context suggestion from required criteria. |
| 1915 | cannot be settled any more | A reference to a selftest does not identify which failing output the author observed. The original factory report is absent. |
| 1927 | cannot be settled any more | The hook now derives a fallback through wtroot.py. The old cached hook and the prefix passed by that session are absent. |
| 1942 | cannot be settled any more | This refusal named a sibling root. The hook also honors an environment override. Its effective value in that verifier is unavailable. |
| 2159 | gone | Today's loosened.py reported no sign on the actual T-1305 move of FIELDS and AGENTS into lane_opening.py and lane_shared.py. |
| 2229 | fault today | In a bare clone with the main checkout named z, opening `a` targeted main. Opening `b` then targeted lane/a. |
| 2370 | gone | After setup --init --local with typed settings, fanout.py cover on main committed only the ledger under docs/work on both backends. roots.ledgers selects that destination. |
| 2522 | choice | The trial note explicitly records a no-install instruction. The unrun checks remain unverified. See F and G for current substitutes. |
| 2523 | cannot be settled any more | The note calls the public attachments pending. No approved pair is identified. Private trial output cannot establish publication approval. |
| 2529 | cannot be settled any more | The note predates the first full rehearsal. The workflow pins Node 22. A later run cannot verify the original wrapper trial. See G. |
| 2548 | cannot be settled any more | The note asks for a naming decision. No approval is attached. Finding a name in public text would not establish consent. |
| 2549 | cannot be settled any more | The media note lists limitations but gives no acceptance decision for that build. |
| 2586 | cannot be settled any more | The note refers to earlier authorization without its terms. A cost record cannot establish the approved scope. |
| 2638 | cannot be settled any more | There is no contemporaneous request trace. Replaying outbound traffic would not recover it. |
| 2639 | cannot be settled any more | The stated analytics limits have no recorded owner acceptance in the note or standing decisions. |
| 2654 | cannot be settled any more | The note explicitly leaves clean installation unverified. No pinned installation transcript accompanies it. |
| 2655 | cannot be settled any more | The note leaves acceptance of the outstanding checks to the owner. No decision for that trial is recorded. |

## Scratch reproductions

Run from the repository root at the assessed revision with local Git identity configured. The lane fixture uses a disposable local origin. The digest case needs Git history.

```bash
python3 -B - <<'PY'
import os, sys, tempfile, json, subprocess as sp
from pathlib import Path
s = Path('plugins/sdlc/scripts').resolve()
sys.path.insert(0, str(s))
from lanes_tests.fixtures import Fixture, area_fixture
os.environ['GIT_ALLOW_PROTOCOL'] = 'file'
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    t = area_fixture(s/'lanes.py', root, 'area', 'area: src alone')
    print(2228, t.lanes('list'), t.lanes('open', 'a', '--kind', 'live'))
    t = Fixture(root, s/'lanes.py', 'bare')
    bare = root/'.bare'
    t.g('clone', '-q', '--bare', str(t.top), str(bare))
    t.g('worktree', 'add', '-q', str(root/'z'), 'main', cwd=bare)
    for name in ['a','b']:
        rc, out = t.lanes('open', name, '--kind', 'live', cwd=root/'z')
        print(2229, rc, out.splitlines()[0].split('into ')[-1])
    skill = 'plugins/design/skills/ship-digest'
    archive = sp.check_output(['git','archive','809497d26^',skill+'/scripts',skill+'/assets',skill+'/references'])
    sp.run(['tar','x','-C',str(root)],input=archive,check=True)
    data = json.loads((s/'fixtures/digest-2026-12-19.json').read_text())
    data['releases'][0]['not_tested'] = ['example']
    (root/'input.json').write_text(json.dumps(data))
    for source in [root, Path.cwd()]:
        print(2671, sp.call(['node',source/skill/'scripts/build.mjs',root/'input.json',root/'page.html']))
PY
```

[V] The first pair returned 0 with empty output and 1 with “it names no path”. The next pair printed main then lane/a. The old builder exited 1 with “unknown key not_tested”. The new one exited 0.

### C · Worksheet, grid name, radio keys and digest

Run with Node and Playwright available to require. This uses bundled Chromium by default. I used system Chromium 156 via the CHROMIUM environment setting. For nonoun-author, repeat with ENGINE=firefox and ENGINE=webkit before the node command for 2196 and 2245. Compare Tab focus, then ArrowRight with focus placed on the checked radio.

```bash
node - <<'JS'
const fs=require('node:fs'), run=require('node:child_process').execFileSync
const dir=fs.mkdtempSync(require('node:path').join(require('node:os').tmpdir(),'notes-'))
const engine=process.env.ENGINE||'chromium'
const skill='./plugins/design/skills/'
;(async()=>{
  const b=await require('playwright')[engine].launch(engine==='chromium'?{executablePath:process.env.CHROMIUM}:{})
  try {
    const w=skill+'fill-worksheet/', d=JSON.parse(fs.readFileSync(w+'assets/demo.worksheet.json'))
    for(const name of ['ok','replaceChildren']){
      d.templates['project-card'].html='<form data-value><input name="'+name+'"></form>'
      fs.writeFileSync(dir+'/w.json',JSON.stringify(d))
      run('node',[w+'scripts/build.mjs',dir+'/w.json',dir+'/w.html'])
      const p=await b.newPage()
      p.on('pageerror',e=>console.log(2483,name,e.message))
      await p.setContent(fs.readFileSync(dir+'/w.html','utf8'))
      console.log(name,p.frames().length)
    }
    const p=await b.newPage({viewport:{width:390,height:800}})
    const {keep,reader,look}=await import(skill+'ui-anatomy/scripts/page-rules.mjs')
    await p.evaluate(keep)
    await p.evaluate(reader)
    await p.setContent('<table role="grid" summary="Sales"><tr><td>x</td></tr></table>')
    console.log(2245,await p.locator('body').ariaSnapshot(),await p.evaluate(look,['popup-name']))
    await p.setContent('<button>Before</button><input type=radio name=r id=a checked><input type=radio name=r id=b><button>After</button>')
    await p.locator('button').first().focus()
    await p.keyboard.press('Tab')
    console.log(2196,await p.evaluate(()=>document.activeElement.outerHTML))
    await p.focus('#a')
    await p.keyboard.press('ArrowRight')
    console.log(await p.evaluate(()=>[document.activeElement.id,document.querySelector(':checked').id]))
    run('node',[skill+'ship-digest/scripts/build.mjs','plugins/sdlc/scripts/fixtures/digest-2026-12-19.json',dir+'/d.html'])
    await p.setContent(fs.readFileSync(dir+'/d.html','utf8'))
    for(const colorScheme of ['light','dark']){
      await p.emulateMedia({colorScheme})
      console.log(1360,colorScheme,await p.evaluate(()=>document.documentElement.scrollWidth))
    }
  } finally { await b.close() }
})()
JS
```

[V] Both worksheet builds loaded two frames. The second logged “replaceChildren is not a function”. In Chromium, Tab reached a and ArrowRight moved focus and selection to b. Only Chromium was measured.

## Additional checks and host handoff

[V] These commands passed. The last compares the original move using the current detector.

```bash
python3 -B plugins/sdlc/scripts/redck.py selftest
python3 -B plugins/sdlc/scripts/ticket_issues.py selftest --no-mutants --case claim-post
python3 -B plugins/sdlc/scripts/loosened.py signs 7e6ffb846^ 7e6ffb846
```

[U] Remaining host checks for nonoun-author follow. Use a disposable checkout with Playwright and its browsers installed at the root. No paid call, native host, Mac, Firefox, WebKit or release run was used here.

### A · Probe on both engines (1848)

```bash
node plugins/design/skills/ui-design-system/scripts/probe.mjs node_modules/playwright/index.mjs firefox
node plugins/design/skills/ui-design-system/scripts/probe.mjs node_modules/playwright/index.mjs webkit
```

### B · Installed design plugin, paid host (2080)

Inspect the Glob argument and whether it finds the named designer in the installed plugin.

```bash
claude --agent design:design-reviewer --verbose --output-format stream-json -p 'Use Dieter Rams to review docs/README.md. List the designers with Glob first. Report whether the plugin directory resolved.'
```

### D · Browser checks for documented choices (2397, 2485, 2501)

These are the repository checks. For the specific offsets and intermediate width, use the measurements described in the table. The specimen used a file with TrueType signature and four zero bytes as the failed font.

```bash
node plugins/design/skills/ui-iconographer/scripts/check-type-specimen.mjs .
node plugins/design/skills/fill-worksheet/scripts/check.mjs .
node plugins/design/skills/ui-geometry/scripts/check-conditions-browser.mjs --playwright .
```

### E · Local WebKit counter (2633)

Count only requests to /hit. This synthetic page sends no external requests.

```bash
node - <<'JS'
let hits=0
const server=require('node:http').createServer((q,r)=>{
  if(q.url==='/hit') { hits++; return r.end('ok') }
  if(q.url==='/worker.js') {
    r.setHeader('Content-Type','text/javascript')
    return r.end("onconnect=e=>{const p=e.ports[0];p.onmessage=()=>fetch('/hit')}")
  }
  r.setHeader('Content-Type','text/html')
  r.end('<button onclick="w.port.postMessage(1)">Send</button><script>const w=new SharedWorker("/worker.js")</script>')
}).listen(0,'127.0.0.1',()=>{
  const child=require('node:child_process').spawn('node',['plugins/design/skills/ui-design-system/scripts/press.mjs',
    'http://127.0.0.1:'+server.address().port,'--playwright','.','--engine','webkit'],{stdio:'inherit'})
  child.on('exit',()=>{console.log({hits});server.close()})
})
JS
```

### F · Browser fixtures (989, 1223, 1498, 2522)

The first command exercises the skip. For a real installed host, follow [step 7](../../plugins/dev-tools/skills/browser-extension-verify/references/embedded-frames.md) and click the toolbar control manually. No CLI supplies a native permission decision.

```bash
node plugins/dev-tools/skills/browser-extension-verify/scripts/verify.mjs
node plugins/dev-tools/skills/browser-extension-verify/scripts/verify.mjs .
node plugins/dev-tools/skills/browser-extension-verify/scripts/verify-frames.mjs .
```

### G · macOS keyboard and release host (1585, 2522, 2529)

Use Node 22 for the release rehearsal. It runs the full suites. Neither command can certify a prior trial.

```bash
node plugins/design/skills/ui-geometry/scripts/check-fit-browser.mjs compact --playwright .
python3 scripts/release-check-local.py
```
