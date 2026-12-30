---
doc-type: report
---

# Six landing checks, 30 December 2026

[V] Four of the six [open notes](2026-12-30-open-notes-sdlc.md) reproduced at `3d961426e`. Manual merges bypassed checks in two experiments. An interruption blocked a legitimate retry. One test missed a planted fault. The moved table and partial registration checks both caught their faults.

The numbers below refer to [the original notes](../work/NOTES.md). Each proposed ticket names files under [the SDLC scripts directory](../../plugins/sdlc/scripts/). The proposals are untested [U].

## 2260 · Real · Manual conflict resolution

[V] With path claims enabled, each first `finish` stopped on one conflict. I committed only the conflicted file in the integration tree. Each retry reported the file, skipped the land step and exited 0 without approval.

- A single line `<<<<<<< left` reached main.
- Both parents had two assertions. Keeping just their common assertion reached main. Comparing old and new main with `loosened.py signs` exited 1 and reported two cases reduced to one.

Proposed ticket — Check manual resolutions before settling. Change [lane_landing.py](../../plugins/sdlc/scripts/lane_landing.py) and [landing tests](../../plugins/sdlc/scripts/lanes_tests/landing.py). Refuse the marker, require approval for the lost case, and keep main fixed on either refusal. Accept a clean resolution with both checks.

## 2261 · Real · Protected gate conflict

[V] A conflict in the protected gate stopped `finish` before it made an integration tree. I created that worktree at main on the expected branch and merged the lane there. Main's gate rejected the added file with exit 1. I resolved the conflict with `echo ok`. With both tips in the integration branch, the retry skipped the land step and installed that gate on main without approval.

Proposed ticket — Run main's protected checks on the actual manual resolution. Change the same two files as 2260. Reject this merge before main moves. Preserve the approval route and run the resolved gate after the original passes. A passing original and failing replacement must still stop.

## 2327 · Real · Interrupted landing

[V] The lane and main changed one union file. Main also had a stale roadmap. After the automatic merge regenerated it, I exited with code 71 before recording any commits. The unmodified retry treated the merge as manual, reported an extra roadmap change and exited 1. Main stayed fixed. In a control where only the close changed the roadmap, the retry succeeded. To repeat that control, seed the stale roadmap in `more` before opening the lane. Omit it from the main commit and expect the retry to exit 0.

Proposed ticket — Recover interrupted automatic merges in the same two files as 2260. Reproduce the expected merge and generated output before trusting an unrecorded commit. Accept the exact regenerated roadmap on retry. Keep rejecting arbitrary extra edits, including a hand-edited roadmap.

## 2073 · Real · Test coverage of the first gate

[V] I allowed reuse only in the first gate, which restores main's script over merged code. All four existing no-ticket examples still passed. None reused a result. The two seeded trees omit either the new file or main's gate.

[V] I ran the original gate after adding one file, then changed only the gate. An external flag made a fresh run fail. The shipped code stopped with exit 1. The mutant reused the matching result and landed with exit 0.

Proposed ticket — Add this matching-tree example to `case_checks_no_ticket` in the landing tests. Require a fresh refusal with main unchanged. Include a fault row that permits reuse only in `main_checks` and fails this example. Preserve normal gate reuse.

## 2143 · Not real · Moved removal tests

[V] I moved the entire `NOTES_MUTANTS` table to [the test package](../../plugins/sdlc/scripts/lanes_tests/__init__.py), preserving its name and importing it at the original call. Listing still passed. [loosened.py](../../plugins/sdlc/scripts/loosened.py) reported no sign for the move. Deleting only the last row there kept the list valid but triggered sign a, exit 1. This checks a direct import, leaving aliases outside the finding.

## 2144 · Not real · Partial registration

[V] I restored both modules and skipped the last area in the registration loop. `lanes.py selftest --list` exited 1. The reach check found six unreachable functions, including `case_status`. The unmodified loop listed cases successfully. This covers omission of a whole area with unique case functions.

## Reproduction

Run this block from a checkout containing the pinned commit with Python 3.12 and Git 2.56.1. Leave assertions enabled. Only the archive reads project files. All experiments use disposable copies, generated fixtures and file-only Git transport. The fixture's origin is a local bare repository. The verdicts are fixture inputs. No live reviewer took part in a landing.

```bash
python3 -B - <<'PY'
import os, subprocess as sp, sys, tempfile, tarfile, io
from pathlib import Path
tmp = tempfile.TemporaryDirectory()
base = Path(tmp.name).resolve()
sha = '3d961426ecfdba27e9c2edaa724835c31697e97d'
data = sp.check_output(['git','archive',sha,'plugins/sdlc/scripts'])
os.chdir(base)
tarfile.open(fileobj=io.BytesIO(data)).extractall(filter='data')
s = base/'plugins/sdlc/scripts'
for k in list(os.environ):
    if k.startswith(('GIT_', 'SDLC_', 'GH_')):
        del os.environ[k]
os.environ.pop('PYTHONDONTWRITEBYTECODE', None)
os.environ.update(HOME=str(base), GIT_CONFIG_NOSYSTEM='1', GIT_ALLOW_PROTOCOL='file',
    GIT_AUTHOR_NAME='Fixture', GIT_AUTHOR_EMAIL='a@example.org',
    GIT_COMMITTER_NAME='Fixture', GIT_COMMITTER_EMAIL='a@example.org',
    PYTHONPATH=str(s), SDLC_GATE_DIR=str(base/'slots'), PYTHONPYCACHEPREFIX=str(base/'cache'))
sys.path.insert(0, str(s))
from lanes_tests.landing import hand_merge, judge, finish_fixture, FIN_ENV, case_checks_no_ticket
script, mod = s/'lanes.py', s/'lane_landing.py'
original = mod.read_text()

def setup(name, file, lane, main, *cfg, gate='true', extra={}):
    t, leaf, tree, b = finish_fixture(script, base, name, verdict=None, gate=gate,
        config=('write_areas: on', *cfg), body=f'\n- Files: `fin.txt`, `fin2.txt`, `{file}`\n',
        more={file:'base\n'})
    t.write({file:lane}, cwd=tree)
    t.g('add','-A',cwd=tree)
    t.commit('lane',cwd=tree)
    judge(t,script,tree,b)('verifier-L2')
    t.commit('main',{file:main,**extra})
    at = tree.parent/'finish'/leaf/'integration'
    return t, b, at, lambda: t.lanes('finish',leaf,env=FIN_ENV)

for name, file, main, lane, result in [
    ('marker','c.txt','a\n','b\n','<<<<<<< left\n'),
    ('weak','test_a.py','assert 1\nassert 2\n','assert 1\nassert 3\n','assert 1\n'),
    ('gate','gate.sh','test ! -e fin.txt\n','echo lane\n','echo ok\n')]:
    opt = ['gate_files: gate.sh'] if name=='gate' else []
    t,b,at,fin = setup(name,file,lane,main,*opt,gate='bash gate.sh' if opt else 'true')
    old = t.g('rev-parse','main')
    rc,text = fin()
    print(name,rc,at.exists())
    assert rc == 1 and 'conflict' in text and at.exists() == (name!='gate')
    if opt:
        t.g('worktree','add','-b','finish/'+at.parent.name,str(at),'main')
    hand_merge(t,at,b,{file:result},conflicts=file)
    if opt:
        assert sp.run(['bash','-c',main],cwd=at).returncode==1
    rc,text = fin()
    assert rc == 0 and t.g('show','main:'+file)==result.strip(), text
    print(name,rc,t.g('show','main:'+file))
    if name=='weak':
        assert sp.run([sys.executable,s/'loosened.py','signs',old,'main'],cwd=t.top).returncode==1

t,b,at,fin = setup('crash','c.txt','lane\n','main\n','merge_union: c.txt',
                    extra={'.sdlc/roadmap.md':'stale\n'})
mod.write_text(original.replace('    got = step()\n','    got = step()\n    if got.returncode == 0: os._exit(71)\n'))
old = t.g('rev-parse','main')
assert fin()[0]==71 and not (at.parent/'commits').exists()
mod.write_text(original)
rc,text=fin()
assert rc==1 and 'also changes .sdlc/roadmap.md' in text and old==t.g('rev-parse','main'),text
print('crash',rc,'roadmap blocked')

from lanes_tests.fixtures import Fixture
def exact(source):
    mod.write_text(source)
    t=Fixture(base,script,'exact')
    flag=t.dir/'stop'
    t.commit('seed',{'.gitignore':'.sdlc/runtime/\n','.sdlc/config':'land_gate: bash gate.sh\ngate_files: gate.sh\n',
                     'gate.sh':f'echo checking\ntest ! -f "{flag}"\n'})
    leaf,tree,_=t.open('live',None,'--kind','integration')
    t.work(tree,{'more.txt':'x\n'})
    sp.run([sys.executable,s/'gate_lock.py','run','--slots','0','--receipt',t.dir/'copy.json',
            '--','bash','-c','bash gate.sh'],cwd=tree,check=True)
    flag.touch()
    t.work(tree,{'gate.sh':'echo lane\n'})
    rc,text=t.lanes('finish',leaf,'--no-ticket',env=FIN_ENV)
    print('exact',rc)
    if source==original:
        assert rc==1 and "main's own checks refused" in text
    else:
        assert rc==0 and (tree.parent/'hit').exists()
call = 'rc, text = run_gate(d, gate, tree, log)'
mutant = """if gate_receipt.reuse(tree, [gate]):
                (home.parent.parent / 'hit').touch()
                rc, text = 0, 'green'
            else:
                """+call
assert original.count(call)==1
bad=original.replace(call,mutant)
mod.write_text(bad)
assert case_checks_no_ticket(script,base)==[] and not list(base.rglob('hit'))
exact(original)
exact(bad)
mod.write_text(original)

def invoke(*args, cwd=base):
    p=sp.run(args,cwd=cwd,text=True,capture_output=True)
    print(p.returncode,(p.stderr+p.stdout).splitlines()[0])
    return p.returncode

a=s/'lanes_tests/landing.py'
i=s/'lanes_tests/__init__.py'
x,y=a.read_text(),i.read_text()
def snapshot():
    sp.run(['git','add','plugins'],check=True)
    sp.run(['git','commit','-qm','snapshot'],check=True)
sp.run(['git','init','-q','-b','main'],check=True)
snapshot()
table=x[x.index('NOTES_MUTANTS ='):x.index('REWRITTEN_MUTANTS =')]
a.write_text(x.replace(table,'').replace('        each_mutant(NOTES_MUTANTS)','        from lanes_tests import NOTES_MUTANTS\n        each_mutant(NOTES_MUTANTS)'))
i.write_text(y+'\nfrom lanes_tests.landing import case_ticket_notes\n'+table)
snapshot()
assert invoke(sys.executable,script,'selftest','--list')==0
assert invoke(sys.executable,s/'loosened.py','signs','HEAD^','HEAD')==0
i.write_text(i.read_text().split("    ('NOTES-EVENT',")[0]+')\n')
snapshot()
assert invoke(sys.executable,script,'selftest','--list')==0
assert invoke(sys.executable,s/'loosened.py','signs','HEAD^','HEAD')==1
a.write_text(x)
i.write_text(y.replace('for area in AREAS:\n','for area in AREAS[:-1]:\n'))
assert invoke(sys.executable,script,'selftest','--list')==1
i.write_text(y)
PY
```
