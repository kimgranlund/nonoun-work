---
id: T-1184
issue: 494
title: "bug: sdlc: preserve another worktree’s ID when close rolls back"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1184-t1184
worktree: ../nonoun-work.worktrees/T-1184-t1184
from: T-1181
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Release each local follow-up reservation once. Preserve a replacement acquired by another worktree and report a failed local release before trying another ID.

## Context
Follow-up to #381 (T-1181), acceptance criterion 2. This blocks final sign-off. The parent edit guard works. The regression is in local cleanup after a remote reservation failure.

[remote_id](https://github.com/kimgranlund/nonoun-work/blob/cdf3cad7d33ebc1378bcd34af009636a72527c95/plugins/sdlc/scripts/tickets.py#L4035-L4048) deletes the local ref on failure and raises. [cmd_close](https://github.com/kimgranlund/nonoun-work/blob/cdf3cad7d33ebc1378bcd34af009636a72527c95/plugins/sdlc/scripts/tickets.py#L4892-L4923) still tracks it as owned. [unreserve](https://github.com/kimgranlund/nonoun-work/blob/cdf3cad7d33ebc1378bcd34af009636a72527c95/plugins/sdlc/scripts/tickets.py#L4051-L4064) checks existence and deletes by name, so a second worktree can lose a replacement it acquired between those deletes. On an ID collision, the first delete’s return code is ignored and the attempt drops the ID from tracking. A forced local delete failure left a stale local ref without a warning.

## Repro
Run the standalone probe in a trusted clone at `v1.0.70` with Python 3 and Git supporting `reference-transaction` hooks. Compare `v1.0.69`. The probe uses a temporary repository, two worktrees and fake `gh`. A simulated 403 rejects the remote reservation. Immediately after the local delete commits, the second worktree acquires the same name using a create-only update. Compare its object ID with the final ref. Both versions correctly refuse the parent close.

<details>
<summary>Standalone reproduction from the repository root</summary>

```sh
python3 -B - <<'PY'
"""From a trusted clone run python3 -B probe-peer.py. Only a temporary fake gh is used."""
import os,sys,tempfile,subprocess,shutil,json
from pathlib import Path
scripts=Path('plugins/sdlc/scripts').resolve()
sys.path.insert(0,str(scripts))
from ticket_issues import FAKE_GH, set_value
hook="""
if os.path.exists(os.path.join(d,'armed')) and method=='POST' and rest=='/git/refs':
    die('gh: refused (HTTP 403)')
"""
# The committed hook simulates the second worker exactly after a delete completes.
peer_hook="""#!/usr/bin/env python3
import os,subprocess,sys
from pathlib import Path
d=Path(os.environ['FAKE_GH_DIR'])
ref='refs/sdlc/ids/T-0002'
if sys.argv[1]=='committed':
    for line in sys.stdin:
        old,new,key=line.split()
        if key!=ref or new.strip('0'): continue
        with (d/'events').open('a') as f:print('deleted',old,file=f)
        if not (d/'reacquired').exists():
            peer=['git','-C',str(d/'peer')]
            env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
            blob=subprocess.check_output(peer+['hash-object','-w','--stdin'],env=env,input=b'worker B').decode().strip()
            subprocess.run(peer+['update-ref',ref,blob,''],env=env,check=True)
            (d/'reacquired').write_text(blob)
"""
for mode in ('reacquire',):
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
    subprocess.run(['git','-C',td,'-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','base','--allow-empty'],env=env,check=True)
    subprocess.run(['git','-C',td,'worktree','add','--quiet','--detach',str(d/'peer'),'HEAD'],env=env,check=True)
    hook_file=d/'.git/hooks/reference-transaction'
    hook_file.parent.mkdir(exist_ok=True)
    hook_file.write_text(peer_hook)
    hook_file.chmod(0o755)
    subprocess.run(['git','-C',td,'config','core.hooksPath',str(hook_file.parent)],env=env,check=True)
    (d/'armed').touch()
    r=run(*args,'--ticket','1','--expect',digest)
    item=json.loads((d/'issues.json').read_text())[0]
    assert r.returncode==1 and item['state']=='open', (r.stdout,r.stderr)
    refs=json.loads((d/'refs.json').read_text())
    assert 'refs/sdlc/claims/T-0001' in refs
    ref='refs/sdlc/ids/T-0002'
    blob=(d/'reacquired').read_text()
    actual=subprocess.run(['git','-C',str(d/'peer'),'rev-parse','--verify','-q',ref],capture_output=True,text=True).stdout.strip()
    print("local deletions",len((d/"events").read_text().splitlines()))
    print('peer wrote',blob,'current ref',actual or 'missing','peer survived',actual==blob)
    print('close exit',r.returncode,'state',item['state'],r.stderr.splitlines()[-1])
PY
```

</details>

## Expected
The parent stays open and claimed. The original local reservation is released once. The peer’s replacement remains at the object ID it wrote.

## Actual
| Revision | Local deletions | Peer reservation |
|---|---:|---|
| v1.0.69 | 1 | Preserved |
| v1.0.70 | 2 | Missing |

The release printed `current ref missing peer survived False`. The peer had successfully written its object.

## Acceptance criteria
- [ ] The two-worktree reproduction shows one deletion and `peer survived True`. A failed attempt cannot delete a replacement reservation.
- [ ] When local cleanup fails after a remote collision, close reports the exact local ref and safe recovery steps. It keeps the peer’s remote ID and stops before reserving another ID or publishing anything.
- [ ] Existing new-ticket, collision, preview, failed-read, plan preservation and clean retry cases still pass.

## Implementation plan

### Step 1: Give local cleanup a single owner
level: L2

#### Do
1. Add deterministic regression cases in `plugins/sdlc/scripts/ticket_issues.py`. Use the interleaving below. In a second case pre-reserve the next remote ID for a peer, force local `git update-ref -d` for that ID to fail, and inspect the local refs, fake API trace, claim and diagnostics.
2. In `plugins/sdlc/scripts/tickets.py`, give one path responsibility for retiring each local reservation. Retain the expected object ID established at creation and use a checked conditional Git deletion. Remove a released entry from tracking before any later unwind. A name lookup alone cannot establish ownership. Preserve the shared `cmd_new` failure behavior.
3. On collision, advance only after confirmed cleanup. On a failed release, preserve the peer, name the affected ref and explain how to verify ownership before retrying. Keep the final parent reread immediately before publication. Update the [issue-store contract](https://github.com/kimgranlund/nonoun-work/blob/cdf3cad7d33ebc1378bcd34af009636a72527c95/docs/specs/doc-standards/work-items.md#L56-L59) for local recovery.

#### Verification
- Record the baseline and candidate SHAs, deletion count, peer object ID and final ref. Assert no parent PATCH, child issue POST or archive on refusal. Force a local deletion failure and verify no next-ID reservation. Restore the old double-delete path in an isolated copy and confirm the peer test catches it.
- Run `python3 -B plugins/sdlc/scripts/ticket_issues.py selftest`, `python3 -B plugins/sdlc/scripts/tickets.py selftest` and `git diff --check`. Verify that an ordinary retry still creates one follow-up and one Outcome.

## Constraints
Use disposable repositories and the fake issue store. Do not change live refs, existing tickets or the production parent-write sequence. Remote error classification is separate work. Coordinate edits to the shared close path.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: a06aced53827
- Changed: see commits
- Commits: 38ede8d T-1184: close releases local ID refs once, by compare-and-delete; dccc809 T-1184: record lane T-1184-t1184
- Check: 1 Two-worktree reproduction shows one deletion and `peer survived True`: pass
- Check: 2 Failed local cleanup after a remote collision: names the exact ref and recovery steps, keeps the ...: pass
- Check: 3 Existing new-ticket, collision, preview, failed-read, plan preservation and clean retry cases sti...: pass
- Follow-up: note: redck.py deviations printed no process deviation: line; no red... -> notes.md
- Follow-up: note: Both selftests ran in parallel and each took over 590 s of wall... -> notes.md
