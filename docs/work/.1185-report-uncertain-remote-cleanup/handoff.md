---
id: T-1185
issue: 495
title: "bug: sdlc: report failed or uncertain remote reservation cleanup accurately"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1185-t1185
worktree: ../nonoun-work.worktrees/T-1185-t1185
from: T-1181
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Report a remote reservation as released only when the result supports that conclusion. Give the operator an ownership-safe recovery path when the remote outcome is uncertain.

## Context
Follow-up to #381 (T-1181) and the [verification notes](https://github.com/kimgranlund/nonoun-work/blob/cdf3cad7d33ebc1378bcd34af009636a72527c95/docs/work/NOTES.md#L1403-L1406). The failure occurs while closing a parent with a follow-up.

[delete_ref](https://github.com/kimgranlund/nonoun-work/blob/cdf3cad7d33ebc1378bcd34af009636a72527c95/plugins/sdlc/scripts/ticket_issues.py#L164-L170) suppresses every HTTP 422, including a rejection unrelated to absence. In a second case the fake service persisted the reservation, then returned a 502. [cmd_close](https://github.com/kimgranlund/nonoun-work/blob/cdf3cad7d33ebc1378bcd34af009636a72527c95/plugins/sdlc/scripts/tickets.py#L4892-L4923) marked the remote ref as uncreated and reported the ID released. This was reproduced with controlled responses. The frequency on live GitHub is unknown.

## Repro
Run the embedded probe from the root of `v1.0.70` with Python 3 and Git. Each case uses a fresh temporary repository and fake `gh`. Compare the final `refs.json` state printed by the probe to the close diagnostic. The 422 case is a simulated refusal distinct from `Reference does not exist`. The 502 case simulates loss of a successful POST response.

<details>
<summary>Standalone reproduction from the repository root</summary>

```sh
python3 -B - <<'PY'
"""From a trusted clone run python3 -B probe-remote.py. Only a temporary fake gh is used."""
import os,sys,tempfile,subprocess,shutil,json
from pathlib import Path
scripts=Path('plugins/sdlc/scripts').resolve()
sys.path.insert(0,str(scripts))
from ticket_issues import FAKE_GH, set_value
hook="""
if os.path.exists(os.path.join(d,'armed')):
    mode=os.environ['WINDOW']
    if method=='POST' and rest=='/git/refs':
        ref=body['ref']
        if mode=='lost-response':
            refs[ref]=body['sha']
            save('refs.json',refs)
            die('gh: Bad Gateway (HTTP 502)')
        else:
            issues[0]['body']+='\\n## Implementation plan\\nRESERVATION-EDIT\\n'
            save('issues.json',issues)
    if method=='DELETE' and mode.startswith('delete-'):
        die('gh: request refused (HTTP '+mode[-3:]+')')
"""
for mode in ('control','delete-403','delete-422','lost-response'):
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
    assert r.returncode==1 and item['state']=='open', (r.stdout,r.stderr)
    refs=json.loads((d/'refs.json').read_text())
    assert 'refs/sdlc/claims/T-0001' in refs
    remote={k:v[:6] for k,v in refs.items() if '/ids/' in k and not k.endswith('0001')}
    print(mode,'exit',r.returncode,'parent open and claimed','remaining remote',remote,flush=True)
    print(r.stderr.splitlines()[-1],flush=True)
PY
```

</details>

## Expected
Confirmed cleanup reports success. A rejected delete reports the retained ref. A possibly successful POST reports an unknown remote outcome and gives a read-only inspection step. Preserve the claim and avoid deleting anything whose ownership is uncertain.

## Actual
| Injected outcome | Remote ref remains | Current message |
|---|---|---|
| Successful DELETE | No | `released T-0002` |
| DELETE refused with 403 | Yes | `cleanup failed` with the ref |
| DELETE refused with unrelated 422 | Yes | `released T-0002` |
| POST persisted, response lost with 502 | Yes | `released T-0002` |

The last two messages are incorrect.

## Acceptance criteria
- [ ] The success control and confirmed absence remain idempotent. A rejected DELETE, including a non-absence 422, surfaces the actual failure and exact ref.
- [ ] A lost POST response produces an explicit unknown result and an ownership-safe inspection step. No unconfirmed remote ref is deleted or described as released.
- [ ] All refusal paths keep the parent open and claimed with its plan, local handoff and peer reservations intact. A reconciled retry produces one follow-up and one Outcome.

## Implementation plan

### Step 1: Distinguish confirmed release, failure and unknown ownership
level: L2

#### Do
1. Add fake-store tests in `plugins/sdlc/scripts/ticket_issues.py` for the four cases below, explicit missing-ref responses and a genuine peer collision. Assert on the stored refs, request trace and user-visible diagnostic together.
2. Narrow the error handling in `delete_ref` to confirmed absence. Preserve enough information about a failed reservation request to distinguish rejection from an ambiguous POST. Check the shared claim and release callers for compatibility.
3. In `plugins/sdlc/scripts/tickets.py`, track the remote result separately from local cleanup. Name the ID and remote ref on failure or uncertainty. Provide a read-only lookup and explain how to verify ownership before any manual action. The shared branch SHA alone cannot establish ownership. Keep the parent guard intact and update the [issue-store recovery guidance](https://github.com/kimgranlund/nonoun-work/blob/cdf3cad7d33ebc1378bcd34af009636a72527c95/docs/specs/doc-standards/work-items.md#L56-L59).

#### Verification
- Capture the tested SHA and before/after matrix. Ensure that a 502 after persistence triggers neither a speculative DELETE nor a success message. Inject an unrelated 422 and confirm the retained ref is identified. Disable the new checks in a disposable copy and show the false success is detected.
- Run `python3 -B plugins/sdlc/scripts/ticket_issues.py selftest`, `python3 -B plugins/sdlc/scripts/tickets.py selftest` and `git diff --check`. Recheck the two-worktree ownership case after integrating the P2 fix.

## Constraints
Use only disposable repositories and fake GitHub responses for these tests. Preserve local reservation ownership guarantees. Coordinate with the P2 fix because both touch cleanup in `cmd_close`. Avoid automatic deletion when ownership cannot be proved.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 9a369dca2ecc
- Changed: see commits
- Commits: dc21a34 T-1185: report an uncertain remote id cleanup instead of claiming a release; 2686245 T-1185: record lane T-1185-t1185
- Check: 1 Success control and confirmed absence stay idempotent; a rejected DELETE, a non-absence 422 inclu...: pass
- Check: 2 A lost POST response gives an explicit unknown result and a read-only inspection step; no unconfi...: pass
- Check: 3 All refusal paths keep the parent open and claimed with plan, local handoff and peer reservations...: pass
- Check: 4 Verification commands (`ticket_issues.py selftest`, `tickets.py selftest`, `git diff --check`): pass
- Follow-up: decide: plugins/sdlc/scripts/tickets.py:2720: claim DELETE probe on release... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/tickets.py:5010: the same probe on the last... -> notes.md
- Follow-up: decide: decide: give release and the last close step the same ref-naming... -> notes.md
- Follow-up: decide: decide: the solo report also lists create_ref reading any 422 as... -> notes.md
