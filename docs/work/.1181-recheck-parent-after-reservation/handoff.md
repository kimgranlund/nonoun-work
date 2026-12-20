---
id: T-1181
issue: 381
title: "bug: sdlc: preserve parent edits during follow-up ID reservation"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1181-t1181
worktree: ../nonoun-work.worktrees/T-1181-t1181
from: T-1178
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Stop a close that would overwrite a plan edited on GitHub while the builder reserves a follow-up ID. Keep the parent claim and allow a clean retry.

## Context
Follow-up to #378 (T-1178). This blocks final acceptance. The guard protects edits made before the last parent read. In [cmd_close](https://github.com/kimgranlund/nonoun-work/blob/34b1457d99fd00f2760a970e20b999c0992d831e/plugins/sdlc/scripts/tickets.py#L4869-L4892), a close with a follow-up can still perform three requests between that read and the body PATCH. The trace shows a repository GET, a default-branch GET and a ref POST. If the plan changes during reservation, the PATCH overwrites it. Read-back then sees the stale body that close just wrote. The [issue-store contract](https://github.com/kimgranlund/nonoun-work/blob/34b1457d99fd00f2760a970e20b999c0992d831e/docs/specs/doc-standards/work-items.md#L58-L59) describes a shorter window.

## Repro
From a disposable checkout of `34b1457d99fd00f2760a970e20b999c0992d831e`, run the probe below with Python 3 and Git. It uses `FAKE_GH` and temporary repositories. The first case edits the parent on the second issue read. The second edits it during the follow-up ref POST. Inspect the marker and request order in the output.

<details>
<summary>Standalone reproduction from the repository root</summary>

```sh
python3 -B - <<'PY'
"""From a trusted clone run python3 -B probe-reservation.py. Only a temporary fake gh is used."""
import os,sys,tempfile,subprocess,shutil,json
from pathlib import Path
scripts=Path('plugins/sdlc/scripts').resolve()
sys.path.insert(0,str(scripts))
from ticket_issues import FAKE_GH, set_value
hook="""
if os.path.exists(os.path.join(d,'armed')):
    early=os.environ['WINDOW']=='early'
    if (early and method=='GET' and rest=='/issues/1') or (not early and method=='POST' and rest=='/git/refs'):
        count=load('counter',0)+1
        save('counter',count)
        if count==(2 if early else 1):
            issues[0]['body']+='\\n## Implementation plan\\nREMOTE-EDIT-DURING-CLOSE\\n'
            save('issues.json',issues)
            save('injected',issues[0]['body'])
"""
for mode in ('early','reservation'):
 with tempfile.TemporaryDirectory() as td:
    d=Path(td)
    gh=d/'gh'
    gh.write_text(FAKE_GH.replace("if rest == '' and method == 'GET':",hook+"\nif rest == '' and method == 'GET':"))
    gh.chmod(0o755)
    env=dict(os.environ, PATH=td+os.pathsep+os.environ['PATH'],FAKE_GH_DIR=td,WINDOW=mode,SDLC_ALLOW_STALE_PLUGIN='1')
    assert shutil.which('gh',path=env['PATH'])==str(gh)
    subprocess.run(['git','init','-q',td],check=True,env=env)
    root=d/'.sdlc'
    root.mkdir()
    (root/'config').write_text('ticket_root: tickets\nticket_folders: numbered\nticket_store: github\nticket_repo: o/r\n')
    def run(*args):
        return subprocess.run([sys.executable,'-B',str(scripts/'tickets.py'),'--root',str(root),*args],cwd=td,env=env,capture_output=True,text=True)
    def ok(*args):
        r=run(*args)
        assert r.returncode==0,(r.stdout,r.stderr)
        return r.stdout
    ok('new','feature','alpha','Alpha ticket')
    h=root/'tickets/0001-alpha/handoff.md'
    h.write_text(set_value(h.read_text().split('\n## Goal')[0]+'\n## Goal\nGoal text.\n\n## Intent\n- Do: build it.\n- Non-goals: none.\n- Done when: it works.\n\n## Context\nContext text.\n\n## Constraints\nNone\n\n## Follow-ups\n- decide: Split the plan loader in two\n','status','ready'))
    ok('push','T-0001')
    ok('claim','T-0001','--by','bee')
    args=('close','0001-alpha','--reason','controlled test')
    digest=ok(*args,'--dry-run').split('expect ')[-1].split()[0]
    (d/'calls.log').write_text('')
    (d/'armed').touch()
    r=run(*args,'--ticket','1','--expect',digest)
    item=json.loads((d/'issues.json').read_text())[0]
    print(mode,'exit',r.returncode,'state',item['state'],'marker preserved','REMOTE-EDIT-DURING-CLOSE' in item['body'])
    print(r.stdout[:280],r.stderr[-240:])
    for s in (d/'calls.log').read_text().splitlines():
        a=json.loads(s)
        i=a.index('-X')
        print(*a[i+1:i+3])
    assert 'REMOTE-EDIT-DURING-CLOSE' in (d/'injected').read_text()
PY
```

</details>

## Expected
In both cases close stops with an actionable retry message. The newer plan survives, and the parent stays open and claimed. No follow-up, leaked reservation or archive remains.

## Actual
Both runs of the probe produced the same sequence.

```text
early exit 1 state open marker preserved True
reservation exit 0 state closed marker preserved False
```

## Acceptance criteria
- [ ] An edit during reservation or a failed final read stops publication before the parent PATCH. The parent, claim, local handoff and remote edit survive.
- [ ] Cleanup removes only reservations owned by this attempt. An existing ID held by another worker survives a collision.
- [ ] A clean retry preserves the new plan, creates one follow-up, records one Outcome, archives the matching handoff and releases the claim.

## Implementation plan

### Step 1: Recheck the parent immediately before publishing
level: L2

#### Do
1. Add failing coverage to `plugins/sdlc/scripts/ticket_issues.py` using the existing fake store. Inject the edit during the reservation POST and verify the marker was actually stored. Include a failed final read and an ID collision. Keep the earlier edit as a control.
2. In `plugins/sdlc/scripts/tickets.py`, retain the guard before reservation. Track successful local and remote reservations for this attempt. After all reservations and any collision retries, reread the parent immediately before the body PATCH. Compare with the guarded revision using the existing normalization. Do no intervening network work.
3. On a mismatch or failed final read, stop before publishing, unwind only this attempt’s reservations and preserve the claim. Report any cleanup failure explicitly with the affected ID and recovery steps. Keep the existing brief and single-Outcome read-back. Document retry behavior and the unavoidable final read/write window in `docs/specs/doc-standards/work-items.md`.

#### Verification
- Run the probe before and after. Verify the fake API trace, issue body, state, labels, refs and files. Require no parent PATCH or child issue POST on refusal. Retry once without interference and check the parent and child counts. Disabling the new check in a disposable copy must reproduce the loss.
- Run `python3 -B plugins/sdlc/scripts/ticket_issues.py selftest`, `python3 -B plugins/sdlc/scripts/tickets.py selftest` and `git diff --check`. Record the tested SHA, before/after result and retry evidence.

## Constraints
Use only temporary repositories and fake GitHub for reproduction and tests. Preserve preview behavior and file-store semantics. Keep the original claim and unrelated refs intact. This work can run independently of the Markdown fixture fix.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 9d34c38db5ed
- Changed: see commits
- Commits: 688ab07 T-1181: tickets.py close rereads the parent after follow-up ID reservation; 37ab09b T-1181: record lane T-1181-t1181
- Check: 1 An edit during reservation or a failed final read stops publication before the parent PATCH; the ...: pass
- Check: 2 Cleanup removes only reservations owned by this attempt; an ID held by another worker survives a ...: pass
- Check: 3 A clean retry preserves the new plan, creates one follow-up, records one Outcome, archives the ma...: pass
- Follow-up: decide: plugins/sdlc/scripts/tickets.py cmd_close, the unreserve failure... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/tickets.py cmd_close reservation loop: if... -> notes.md
