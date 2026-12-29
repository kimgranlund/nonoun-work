#!/usr/bin/env python3
"""Behavioral Codex-backend tests with a stub CLI; no model calls."""
import json
import os
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import codex_exec
import codex_roles
import order

ROOT = codex_roles.ROOT
# One deadline for every wait and child timeout, generous enough for a loaded host.
DEADLINE = 120
STUB = '''#!/usr/bin/env python3
import json, os, pathlib, subprocess, sys, time
args=sys.argv[1:]
prompt=sys.stdin.read()
prefix=pathlib.Path(os.environ['SDLC_TMP_WORKTREES'])
pathlib.Path(os.environ['PROBE']).write_text(json.dumps({'args':args,'prompt':prompt,'backend':os.environ.get('SDLC_BACKEND'),
 'add_dir_env':os.environ.get('SDLC_CODEX_ADD_DIR'), 'scope_token_env':os.environ.get('SDLC_CODEX_SCOPE_TOKEN'), 'tmp_prefix':str(prefix),
 'prefix_exists':prefix.is_dir(), 'prefix_entries':sorted(p.name for p in prefix.iterdir()) if prefix.is_dir() else None,
 'root_entries':sorted(p.name for p in prefix.parent.iterdir()) if prefix.parent.is_dir() else None}))
mode=os.environ.get('MODE','pass')
action=os.environ.get('SCOPE_ACTION')
if action=='scratch':
 (prefix/'nested').mkdir(); (prefix/'nested'/'own').write_text('own scratch')
 (prefix/'link').symlink_to(os.environ['FOREIGN_ROOT'],target_is_directory=True)
elif action=='worktree':
 subprocess.run(['git','worktree','add','-q','--detach',str(prefix/'registered'),'HEAD'],check=True)
 (prefix/'registered'/'sentinel').write_text('registered worktree must survive')
elif action in ('swap-root','swap-prefix'):
 source=prefix.parent if action=='swap-root' else prefix
 source.rename(source.with_name(source.name+'-original'))
 prefix.mkdir(parents=True)
 (prefix/'foreign').write_text('replacement must survive')
if mode=='timeout': time.sleep(600)
if mode=='exit': sys.exit(7)
if mode!='missing':
 text='## Map\\n- seed.txt:1: fixture\\n\\n## Entry points\\nseed.txt\\n\\n## Not found\\nNone'
 if mode=='bad': text='No required section'
 if mode=='verdict': text='## Verdict\\npass\\n\\n## Evidence\\nfixture'
 if mode=='build': text='## Status\\ndone\\n\\n## Changes\\nNone\\n\\n## Checks\\nfixture\\n\\n## Notes\\nNone'
 pathlib.Path(args[args.index('--output-last-message')+1]).write_text(text)
print(json.dumps({'type':'turn.completed','usage':{'input_tokens':10,'output_tokens':5}}))
'''


class CodexTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='sdlc native test ')
        self.base = Path(self.tmp.name)
        self.repo = self.base / 'project'; self.repo.mkdir()
        self.bin = self.base / 'bin'; self.bin.mkdir()
        for name, text in [('codex', STUB), ('claude', '#!/bin/sh\nexit 99\n')]:
            p = self.bin / name; p.write_text(text); p.chmod(0o755)
        self.env = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ['PATH'], SDLC_BACKEND='codex', SDLC_CODEX_TRANSPORT='exec', PROBE=str(self.base/'probe.json'))
        self.env.pop('SDLC_CODEX_ADD_DIR',None)
        self.env['GIT_CEILING_DIRECTORIES']=str(self.base.resolve().parent)
        for args in [('init', '-q'), ('config','user.email','test@example.invalid'), ('config','user.name','Test')]:
            self.git(*args)
        (self.repo/'seed.txt').write_text('seed=3\n')
        self.git('add','seed.txt'); self.git('commit','-qm','fixture')
        self.step = self.repo/'work'; self.step.mkdir()
        self.handoff = self.step/'handoff.md'; self.handoff.write_text('## Goal\nLocate seed.\n')

    @property
    def rec(self):
        """The records dir of the step (order.records_dir): results, runs.jsonl, requests and markers land there."""
        return order.records_dir(self.step)

    def tearDown(self):
        self.tmp.cleanup()

    def wait_for(self,predicate,describe=lambda:'',deadline=DEADLINE,directory=None,owner=None):
        """Poll predicate every 0.05 s; fail with the observed state on timeout or owner exit."""
        def state(reason):
            listing=sorted(p.name for p in directory.iterdir()) if directory is not None and directory.exists() else None
            parts=[reason,f'directory {directory}: {listing}',f'observed: {describe()}']
            if owner is not None:
                parts.append(f'owner returncode: {owner.poll()}')
                if owner.poll() is not None and owner.stderr is not None:
                    parts.append(f'owner stderr: {owner.stderr.read()}')
            return '; '.join(parts)
        end=time.monotonic()+deadline
        while True:
            value=predicate()
            if value:return value
            if owner is not None and owner.poll() is not None:
                value=predicate()
                if value:return value
                self.fail(state('owner exited before the condition held'))
            if time.monotonic()>=end:self.fail(state(f'condition not met within {deadline} s'))
            time.sleep(0.05)

    def git(self,*args):
        return subprocess.check_output(['git',*args],cwd=self.repo,stderr=subprocess.DEVNULL,text=True)

    def role(self,mode='pass',dry=False):
        env=dict(self.env,MODE=mode)
        if dry:env['SDLC_DRY_RUN']='1'
        if mode=='timeout':env['SDLC_CODEX_TIMEOUT_SECONDS']='1'
        return subprocess.run(['bash',str(ROOT/'scripts/run.sh'),'scout','L1',str(self.handoff)],cwd=self.repo,env=env,capture_output=True,text=True,timeout=DEADLINE)

    def test_result_and_rerun(self):
        for suffix in ['', '-2']:
            p=self.role(); self.assertEqual(p.returncode,0,p.stderr)
            self.assertIn('## Map',(self.rec/f'scout-L1{suffix}.md').read_text())
        records=[json.loads(s) for s in (self.rec/'runs.jsonl').read_text().splitlines()]
        self.assertEqual([r['file'] for r in records],['scout-L1.md','scout-L1-2.md'])
        self.assertEqual(records[-1]['backend'],'codex')
        self.assertIsNone(records[-1]['cost_usd'])
        self.assertEqual(records[-1]['usage']['output_tokens'],5)
        probe=json.loads((self.base/'probe.json').read_text())
        self.assertEqual(probe['backend'],'codex')
        self.assertIn('approval_policy="never"',probe['args'])
        self.assertEqual(probe['args'][probe['args'].index('--sandbox')+1],'read-only')
        self.assertFalse(any('dangerously' in a for a in probe['args']))
        self.assertIn(str(self.handoff),probe['prompt'])
        self.assertFalse(list(self.rec.glob('*.running')))

    def test_invalid_result_is_kept_but_fails(self):
        p=self.role('bad');self.assertEqual(p.returncode,3,p.stderr)
        self.assertTrue((self.rec/'scout-L1.md').exists())
        self.assertIn('lacks ## Map',p.stderr)

    def test_failed_or_missing_result_never_passes(self):
        for mode in ['exit','missing','timeout']:
            p=self.role(mode);self.assertNotEqual(p.returncode,0)
            self.assertFalse((self.rec/'scout-L1.md').exists())
            self.assertFalse(list(self.rec.glob('*.running')))

    def test_dry_run(self):
        before=set(self.step.iterdir());p=self.role(dry=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertIn('codex_exec.py',p.stdout)
        self.assertEqual(before,set(self.step.iterdir()))
        self.assertFalse((self.base/'probe.json').exists())

    def add_dir_root(self):
        return self.repo.resolve().with_name(self.repo.name+'.wt')/'tmp'

    def add_dir_directory(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        # Representative neighboring scratch data must survive either startup mode.
        (target/'fixture-data').write_text('existing scratch\n')
        return target

    def add_dir_run(self,value=None,role='builder',level='L1',cwd=None,plugin=ROOT,**env):
        """Exercise the official lifecycle, including readiness, result validation and records."""
        probe=self.base/'probe.json';probe.unlink(missing_ok=True)
        child_env=dict(self.env,MODE='build',SDLC_CODEX_TIMEOUT_SECONDS='2')
        child_env.update(env)
        if value is not None:child_env['SDLC_CODEX_ADD_DIR']=value
        p=subprocess.run(['bash',str(plugin/'scripts/run.sh'),role,level,str(self.handoff)],
                         cwd=cwd or self.repo,env=child_env,capture_output=True,text=True,timeout=DEADLINE)
        if p.returncode:
            p.stderr+='\n'+''.join(log.read_text() for log in self.rec.glob('*.log') if 'SDLC_CODEX_ADD_DIR:' in log.read_text())
        return p,json.loads(probe.read_text()) if probe.exists() else None

    def assert_add_dir_refused(self,value,**kwargs):
        p,probe=self.add_dir_run(value,**kwargs)
        self.assertNotEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertIsNone(probe,'invalid opt-in launched the Codex child')
        return p

    def test_add_dir_recovery_empty_existing_root(self):
        target=self.add_dir_root()
        lane=target.parent/'lane'
        self.git('worktree','add','-q','--detach',str(lane),'HEAD')
        for cwd in (self.repo,lane):
            with self.subTest(cwd=cwd):
                target.mkdir()
                self.assertEqual(list(target.iterdir()),[])
                p,probe=self.add_dir_run(str(target),cwd=cwd)
                self.assertEqual(p.returncode,0,p.stdout+p.stderr)
                attempt=max((json.loads(p.read_text()) for p in self.rec.glob('*.attempt.json')),
                            key=lambda a:a['started_at'])
                prefix=target/f"builder-{attempt['process_pid']}"
                self.assertEqual(probe['tmp_prefix'],str(prefix))
                self.assertTrue(probe['prefix_exists'])
                self.assertEqual(probe['prefix_entries'],[])
                self.assertEqual(probe['root_entries'],[prefix.name])
                self.assertEqual(probe['args'].count('--add-dir'),1)
                self.assertEqual(probe['args'][probe['args'].index('--add-dir')+1],str(target))
                self.assertEqual(probe['args'][probe['args'].index('--sandbox')+1],'workspace-write')
                self.assertEqual(probe['args'].count('approval_policy="never"'),1)
                self.assertIsNone(probe['add_dir_env'])
                self.assertFalse(prefix.exists())
                self.assertFalse(target.exists())

    def recovery_tool(self,name,source):
        tool=self.bin/name
        tool.write_text('#!'+sys.executable+'\n'+source)
        tool.chmod(0o755)

    def recovery_mkdir(self):
        # Interpose the helper's dir_fd mkdir, using the authentic runner PID argument.
        self.recovery_tool('python3', '''import json, os, pathlib, runpy, signal, sys
if sys.argv[1].endswith('/codex_exec.py') and '--acquire-prefix' in sys.argv:
 sys.path.insert(0,str(pathlib.Path(sys.argv[1]).parent))
 module=runpy.run_path(sys.argv[1],run_name='acquisition_fixture')
 root=pathlib.Path(os.environ['RECOVERY_ROOT'])
 prefix=pathlib.Path(sys.argv[sys.argv.index('--acquire-prefix')+1])
 run_pid=int(sys.argv[sys.argv.index('--run-pid')+1])
 real_mkdir=os.mkdir
 def mkdir(name,mode=0o777,*,dir_fd=None):
  assert name==prefix.name and dir_fd is not None
  pathlib.Path(os.environ['RECOVERY_TRACE']).write_text(json.dumps({'args':[str(prefix)],'parent_pid':run_pid}))
  control=os.environ['RECOVERY_MKDIR']
  if control=='missing': root.rmdir()
  elif control=='empty': real_mkdir(name,dir_fd=dir_fd)
  elif control=='directory':
   real_mkdir(name,dir_fd=dir_fd); (prefix/'foreign').write_text('keep')
  elif control=='file': prefix.write_text('keep')
  elif control=='symlink': prefix.symlink_to(root.parent/'neighbor',target_is_directory=True)
  result=real_mkdir(name,mode,dir_fd=dir_fd)
  if control=='GROUP_TERM': os.killpg(os.getpgrp(),signal.SIGTERM)
  elif control in ('SIGINT','SIGTERM','SIGHUP'): os.kill(os.getppid(),getattr(signal,control))
  return result
 os.mkdir=mkdir
 os.supports_dir_fd.add(mkdir)
 sys.argv=sys.argv[1:]
 sys.exit(module['main']())
os.execv(sys.executable,[sys.executable,*sys.argv[1:]])
''')

    def test_add_dir_recovery_preflight_exact_inputs_without_launch(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        for role,env in [('builder',{}),('scout',{}),('verifier',{}),('planner',{}),
                         ('builder',{'SDLC_CODEX_TRANSPORT':'subagent'}),
                         ('builder',{'SDLC_CODEX_TRANSPORT':'unknown'}),
                         *[('builder',{'SDLC_CODEX_TIMEOUT_SECONDS':v}) for v in ('0','-1','bad')]]:
            with self.subTest(role=role,env=env):
                child_env=dict(self.env,SDLC_CODEX_ADD_DIR=str(target),**env)
                p=subprocess.run([sys.executable,str(ROOT/'scripts/codex_exec.py'),role,'L1','', '--preflight'],
                                 cwd=self.repo,env=child_env,capture_output=True,text=True,timeout=DEADLINE)
                if role=='builder' and not env:
                    self.assertEqual(p.returncode,0,p.stderr)
                    self.assertEqual(p.stdout,str(target)+'\n')
                else:self.assertNotEqual(p.returncode,0,p.stdout+p.stderr)
                self.assertEqual(list(target.iterdir()),[])
                self.assertFalse((self.base/'probe.json').exists())

    def test_add_dir_recovery_refusal_before_root_mutation(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        stale=target/'builder-2147483646';stale.mkdir()
        for value,env in [('',{}),(str(target)+'/',{}),(str(target/'child'),{}),
                          (str(target),{'SDLC_CODEX_TIMEOUT_SECONDS':'0'}),
                          (str(target),{'SDLC_CODEX_TIMEOUT_SECONDS':'bad'}),
                          (str(target),{'role':'scout'}),(str(target),{'role':'verifier'}),
                          (str(target),{'role':'architect'}),
                          (str(target),{'SDLC_CODEX_TRANSPORT':'subagent'}),
                          (str(target),{'SDLC_CODEX_TRANSPORT':'unknown'})]:
            with self.subTest(value=value,env=env):
                self.assert_add_dir_refused(value,**env)
                self.assertEqual(list(target.iterdir()),[stale])
                self.assertEqual(list(stale.iterdir()),[])
                self.assertFalse(list(self.rec.glob('*.request.json')))
        stale.rmdir();target.rmdir()
        self.assert_add_dir_refused(str(target))
        self.assertFalse(target.exists())
        self.assertEqual(list(target.parent.iterdir()),[])

    def test_add_dir_recovery_atomic_acquisition_refuses_without_mutation(self):
        self.recovery_mkdir()
        target=self.add_dir_root();target.parent.mkdir()
        neighbor=target.parent/'neighbor';neighbor.mkdir()
        (neighbor/'foreign').write_text('keep')
        trace=self.base/'mkdir-trace.json'
        for mode in ('directory','empty','file','symlink','missing'):
            with self.subTest(mode=mode):
                target.mkdir()
                p=self.assert_add_dir_refused(str(target),RECOVERY_ROOT=str(target),
                                             RECOVERY_TRACE=str(trace),RECOVERY_MKDIR=mode)
                self.assertIn('cannot acquire owned temporary prefix',p.stderr)
                seen=json.loads(trace.read_text());prefix=Path(seen['args'][0])
                self.assertEqual(prefix,target/f"builder-{seen['parent_pid']}")
                self.assertEqual((neighbor/'foreign').read_text(),'keep')
                if mode=='missing':self.assertFalse(target.exists())
                else:
                    self.assertTrue(prefix.exists() or prefix.is_symlink(),'foreign prefix was removed')
                    self.assertEqual(list(target.iterdir()),[prefix])
                    if mode=='directory':
                        self.assertEqual((prefix/'foreign').read_text(),'keep')
                        (prefix/'foreign').unlink();prefix.rmdir()
                    elif mode=='empty':prefix.rmdir()
                    else:
                        self.assertEqual((prefix/'foreign').read_text() if mode=='symlink' else prefix.read_text(),'keep')
                        prefix.unlink()
                    target.rmdir()

    def test_add_dir_recovery_requires_exact_prefix_parent(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        wrong=self.base/'wrong'
        self.recovery_tool('python3', '''import os, sys
if sys.argv[1].endswith('/wtroot.py') and sys.argv[2:]==['root']:
 print(os.environ['RECOVERY_WRONG_ROOT']); sys.exit(0)
os.execv(sys.executable,[sys.executable,*sys.argv[1:]])
''')
        p=self.assert_add_dir_refused(str(target),RECOVERY_WRONG_ROOT=str(wrong))
        self.assertIn('not the exact temporary prefix parent',p.stderr)
        self.assertEqual(list(target.iterdir()),[])
        self.assertFalse(wrong.exists())

    def test_add_dir_recovery_early_interrupt_cleanup(self):
        self.recovery_mkdir()
        target=self.add_dir_root();target.parent.mkdir()
        trace=self.base/'mkdir-trace.json'
        for sig,code in (('SIGINT',130),('SIGTERM',143),('SIGHUP',129)):
            with self.subTest(sig=sig):
                target.mkdir()
                p=self.assert_add_dir_refused(str(target),RECOVERY_ROOT=str(target),
                                             RECOVERY_TRACE=str(trace),RECOVERY_MKDIR=sig)
                self.assertEqual(p.returncode,code,p.stdout+p.stderr)
                self.assertFalse(Path(json.loads(trace.read_text())['args'][0]).exists())
                self.assertFalse(target.exists())

    def test_add_dir_recovery_failure_cleanup(self):
        target=self.add_dir_root();target.parent.mkdir()
        for mode in ('exit','bad','timeout'):
            with self.subTest(mode=mode):
                target.mkdir()
                p,probe=self.add_dir_run(str(target),MODE=mode)
                self.assertNotEqual(p.returncode,0,p.stdout+p.stderr)
                self.assertTrue(probe['prefix_exists'])
                self.assertFalse(Path(probe['tmp_prefix']).exists())
                self.assertFalse(target.exists())
                self.assertFalse(list(self.rec.glob('*.running')))

    def test_add_dir_recovery_acquisition_group_interrupt_cleanup(self):
        self.recovery_mkdir()
        target=self.add_dir_root();target.mkdir(parents=True)
        trace=self.base/'mkdir-trace.json'
        p=self.assert_add_dir_refused(str(target),RECOVERY_ROOT=str(target),
                                     RECOVERY_TRACE=str(trace),RECOVERY_MKDIR='GROUP_TERM')
        self.assertFalse(Path(json.loads(trace.read_text())['args'][0]).exists(),'acquired prefix leaked after group signal')
        self.assertFalse(target.exists())
        self.assertEqual(p.returncode,143,p.stdout+p.stderr)

    def test_add_dir_recovery_revalidates_actual_launch(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        self.recovery_tool('python3', '''import os, sys
if sys.argv[1].endswith('/codex_exec.py') and '--model' in sys.argv:
 os.environ['SDLC_CODEX_ADD_DIR']+='/'
os.execv(sys.executable,[sys.executable,*sys.argv[1:]])
''')
        p=self.assert_add_dir_refused(str(target))
        self.assertIn('requires exactly one existing canonical absolute directory',p.stderr)
        self.assertFalse(target.exists())

    def test_add_dir_recovery_normal_interrupt_cleanup(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        child_env=dict(self.env,SDLC_CODEX_ADD_DIR=str(target),MODE='timeout',SDLC_CODEX_TIMEOUT_SECONDS='60')
        p=subprocess.Popen(['bash',str(ROOT/'scripts/run.sh'),'builder','L1',str(self.handoff)],
                           cwd=self.repo,env=child_env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            probe=self.base/'probe.json'
            self.wait_for(probe.exists,owner=p)
            seen=json.loads(probe.read_text())
            self.assertTrue(seen['prefix_exists'])
            p.send_signal(signal.SIGTERM)
            out,err=p.communicate(timeout=DEADLINE)
            self.assertEqual(p.returncode,143,out+err)
            self.assertFalse(Path(seen['tmp_prefix']).exists())
            self.assertFalse(target.exists())
            self.assertFalse(list(self.rec.glob('*.running')))
        finally:
            if p.poll() is None:p.terminate();p.communicate(timeout=DEADLINE)

    def test_add_dir_recovery_reaper_default_and_granted(self):
        # ps can be restricted by the outer sandbox; implement its PID query using real signal-zero liveness.
        self.recovery_tool('ps', '''import os, sys
try: os.kill(int(sys.argv[sys.argv.index('-p')+1]),0)
except ProcessLookupError: sys.exit(1)
sys.exit(0)
''')
        target=self.add_dir_root();target.mkdir(parents=True)
        live=target/f'builder-{os.getpid()}';live.mkdir()
        neighbor=target/'legitimate';neighbor.mkdir();(neighbor/'foreign').write_text('keep')
        for grant in (None,str(target)):
            with self.subTest(grant=grant):
                stale=target/'builder-2147483646'
                self.git('worktree','add','-q','--detach',str(stale/'w'),'HEAD')
                p,probe=self.add_dir_run(grant)
                if grant is not None:
                    self.assertNotEqual(p.returncode,0,p.stdout+p.stderr)
                    self.assertIsNone(probe,'stale scoped root launched the child')
                    self.assertIn('cleanup required',p.stderr)
                    self.assertIn(str(stale),p.stderr)
                    self.assertTrue((stale/'w').is_dir())
                    self.assertIn(str(stale/'w'),self.git('worktree','list','--porcelain'))
                    self.assertEqual(set(target.iterdir()),{live,neighbor,stale})
                    self.assertEqual((neighbor/'foreign').read_text(),'keep')
                    continue
                self.assertEqual(p.returncode,0,p.stdout+p.stderr)
                self.assertNotIn(stale.name,probe['root_entries'])
                self.assertEqual(probe['prefix_exists'],grant is not None)
                self.assertEqual('--add-dir' in probe['args'],grant is not None)
                self.assertFalse(stale.exists())
                self.assertNotIn(str(stale/'w'),self.git('worktree','list','--porcelain'))
                self.assertFalse(Path(probe['tmp_prefix']).exists())
                self.assertEqual(set(target.iterdir()),{live,neighbor})
                self.assertEqual((neighbor/'foreign').read_text(),'keep')

    def test_add_dir_recovery_default_creates_no_prefix(self):
        target=self.add_dir_root()
        p,probe=self.add_dir_run()
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertFalse(probe['prefix_exists'])
        self.assertIsNone(probe['root_entries'])
        self.assertNotIn('--add-dir',probe['args'])
        self.assertFalse(target.parent.exists())

    def test_add_dir_scoped_scan_live_and_nonmatching_allowed(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        live=target/f'scout-{os.getpid()}';live.mkdir();(live/'sentinel').write_text('live')
        neighbor=target/'not-a-role';neighbor.mkdir();(neighbor/'sentinel').write_text('neighbor')
        (target/'builder-not-pid').symlink_to(neighbor,target_is_directory=True)
        self.recovery_tool('bash', '''import os, pathlib, sys
if sys.argv[1].endswith('/reap-tmp-worktrees.sh'):
 pathlib.Path(os.environ['REAPER_TRACE']).write_text('unexpected reaper')
os.execv('/bin/bash',['bash',*sys.argv[1:]])
''')
        trace=self.base/'reaper.log'
        p,probe=self.add_dir_run(str(target),REAPER_TRACE=str(trace))
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertIsNotNone(probe)
        self.assertFalse(trace.exists(),'scoped invocation called path-following reaper')
        self.assertFalse(Path(probe['tmp_prefix']).exists())
        self.assertEqual(set(target.iterdir()),{live,neighbor,target/'builder-not-pid'})
        self.assertEqual((live/'sentinel').read_text(),'live')
        self.assertEqual((neighbor/'sentinel').read_text(),'neighbor')

    def test_add_dir_scoped_scan_ambiguous_entries_refuse(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        outside=self.base/'foreign';outside.mkdir();(outside/'sentinel').write_text('keep')
        for kind in ('file','symlink','zero','overflow'):
            with self.subTest(kind=kind):
                entry=target/('scout-0' if kind=='zero' else 'scout-'+('9'*100 if kind=='overflow' else str(os.getpid())))
                if kind=='file':entry.write_text('keep')
                elif kind=='symlink':entry.symlink_to(outside,target_is_directory=True)
                else:entry.mkdir();(entry/'sentinel').write_text('keep')
                p=self.assert_add_dir_refused(str(target))
                self.assertIn('cleanup required',p.stderr)
                self.assertIn(str(entry),p.stderr)
                self.assertEqual(set(target.iterdir()),{entry})
                self.assertEqual((outside/'sentinel').read_text(),'keep')
                if kind=='file':self.assertEqual(entry.read_text(),'keep');entry.unlink()
                elif kind=='symlink':self.assertTrue(entry.is_symlink());entry.unlink()
                else:self.assertEqual((entry/'sentinel').read_text(),'keep');(entry/'sentinel').unlink();entry.rmdir()

    def test_add_dir_scoped_scan_descriptor_and_liveness_failures(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        prefix=target/f'builder-{os.getpid()}'
        token=codex_exec.acquire_scope(str(target),str(prefix),os.getpid())
        entry=target/f'scout-{os.getpid()}';entry.mkdir();(entry/'sentinel').write_text('keep')
        listing=os.listdir
        def anchored(fd):
            self.assertIsInstance(fd,int,'scan followed a pathname')
            return listing(fd)
        with patch.object(os,'listdir',side_effect=anchored) as scan:
            # Preserve the platform capability declaration while interposing the actual list call.
            with patch.object(os,'supports_fd',os.supports_fd|{scan}):
                codex_exec.inspect_scope(token)
        for error in (ProcessLookupError(),PermissionError(),OSError(),ValueError(),OverflowError()):
            with self.subTest(error=type(error).__name__):
                with patch.object(os,'kill',side_effect=error):
                    with self.assertRaisesRegex(ValueError,'cleanup required'):
                        codex_exec.inspect_scope(token)
                self.assertEqual((entry/'sentinel').read_text(),'keep')
        with patch.object(os,'listdir',side_effect=OSError('unavailable')) as scan:
            with patch.object(os,'supports_fd',os.supports_fd|{scan}):
                with self.assertRaisesRegex(ValueError,'cannot inspect entry'):
                    codex_exec.inspect_scope(token)
        real_stat=os.stat
        def disappear(name,*args,**kwargs):
            if name==entry.name:raise FileNotFoundError('vanished')
            return real_stat(name,*args,**kwargs)
        with patch.object(os,'stat',side_effect=disappear) as scan:
            with patch.object(os,'supports_dir_fd',os.supports_dir_fd|{scan}):
                with self.assertRaisesRegex(ValueError,'cannot inspect entry '+str(entry)):
                    codex_exec.inspect_scope(token)
        self.assertEqual((entry/'sentinel').read_text(),'keep')

    def test_add_dir_scoped_scan_entry_replacement_refuses(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        token=codex_exec.acquire_scope(str(target),str(target/f'builder-{os.getpid()}'),os.getpid())
        entry=target/f'scout-{os.getpid()}';entry.mkdir()
        def replace(pid,signal):
            entry.rename(target/'original')
            entry.mkdir();(entry/'sentinel').write_text('replacement')
        with patch.object(os,'kill',side_effect=replace):
            with self.assertRaisesRegex(ValueError,'entry identity changed'):
                codex_exec.inspect_scope(token)
        self.assertEqual((entry/'sentinel').read_text(),'replacement')
        self.assertTrue((target/'original').is_dir())

    def test_add_dir_scoped_scan_rechecks_root_after_anchored_inspection(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        token=codex_exec.acquire_scope(str(target),str(target/f'builder-{os.getpid()}'),os.getpid())
        with patch.object(os,'kill',side_effect=AssertionError('queried own prefix')):
            codex_exec.inspect_scope(token)
        outside=self.base/'foreign';outside.mkdir();(outside/'sentinel').write_text('foreign')
        original=target.with_name('original');listing=os.listdir
        def replace(fd):
            self.assertIsInstance(fd,int)
            names=listing(fd)
            target.rename(original);target.symlink_to(outside,target_is_directory=True)
            return names
        with patch.object(os,'listdir',side_effect=replace) as scan:
            with patch.object(os,'supports_fd',os.supports_fd|{scan}):
                with self.assertRaisesRegex(ValueError,'cleanup required'):
                    codex_exec.inspect_scope(token)
        self.assertEqual((outside/'sentinel').read_text(),'foreign')
        self.assertTrue((original/Path(token['prefix']).name).is_dir())

    def test_add_dir_scoped_scan_after_scan_ancestor_replacement(self):
        self.recovery_tool('bash', '''import os, pathlib, sys
if sys.argv[1].endswith('/reap-tmp-worktrees.sh'):
 pathlib.Path(os.environ['REAPER_TRACE']).write_text('unexpected reaper')
os.execv('/bin/bash',['bash',*sys.argv[1:]])
''')
        self.recovery_tool('python3', '''import json, os, pathlib, subprocess, sys
args=sys.argv[1:]
if args[0].endswith('/codex_exec.py') and '--scope-check' in args:
 p=subprocess.run([sys.executable,*args])
 if p.returncode==0:
  token=json.loads(args[args.index('--scope-check')+1]);root=pathlib.Path(token['root'])
  source=root if os.environ['SWAP_COMPONENT']=='root' else root.parent
  backup=source.with_name(source.name+'-original');source.rename(backup)
  source.symlink_to(os.environ['FOREIGN_ROOT'],target_is_directory=True)
  pathlib.Path(os.environ['SWAP_TRACE']).write_text(json.dumps(dict(scan_exit=p.returncode,token=token,backup=str(backup))))
 sys.exit(p.returncode)
os.execv(sys.executable,[sys.executable,*args])
''')
        target=self.add_dir_root()
        for component in ('root','parent'):
            with self.subTest(component=component):
                target.mkdir(parents=True)
                outside=self.base/('foreign-'+component);outside.mkdir()
                foreign_root=outside if component=='root' else outside/'tmp';foreign_root.mkdir(exist_ok=True)
                stale=foreign_root/'builder-2147483646';stale.mkdir();(stale/'sentinel').write_text('foreign sentinel')
                (foreign_root/'neighbor').write_text('foreign neighbor')
                trace=self.base/('swap-'+component+'.json');reaper=self.base/('reaper-'+component+'.log')
                p=self.assert_add_dir_refused(str(target),SWAP_COMPONENT=component,FOREIGN_ROOT=str(outside),
                                             SWAP_TRACE=str(trace),REAPER_TRACE=str(reaper))
                seen=json.loads(trace.read_text());self.assertEqual(seen['scan_exit'],0)
                self.assertFalse(reaper.exists(),'scoped mode invoked the path-following reaper')
                self.assertEqual((stale/'sentinel').read_text(),'foreign sentinel')
                self.assertEqual((foreign_root/'neighbor').read_text(),'foreign neighbor')
                self.assertEqual(set(foreign_root.iterdir()),{stale,foreign_root/'neighbor'})
                self.assertIn('cleanup required',p.stderr)
                backup=Path(seen['backup']);prefix=Path(seen['token']['prefix'])
                original_prefix=backup/prefix.name if component=='root' else backup/'tmp'/prefix.name
                self.assertTrue(original_prefix.is_dir(),'original acquired prefix was removed')
                print(json.dumps(dict(component=component,exit=p.returncode,child_launched=False,
                                      foreign_sentinel=(stale/'sentinel').read_text(),trace=seen,stderr=p.stderr)),flush=True)
                source=target if component=='root' else target.parent
                source.unlink();backup.rename(source)
                prefix.rmdir();target.rmdir()

    def ownership_swap_tool(self):
        # Deterministic substitutions at the actual Python/Bash boundaries, disposable paths only.
        self.recovery_tool('bash', '''import os, pathlib, sys
if sys.argv[1].endswith('/reap-tmp-worktrees.sh'):
 with pathlib.Path(os.environ['REAPER_TRACE']).open('a') as trace: trace.write('reaper invoked\\n')
os.execv('/bin/bash',['bash',*sys.argv[1:]])
''')
        self.recovery_tool('python3', '''import contextlib, io, json, os, pathlib, runpy, sys
args=sys.argv[1:]
if args[0].endswith('/codex_exec.py'):
 boundary=os.environ['SWAP_BOUNDARY']; kind=os.environ.get('SWAP_KIND','root-symlink')
 trace=pathlib.Path(os.environ['SWAP_TRACE'])
 trigger=(boundary in ('before','before-mkdir','acquired') and '--acquire-prefix' in args
          or boundary=='reaper' and '--scope-check' in args
          or boundary=='launch' and '--model' in args)
 if trigger and not trace.exists():
  root=pathlib.Path(os.environ['SWAP_ROOT']); outside=pathlib.Path(os.environ['SWAP_OUTSIDE'])
  prefix=pathlib.Path(args[args.index('--acquire-prefix')+1]) if '--acquire-prefix' in args else pathlib.Path(json.loads(os.environ['SDLC_CODEX_SCOPE_TOKEN'])['prefix'])
  def swap():
   source=prefix if kind.startswith('prefix-') else root
   backup=source.with_name(source.name+'-original'); source.rename(backup)
   if kind.endswith('symlink'): source.symlink_to(outside,target_is_directory=True)
   else: source.mkdir()
   foreign=source if kind.startswith('prefix-') else source/prefix.name
   if boundary!='before' and boundary!='before-mkdir':
    foreign.mkdir(exist_ok=True); (foreign/'foreign').write_text('foreign sentinel')
   trace.write_text(json.dumps({'prefix':str(prefix),'backup':str(backup),'foreign':str(foreign)}))
  if boundary in ('before','reaper','launch'):
   swap()
  else:
   sys.path.insert(0,str(pathlib.Path(args[0]).parent))
   module=runpy.run_path(args[0],run_name='swap_fixture')
   sys.argv=args
   if boundary=='before-mkdir':
    real_mkdir=os.mkdir
    def mkdir(name,mode=0o777,*,dir_fd=None):
     assert dir_fd is not None
     swap()
     return real_mkdir(name,mode,dir_fd=dir_fd)
    os.mkdir=mkdir
    os.supports_dir_fd.add(mkdir)
    sys.exit(module['main']())
   with contextlib.redirect_stdout(io.StringIO()) as captured:
    result=module['main']()
   swap(); print(captured.getvalue(),end=''); sys.exit(result)
os.execv(sys.executable,[sys.executable,*args])
''')

    def test_add_dir_ownership_root_swaps_refuse_without_foreign_mutation(self):
        self.ownership_swap_tool()
        target=self.add_dir_root();target.parent.mkdir()
        for boundary,kind in [('before','root-symlink'),('before-mkdir','root-symlink'),
                              *[(b,k) for b in ('acquired','reaper','launch')
                                for k in ('root-symlink','root-directory','prefix-symlink','prefix-directory')]]:
            with self.subTest(boundary=boundary,kind=kind):
                target.mkdir(exist_ok=True)
                outside=self.base/('outside-'+boundary+'-'+kind);outside.mkdir()
                (outside/'neighbor').write_text('keep')
                trace=self.base/('swap-'+boundary+'-'+kind+'.json')
                reaper_trace=self.base/('reaper-'+boundary+'-'+kind+'.log')
                p=self.assert_add_dir_refused(str(target),SWAP_ROOT=str(target),SWAP_OUTSIDE=str(outside),
                                             SWAP_TRACE=str(trace),SWAP_BOUNDARY=boundary,SWAP_KIND=kind,
                                             REAPER_TRACE=str(reaper_trace))
                self.assertTrue(trace.exists(),p.stdout+p.stderr)
                seen=json.loads(trace.read_text())
                self.assertFalse(reaper_trace.exists(),p.stdout+p.stderr)
                prefix=Path(seen['prefix']);backup=Path(seen['backup']);foreign=Path(seen['foreign'])
                self.assertEqual((outside/'neighbor').read_text(),'keep')
                if boundary in ('before','before-mkdir'):
                    self.assertFalse((outside/prefix.name).exists(),'foreign prefix was created')
                else:
                    self.assertEqual((foreign/'foreign').read_text(),'foreign sentinel')
                    self.assertIn('cleanup required',p.stderr)
                    self.assertIn(str(prefix),p.stderr)
                    self.assertIn('identity=',p.stderr)
                if boundary!='before':
                    original=backup if kind.startswith('prefix-') else backup/prefix.name
                    self.assertTrue(original.is_dir(),'acquired object was removed after identity change')
                # Retain the raw refusal and exact disposable identities in the test log.
                print(json.dumps(dict(boundary=boundary,kind=kind,exit=p.returncode,trace=seen,stderr=p.stderr)),flush=True)
                # Restore only fixture-owned names so the next subcase starts with the same root.
                source=prefix if kind.startswith('prefix-') else target
                if source.is_symlink():source.unlink()
                else:
                    (foreign/'foreign').unlink()
                    if foreign!=source:foreign.rmdir()
                    source.rmdir()
                backup.rename(source)
                if prefix.exists():prefix.rmdir()
                target.rmdir()

    def test_add_dir_ownership_cleanup_retains_registered_worktree(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        p,probe=self.add_dir_run(str(target),SCOPE_ACTION='worktree')
        self.assertNotEqual(p.returncode,0,p.stdout+p.stderr)
        registered=Path(probe['tmp_prefix'])/'registered'
        self.assertTrue((registered/'sentinel').exists(),'registered worktree was deleted')
        self.assertEqual((registered/'sentinel').read_text(),'registered worktree must survive')
        self.assertIn(str(registered),self.git('worktree','list','--porcelain'))
        self.assertIn(str(registered),p.stderr)
        self.assertIn('cleanup required',p.stderr)
        self.assertIn('registered Git worktrees remain',p.stderr)

    def test_add_dir_ownership_cleanup_refuses_replaced_objects(self):
        target=self.add_dir_root();target.parent.mkdir()
        for action in ('swap-prefix','swap-root'):
            with self.subTest(action=action):
                target.mkdir(exist_ok=True)
                p,probe=self.add_dir_run(str(target),SCOPE_ACTION=action)
                self.assertNotEqual(p.returncode,0,p.stdout+p.stderr)
                prefix=Path(probe['tmp_prefix'])
                self.assertEqual((prefix/'foreign').read_text(),'replacement must survive')
                self.assertIn('cleanup required',p.stderr)
                self.assertIn(str(prefix),p.stderr)
                (prefix/'foreign').unlink();prefix.rmdir()
                if action=='swap-prefix':prefix.with_name(prefix.name+'-original').rmdir()
                else:
                    original=target.with_name(target.name+'-original')
                    (original/prefix.name).rmdir();original.rmdir()
                target.rmdir()

    def test_add_dir_ownership_own_scratch_cleanup_success_and_failure(self):
        target=self.add_dir_root();target.parent.mkdir()
        outside=self.base/'foreign';outside.mkdir();(outside/'sentinel').write_text('keep')
        for mode in ('build','exit','bad','timeout'):
            with self.subTest(mode=mode):
                target.mkdir()
                p,probe=self.add_dir_run(str(target),MODE=mode,SCOPE_ACTION='scratch',FOREIGN_ROOT=str(outside))
                self.assertEqual(p.returncode==0,mode=='build',p.stdout+p.stderr)
                self.assertIsNone(probe['scope_token_env'])
                self.assertFalse(Path(probe['tmp_prefix']).exists())
                self.assertFalse(target.exists())
                self.assertEqual((outside/'sentinel').read_text(),'keep')

    def test_add_dir_ownership_helper_nofollow_and_identity_controls(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        prefix=target/f'builder-{os.getpid()}'
        with patch.object(os,'O_NOFOLLOW',create=True):
            # Removing the platform capability must refuse before attempting mkdir.
            saved=os.O_NOFOLLOW
            del os.O_NOFOLLOW
            with self.assertRaisesRegex(ValueError,'unavailable'):
                codex_exec.acquire_scope(str(target),str(prefix),os.getpid())
            os.O_NOFOLLOW=saved
        self.assertFalse(prefix.exists())
        for kind in ('symlink','directory'):
            with self.subTest(kind=kind):
                token=codex_exec.acquire_scope(str(target),str(prefix),os.getpid())
                original=prefix.with_name(prefix.name+'-original');prefix.rename(original)
                foreign=self.base/('foreign-'+kind);foreign.mkdir();(foreign/'sentinel').write_text('keep')
                if kind=='symlink':prefix.symlink_to(foreign,target_is_directory=True)
                else:prefix.mkdir();(prefix/'sentinel').write_text('keep')
                with self.assertRaisesRegex(ValueError,'identity changed'):
                    codex_exec.cleanup_scope(token)
                self.assertEqual((prefix/'sentinel').read_text(),'keep')
                self.assertTrue(original.is_dir())
                if kind=='symlink':prefix.unlink()
                else:(prefix/'sentinel').unlink();prefix.rmdir()
                original.rmdir()

    def test_add_dir_ownership_helper_rejects_symlink_components(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        file=target/'file';file.write_text('keep')
        with self.assertRaises(OSError):
            with codex_exec.open_directory(str(file)):pass
        for source in (target,target.parent):
            with self.subTest(source=source):
                original=source.with_name(source.name+'-original')
                source.rename(original);source.symlink_to(original,target_is_directory=True)
                try:
                    with self.assertRaises(OSError):
                        with codex_exec.open_directory(str(target)):pass
                finally:source.unlink();original.rename(source)

    def test_add_dir_ownership_helper_acquisition_uses_open_root(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        prefix=target/f'builder-{os.getpid()}'
        outside=self.base/'foreign';outside.mkdir()
        original=target.with_name('original')
        real_mkdir=os.mkdir
        def mkdir(name,mode=0o777,*,dir_fd=None):
            target.rename(original);target.symlink_to(outside,target_is_directory=True)
            return real_mkdir(name,mode,dir_fd=dir_fd)
        with patch.object(os,'mkdir',mkdir), patch.object(os,'supports_dir_fd',os.supports_dir_fd|{mkdir}):
            with self.assertRaisesRegex(ValueError,'cleanup required'):
                codex_exec.acquire_scope(str(target),str(prefix),os.getpid())
        self.assertFalse((outside/prefix.name).exists(),'mkdir followed the replacement root')
        self.assertTrue((original/prefix.name).is_dir())

    def test_add_dir_ownership_helper_exact_prefix_and_token_identities(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        prefix=target/f'builder-{os.getpid()}'
        for path,pid in ((str(target/'other'),os.getpid()),(str(prefix),-1),
                         (str(target/'nested'/prefix.name),os.getpid()),
                         (str(prefix),os.getpid()+1)):
            with self.subTest(path=path,pid=pid):
                with self.assertRaisesRegex(ValueError,'exact temporary prefix parent or run identifier'):
                    codex_exec.acquire_scope(str(target),path,pid)
                self.assertEqual(list(target.iterdir()),[])
        token=codex_exec.acquire_scope(str(target),str(prefix),os.getpid())
        for identity in ('root_id','prefix_id','parent_id'):
            with self.subTest(identity=identity):
                altered=json.loads(json.dumps(token));altered[identity][1]+=1
                with self.assertRaisesRegex(ValueError,'directory identity changed'):
                    with codex_exec.scope_handles(altered):pass
                self.assertTrue(prefix.exists())

    def test_add_dir_ownership_helper_nested_replacement_retained(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        prefix=target/f'builder-{os.getpid()}'
        token=codex_exec.acquire_scope(str(target),str(prefix),os.getpid())
        nested=prefix/'nested';nested.mkdir()
        real_open=os.open
        def opened(path,flags,*,dir_fd=None):
            fd=real_open(path,flags,dir_fd=dir_fd)
            if path=='nested' and not (prefix/'original').exists():
                nested.rename(prefix/'original');nested.mkdir();(nested/'foreign').write_text('keep')
            return fd
        with patch.object(os,'open',opened), patch.object(os,'supports_dir_fd',os.supports_dir_fd|{opened}):
            with self.assertRaisesRegex(ValueError,'nested directory identity changed'):
                codex_exec.cleanup_scope(token)
        self.assertEqual((nested/'foreign').read_text(),'keep')
        self.assertTrue((prefix/'original').is_dir())

    def test_add_dir_ownership_helper_retains_missing_registration_and_git_failure(self):
        target=self.add_dir_root();target.mkdir(parents=True)
        prefix=target/f'builder-{os.getpid()}'
        token=codex_exec.acquire_scope(str(target),str(prefix),os.getpid())
        registered=prefix/'registered'
        self.git('worktree','add','-q','--detach',str(registered),'HEAD')
        registered.rename(prefix/'moved-registration')
        previous=Path.cwd()
        try:
            os.chdir(self.repo)
            with self.assertRaisesRegex(ValueError,'registered Git worktrees remain'):
                codex_exec.cleanup_scope(token)
        finally:os.chdir(previous)
        self.assertTrue((prefix/'moved-registration'/'.git').exists())
        self.assertIn(str(registered),self.git('worktree','list','--porcelain'))
        with patch.object(codex_exec,'registered_scoped_worktrees',side_effect=subprocess.CalledProcessError(1,['git'])):
            with self.assertRaisesRegex(ValueError,'cleanup required'):
                codex_exec.cleanup_scope(token)
        self.assertTrue(prefix.exists())

    def test_add_dir_ownership_internal_token_binding_and_consumption(self):
        target=self.add_dir_root();target.parent.mkdir()
        self.recovery_tool('python3', '''import json, os, pathlib, sys
if sys.argv[1].endswith('/codex_exec.py') and '--model' in sys.argv:
 token=json.loads(os.environ.pop('SDLC_CODEX_SCOPE_TOKEN'))
 control=os.environ['TOKEN_CONTROL']
 if control!='missing':
  if control in ('root','prefix'):
   token[control]+='-foreign'
   if control=='root':token['prefix']=str(pathlib.Path(token['root'])/pathlib.Path(token['prefix']).name)
   foreign=pathlib.Path(token['prefix']);foreign.mkdir(parents=True)
   (foreign/'sentinel').write_text('foreign token must not authorize launch')
   for key,path in [('root_id',token['root']),('prefix_id',token['prefix']),('parent_id',str(pathlib.Path(token['root']).parent))]:
    info=os.stat(path);token[key]=[info.st_dev,info.st_ino]
   pathlib.Path(os.environ['TOKEN_TRACE']).write_text(json.dumps(token))
  else:token[control][1]+=1
  os.environ['SDLC_CODEX_SCOPE_TOKEN']=json.dumps(token)
os.execv(sys.executable,[sys.executable,*sys.argv[1:]])
''')
        for control in ('missing','root','prefix','root_id','prefix_id','parent_id'):
            with self.subTest(control=control):
                target.mkdir()
                trace=self.base/'token-trace.json'
                self.assert_add_dir_refused(str(target),TOKEN_CONTROL=control,TOKEN_TRACE=str(trace))
                if control in ('root','prefix'):
                    foreign=json.loads(trace.read_text());path=Path(foreign['prefix'])
                    self.assertEqual((path/'sentinel').read_text(),'foreign token must not authorize launch')
                    (path/'sentinel').unlink();path.rmdir()
                    if control=='root':Path(foreign['root']).rmdir()
                    else:target.rmdir()
                self.assertFalse(target.exists())

    def test_add_dir_valid_official_builder_ordinary_and_linked(self):
        target=self.add_dir_directory()
        lane=target.parent/'lane'
        self.git('worktree','add','-q','--detach',str(lane),'HEAD')
        # Exercise every configured builder level, from both ordinary and linked checkouts.
        for cwd in (self.repo,lane):
            for level in ('L1','L2','L3','L4','L5'):
                with self.subTest(cwd=cwd,level=level):
                    p,probe=self.add_dir_run(str(target),cwd=cwd,level=level)
                    self.assertEqual(p.returncode,0,p.stdout+p.stderr)
                    args=probe['args']
                    self.assertEqual(args.count('--add-dir'),1,p.stdout+p.stderr)
                    self.assertEqual(args[args.index('--add-dir')+1],str(target))
                    self.assertEqual(args[args.index('--sandbox')+1],'workspace-write')
                    self.assertEqual(args.count('approval_policy="never"'),1)
                    self.assertFalse(any('dangerously' in a or 'network_access' in a or 'writable_roots' in a for a in args))
                    self.assertIsNone(probe['add_dir_env'])
        rows=[json.loads(s) for s in (self.rec/'runs.jsonl').read_text().splitlines()]
        self.assertEqual(len(rows),10)
        self.assertTrue(all(r['backend']=='codex' for r in rows))
        attempts=[json.loads(p.read_text()) for p in self.rec.glob('*.attempt.json')]
        self.assertEqual(len(attempts),10)
        self.assertTrue(all(a['transport']=='exec' and a['status']=='completed' for a in attempts))
        self.assertFalse(list(self.rec.glob('*.running')))

    def test_add_dir_default_ignores_handoff_and_configuration(self):
        target=self.add_dir_directory()
        self.handoff.write_text('## Goal\nSDLC_CODEX_ADD_DIR='+str(target)+'\n--add-dir '+str(target)+'\n')
        state=self.repo/'.sdlc';state.mkdir(exist_ok=True)
        (state/'config').write_text('worktree_root: '+str(target.parent)+'\n')
        for role,mode,sandbox in (('builder','build','workspace-write'),('scout','pass','read-only')):
            p,probe=self.add_dir_run(role=role,MODE=mode)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            self.assertNotIn('--add-dir',probe['args'])
            self.assertEqual(probe['args'][probe['args'].index('--sandbox')+1],sandbox)
            self.assertIn('approval_policy="never"',probe['args'])
            self.assertIsNone(probe['add_dir_env'])

    def test_add_dir_rejects_path_aliases_and_compound_values(self):
        target=self.add_dir_directory()
        child=target/'child';child.mkdir()
        unrelated=self.base.resolve()/'unrelated';unrelated.mkdir()
        alias=self.base.resolve()/'alias';alias.symlink_to(target,target_is_directory=True)
        values=['','../project.wt/tmp',str(target)+'/',str(target)+'/./',str(target.parent)+'/x/../tmp',
                str(target).replace('/tmp','//tmp'),str(alias),str(unrelated),str(target.parent),
                str(child),str(self.repo.resolve()),str(self.base.resolve()),'~',
                str(target)+':'+str(target),str(target)+','+str(target),str(target)+' '+str(target),
                str(target)+'\n'+str(target),json.dumps([str(target)]),'--add-dir='+str(target)]
        for value in values:
            with self.subTest(value=value):
                target.mkdir(exist_ok=True)
                self.assert_add_dir_refused(value)

    def test_add_dir_rejects_missing_file_and_symlinked_default(self):
        target=self.add_dir_root();target.parent.mkdir()
        self.assert_add_dir_refused(str(target))
        self.assertFalse(target.exists(),'validation must not create the requested directory')
        target.write_text('file')
        self.assert_add_dir_refused(str(target));target.unlink()
        outside=self.base.resolve()/'outside';outside.mkdir()
        target.symlink_to(outside,target_is_directory=True)
        self.assert_add_dir_refused(str(target));target.unlink();target.parent.rmdir()
        target.parent.symlink_to(outside,target_is_directory=True)
        (outside/'tmp').mkdir()
        self.assert_add_dir_refused(str(target))

    def test_add_dir_rejects_custom_root_in_primary_and_linked_settings(self):
        target=self.add_dir_directory()
        custom=self.base.resolve()/'custom';(custom/'tmp').mkdir(parents=True)
        lane=target.parent/'lane';self.git('worktree','add','-q','--detach',str(lane),'HEAD')
        for top in (self.repo,lane):
            for block in (False,True):
                with self.subTest(top=top,block=block):
                    state=top/'.sdlc';state.mkdir(exist_ok=True)
                    conf=top/'AGENTS.md' if block else state/'config'
                    text='worktree_root: '+str(custom)+'\n'
                    conf.write_text('<!-- sdlc:settings:start -->\n'+text+'<!-- sdlc:settings:end -->\n' if block else text)
                    try:
                        for value in (target,custom/'tmp'):
                            target.mkdir(exist_ok=True)
                            self.assert_add_dir_refused(str(value),cwd=lane)
                    finally:conf.unlink()

    def test_add_dir_rejects_other_roles_and_native_transport(self):
        target=self.add_dir_directory()
        for role in ('scout','verifier','planner','researcher','architect','archaeologist','filer',
                     'plan-reviewer','ui-designer','solo','factory'):
            with self.subTest(role=role):
                target.mkdir(exist_ok=True)
                self.assert_add_dir_refused(str(target),role=role)
        codex_roles.install(self.repo)  # disposable project only, so native readiness can pass
        for transport in ('subagent','unknown'):
            with self.subTest(transport=transport):
                target.mkdir(exist_ok=True)
                self.assert_add_dir_refused(str(target),SDLC_CODEX_TRANSPORT=transport)
        self.assertFalse(list(self.rec.glob('*.request.json')),'opt-in must fail before native dispatch')

    def test_add_dir_rejects_unsupported_repository_layouts(self):
        target=self.add_dir_directory()
        self.assert_add_dir_refused(str(target),cwd=self.base)
        bare=self.base/'bare.git';self.git('clone','-q','--bare',str(self.repo),str(bare))
        lane=self.base/'bare-lane'
        subprocess.run(['git','--git-dir',str(bare),'worktree','add','-q','--detach',str(lane),'HEAD'],check=True)
        bare_tmp=bare.parent/'lanes/tmp';bare_tmp.mkdir(parents=True)
        self.assert_add_dir_refused(str(bare_tmp),cwd=lane)
        separate=self.base/'separate'
        # Its metadata parent is itself an ordinary repo: a parent-only identity check would grant that repo's tmp.
        subprocess.run(['git','clone','-q','--separate-git-dir',str(self.repo/'git-data'),str(self.repo),str(separate)],check=True)
        separate_tmp=separate.with_name('separate.wt')/'tmp';separate_tmp.mkdir(parents=True)
        self.assert_add_dir_refused(str(separate_tmp.resolve()),cwd=separate)
        self.assert_add_dir_refused(str(target),cwd=separate)

    def test_add_dir_rejects_overlapping_linked_checkout(self):
        for name in ('same','ancestor','descendant'):
            with self.subTest(overlap=name):
                primary=self.base/name
                self.git('clone','-q',str(self.repo),str(primary))
                target=primary.resolve().with_name(name+'.wt')/'tmp'
                lane={'same':target,'ancestor':target/'inside','descendant':target.parent}[name]
                subprocess.run(['git','-C',str(primary),'worktree','add','-q','--detach',str(lane),'HEAD'],check=True)
                target.mkdir(parents=True,exist_ok=True)
                (target/'fixture-data').write_text('scratch')
                self.assert_add_dir_refused(str(target),cwd=lane)

    def test_add_dir_rejects_readonly_builder_definition(self):
        import shutil
        plugin=self.base/'readonly-plugin'
        shutil.copytree(ROOT,plugin,ignore=shutil.ignore_patterns('__pycache__','*.log'))
        roles=plugin/'scripts/codex_roles.py'
        source=roles.read_text();self.assertIn("role in ('builder', 'factory'",source)
        roles.write_text(source.replace("role in ('builder', 'factory'","role in ('factory'"))
        subprocess.run(['python3',str(plugin/'scripts/codex_roles.py'),'generate'],check=True,capture_output=True,timeout=DEADLINE)
        target=self.add_dir_directory()
        p=self.assert_add_dir_refused(str(target),plugin=plugin)
        self.assertIn('only a workspace-write Codex builder',p.stderr)

    def test_add_dir_rejects_git_directory_symlink(self):
        target=self.add_dir_directory()
        metadata=self.repo/'.git';moved=self.base/'git-data'
        metadata.rename(moved);metadata.symlink_to(moved,target_is_directory=True)
        self.assert_add_dir_refused(str(target))

    def test_add_dir_rejects_redirected_primary_checkout(self):
        target=self.add_dir_directory();lane=target.parent/'lane'
        self.git('worktree','add','-q','--detach',str(lane),'HEAD')
        alternate=self.base/'alternate';alternate.mkdir()
        self.git('config','core.worktree',str(alternate.resolve()))
        p=self.assert_add_dir_refused(str(target),cwd=lane)
        self.assertIn('ordinary primary checkout',p.stderr)

    def test_install_is_idempotent_and_preserves_edits(self):
        codex_roles.install(self.repo)
        codex_roles.install(self.repo,check=True)
        self.assertNotIn('.codex/',self.git('ls-files','--others','--exclude-standard'))
        target=self.repo/'.codex/agents/sdlc-scout-l1.toml'
        data=codex_roles.loads(target)
        self.assertNotIn(codex_roles.TOKEN,data['developer_instructions'])
        target.write_text(target.read_text()+'# user edit\n')
        with self.assertRaisesRegex(ValueError,'refusing to overwrite'):
            codex_roles.install(self.repo)
        self.assertTrue(target.read_text().endswith('# user edit\n'))
        target.unlink();target.symlink_to(self.handoff)
        with self.assertRaisesRegex(ValueError,'symlinked agent'):
            codex_roles.install(self.repo)

    def catalog(self,without=()):
        return {name for name,_ in codex_roles.definitions() if name not in without}

    def test_preflight_current_definitions_stale_live_catalog_is_not_ready(self):
        codex_roles.install(self.repo)
        problems=codex_roles.preflight(self.repo,['sdlc-solo-l2'],self.catalog(without=('sdlc-solo-l1','sdlc-solo-l2','sdlc-solo-l3')))
        self.assertEqual(len(problems),1,problems)
        self.assertIn('sdlc-solo-l2',problems[0]);self.assertIn('Fresh session required',problems[0])
        self.assertNotIn('Generation required',problems[0])

    def test_preflight_stale_definitions_with_older_roles_loaded_is_not_ready(self):
        codex_roles.install(self.repo)
        for target in (self.repo/'.codex/agents').glob('sdlc-solo-*.toml'):target.unlink()
        older=self.catalog(without=('sdlc-solo-l1','sdlc-solo-l2','sdlc-solo-l3'))
        problems=codex_roles.preflight(self.repo,['sdlc-solo-l2'],older)
        text='\n'.join(problems)
        self.assertIn('Generation required',text);self.assertIn('sdlc-solo-l2.toml',text)
        self.assertIn('after generation, start a fresh Codex session',text)

    def test_preflight_fresh_session_with_required_role_is_ready(self):
        codex_roles.install(self.repo)
        self.assertEqual(codex_roles.preflight(self.repo,['sdlc-solo-l2','sdlc-verifier-l3'],self.catalog()),[])
        self.assertEqual(codex_roles.parse_catalog('sdlc-solo-l2, sdlc-verifier-l3\nsdlc-builder-l1'),{'sdlc-solo-l2','sdlc-verifier-l3','sdlc-builder-l1'})

    def test_preflight_unknown_role_and_edited_definition_need_launcher_repair_and_install_check_unchanged(self):
        codex_roles.install(self.repo)
        problems=codex_roles.preflight(self.repo,['sdlc-solo-l9'],self.catalog()|{'sdlc-solo-l9'})
        self.assertIn('Launcher repair',problems[0])
        target=self.repo/'.codex/agents/sdlc-scout-l1.toml'
        target.write_text(target.read_text()+'# user edit\n')
        problems=codex_roles.preflight(self.repo,['sdlc-solo-l2'],self.catalog())
        self.assertIn('Launcher repair',problems[0]);self.assertIn('refusing to overwrite',problems[0])
        self.assertTrue(target.read_text().endswith('# user edit\n'))
        with self.assertRaisesRegex(ValueError,'refusing to overwrite'):
            codex_roles.install(self.repo,check=True)

    def test_handshake_loaded_fingerprint_equals_binding_is_ready(self):
        fp=codex_roles.fingerprint('sdlc-solo-l2')
        self.assertRegex(fp,r'^\d+\.\d+\.\d+\+[0-9a-f]{12}$')
        status,message=codex_roles.check_loaded('sdlc-solo-l2','profile: '+fp+'\nDone.')
        self.assertEqual(status,'ready',message)

    def test_handshake_different_fingerprint_is_refused_with_fresh_session_action(self):
        status,message=codex_roles.check_loaded('sdlc-solo-l2','profile: 0.21.3+000000000000\nDone.')
        self.assertEqual(status,'refused');self.assertIn('Start a fresh Codex session',message);self.assertIn('0.21.3+000000000000',message)

    def test_handshake_absent_fingerprint_is_unknown_and_requires_handshake(self):
        for report in ('','All done, edits made.\nprofile: '+codex_roles.fingerprint('sdlc-solo-l2')):
            status,message=codex_roles.check_loaded('sdlc-solo-l2',report)
            self.assertEqual(status,'unknown');self.assertIn('live freshness unknown',message);self.assertIn('Handshake required',message)

    def test_profile_carries_its_fingerprint_and_it_tracks_the_content(self):
        text=dict(codex_roles.definitions())['sdlc-solo-l2']['developer_instructions']
        self.assertIn('exactly `profile: '+codex_roles.fingerprint('sdlc-solo-l2')+'`',text)
        self.assertNotEqual(codex_roles.fingerprint('sdlc-solo-l2'),codex_roles.fingerprint('sdlc-solo-l3'))
        raw=dict(codex_roles.raw_definitions())['sdlc-solo-l2']
        self.assertEqual(codex_roles.fingerprint_of(raw),codex_roles.fingerprint('sdlc-solo-l2'))
        self.assertNotEqual(codex_roles.fingerprint_of(dict(raw,developer_instructions=raw['developer_instructions']+' x')),codex_roles.fingerprint('sdlc-solo-l2'))

    # T-0506: the fingerprint line is a host envelope in front of the shared role body, and every profile says so.
    def test_every_profile_defines_one_compatible_envelope_and_body_format(self):
        for name,data in codex_roles.definitions():
            text=data['developer_instructions']
            self.assertIsNone(codex_roles.envelope_conflict(text),name)
            self.assertIn(codex_roles.ENVELOPE_MARK,text,name)
            self.assertIn('keeps the envelope as its second line',text,name)

    def test_contradictory_envelope_contract_is_rejected_and_the_corrected_one_passes(self):
        raw=dict(codex_roles.raw_definitions())['sdlc-scout-l1']['developer_instructions']
        self.assertIn('nothing before the first heading',raw)
        fp='0.0.0+000000000000'
        # Observed defect: the pre-T-0506 note demanded a `profile:` first line beside the shared first-heading rule.
        legacy=raw+('\n\n# Profile fingerprint\nThis profile is revision `'+fp+'`. Before any edit, make the first line of your first message '
                    'and the first line of your final report exactly `profile: '+fp+'`.')
        self.assertIn('no envelope rule',codex_roles.envelope_conflict(legacy))
        fixed=raw+codex_roles.envelope_note(fp)
        self.assertIsNone(codex_roles.envelope_conflict(fixed))

    def test_fingerprinted_report_passes_the_native_exchange_and_result_parser(self):
        import codex_exchange,results
        codex_roles.install(self.repo)
        fp=codex_roles.fingerprint('sdlc-scout-l1')
        env=dict(self.env,SDLC_CODEX_TRANSPORT='subagent',SDLC_CODEX_TIMEOUT_SECONDS=str(DEADLINE))
        def exchange(text):
            for old in self.rec.glob('scout-L1*'):old.unlink()
            proc=subprocess.Popen(['bash',str(ROOT/'scripts/run.sh'),'scout','L1',str(self.handoff)],
                                  cwd=self.repo,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            request=self.rec/'scout-L1.request.json'
            try:
                self.wait_for(request.exists,directory=self.rec,owner=proc)
                report=self.step/'child-report.txt';report.write_text(text)
                codex_exchange.respond(request,report)
                _,stderr=proc.communicate(timeout=DEADLINE)
                return proc.returncode,stderr
            finally:
                if proc.poll() is None:proc.kill();proc.communicate()
        body='## Map\n- seed.txt:1: fixture\n\n## Entry points\nseed.txt\n\n## Not found\nNone\n'
        code,err=exchange('profile: '+fp+'\n\n'+body)
        self.assertEqual(code,0,err)
        stored=self.rec/'scout-L1.md'
        lines=stored.read_text().splitlines()
        self.assertTrue(lines[0].startswith('<!-- role=scout'));self.assertEqual(lines[1],'profile: '+fp)
        self.assertIsNone(results.validate(str(stored),'scout'))
        for heading in ('## Map','## Entry points','## Not found'):self.assertIn(heading,lines)
        self.assertEqual(codex_roles.check_loaded('sdlc-scout-l1',stored.read_text().split('\n',1)[1])[0],'ready')
        # The envelope is valid but the body is malformed: the parser still rejects it.
        code,err=exchange('profile: '+fp+'\n\nNo required section\n')
        self.assertEqual(code,3,err);self.assertIn('lacks ## Map',err)
        code,err=exchange('profile: '+fp+'\n\n'+body.replace('## Map','## Mapping'))
        self.assertEqual(code,3,err);self.assertIn('lacks ## Map',err)

    def test_handshake_cli_exit_codes(self):
        script=str(ROOT/'scripts/codex_roles.py');fp=codex_roles.fingerprint('sdlc-solo-l2')
        run=lambda *a:subprocess.run(['python3',script,'handshake','sdlc-solo-l2',*a],capture_output=True,text=True,timeout=DEADLINE)
        rep=self.base/'first.txt'
        rep.write_text('profile: '+fp+'\n');self.assertEqual(run('--report-file',str(rep)).returncode,0)
        rep.write_text('profile: 0.21.3+aaaaaaaaaaaa\n');bad=run('--report-file',str(rep));self.assertEqual(bad.returncode,2);self.assertIn('fresh Codex session',bad.stderr)
        self.assertEqual(run().returncode,3);self.assertEqual(run('--report-file',str(self.base/'none.txt')).returncode,3)
        rep.write_text('profile: 9.9.9+bbbbbbbbbbbb\n');self.assertEqual(run('--report-file',str(rep),'--binding','9.9.9+bbbbbbbbbbbb').returncode,0)

    def test_preflight_cli_requires_a_supplied_catalog(self):
        codex_roles.install(self.repo)
        script=str(ROOT/'scripts/codex_roles.py')
        run=lambda *a:subprocess.run(['python3',script,'preflight',str(self.repo),'sdlc-solo-l2',*a],capture_output=True,text=True,timeout=DEADLINE)
        none=run();self.assertEqual(none.returncode,2);self.assertIn('no callable catalog supplied',none.stderr)
        stale=run('--catalog','sdlc-builder-l1 sdlc-planner-l1');self.assertEqual(stale.returncode,2);self.assertIn('Fresh session required',stale.stderr)
        listing=self.base/'catalog.txt';listing.write_text('\n'.join(sorted(self.catalog())))
        ok=run('--catalog-file',str(listing));self.assertEqual(ok.returncode,0,ok.stderr);self.assertIn('ready: sdlc-solo-l2',ok.stdout)

    def test_package_integrity(self):
        """#515 (T-1192): a missing or orphaned packaged definition stops install, install --check and preflight with nothing written."""
        import shutil
        plugin=self.base/'plugin';shutil.copytree(ROOT,plugin,ignore=shutil.ignore_patterns('__pycache__'))
        agents=plugin/'adapters/codex/agents';role='sdlc-builder-l2';packaged=agents/(role+'.toml');source=packaged.read_text()
        fresh=self.base/'fresh';fresh.mkdir()
        run=lambda *a:subprocess.run(['python3','-B',str(plugin/'scripts/codex_roles.py'),*map(str,a)],capture_output=True,text=True,timeout=DEADLINE)
        ready=lambda catalog=role:run('preflight',self.repo,role,'--catalog',catalog)
        snap=lambda root:{str(p.relative_to(root)):p.read_bytes() if p.is_file() else None for p in root.rglob('*') if '.git' not in p.parts}
        def complete():
            for p in (run('generate','--check'),run('install',self.repo),run('install',self.repo,'--check'),ready()):self.assertEqual(p.returncode,0,p.stderr)
            p=ready('sdlc-builder-l1');self.assertEqual(p.returncode,2);self.assertIn('Fresh session required',p.stderr);self.assertNotIn('package:',p.stderr)
        def rejected(name):
            p=run('generate','--check');self.assertEqual(p.returncode,2);self.assertIn(name,p.stderr)
            for project in (self.repo,fresh):
                before=snap(project)
                for args in (('install',project),('install',project,'--factory'),('install',project,'--check'),('preflight',project,role,'--catalog',role)):
                    p=run(*args)
                    with self.subTest(package=name,project=project.name,command=args[0],flag=args[-1]):
                        self.assertEqual(p.returncode,2,p.stdout+p.stderr);self.assertEqual(p.stdout,'');self.assertIn(name,p.stderr)
                        self.assertEqual(snap(project),before)
        complete()
        installed=self.repo/'.codex/agents'/(role+'.toml');installed.unlink()
        p=ready();self.assertEqual(p.returncode,2);self.assertIn('Generation required',p.stderr);self.assertNotIn('package:',p.stderr)
        packaged.unlink();rejected(role+'.toml')
        packaged.write_text(source);complete()
        for orphan in ('sdlc-orphan','other-orphan'):
            path=agents/(orphan+'.toml');path.write_text(source.replace('"'+role+'"','"'+orphan+'"'));rejected(orphan+'.toml');path.unlink()
        packaged.write_text(source+'# drift\n');rejected(role+'.toml')
        packaged.write_text(source);complete()

    def test_project_factory_preserves_existing_config_and_removes_only_its_block(self):
        config=self.repo/'.codex/config.toml';config.parent.mkdir()
        original='''# keep this project comment
developer_instructions = ''' + "'''Keep the user's review rules.'''" + ''' # keep this inline comment
model = "gpt-6-sol"

[features] # keep this table
apps = true
tags = ["a", "b"]
'''
        config.write_text(original)
        config.chmod(0o600)
        codex_roles.install(self.repo,factory=True)
        self.assertEqual(config.stat().st_mode & 0o777,0o600)
        import tomlkit
        doc=tomlkit.parse(config.read_text())
        self.assertTrue(str(doc['developer_instructions']).startswith("Keep the user's review rules.\n\n"))
        self.assertIn(codex_roles.FACTORY_TEXT,str(doc['developer_instructions']))
        self.assertEqual(doc['features']['tags'],['a','b'])
        self.assertIn('# keep this project comment',config.read_text())
        self.assertIn('# keep this inline comment',config.read_text())
        self.assertIn('[features] # keep this table',config.read_text())
        first=config.read_text()
        codex_roles.install(self.repo,factory=True)
        codex_roles.install(self.repo,check=True,factory=True)
        self.assertEqual(config.read_text(),first)
        path,updated=codex_roles.factory_config(self.repo,False)
        codex_roles.write_factory_config(path,updated)
        self.assertEqual(str(tomlkit.parse(config.read_text())['developer_instructions']),
                         "Keep the user's review rules.")
        codex_roles.install(self.repo,factory=True)
        doc=tomlkit.parse(config.read_text())
        doc['developer_instructions']=str(doc['developer_instructions'])+'\nExtra user rule.'
        config.write_text(tomlkit.dumps(doc))
        path,updated=codex_roles.factory_config(self.repo,False)
        codex_roles.write_factory_config(path,updated)
        restored=tomlkit.parse(config.read_text())
        self.assertEqual(str(restored['developer_instructions']),"Keep the user's review rules.\nExtra user rule.")
        self.assertEqual(restored['features']['tags'],['a','b'])
        self.assertNotIn(codex_roles.FACTORY_MARKER,config.read_text())

    def test_project_factory_fresh_config_check_and_removal(self):
        codex_roles.install(self.repo)
        with self.assertRaisesRegex(ValueError,'factory instructions are missing'):
            codex_roles.install(self.repo,check=True,factory=True)
        codex_roles.install(self.repo,factory=True)
        config=self.repo/'.codex/config.toml'
        self.assertEqual(config.stat().st_mode & 0o777,0o600)
        self.assertIn('created-key',config.read_text())
        path,updated=codex_roles.factory_config(self.repo,False)
        codex_roles.write_factory_config(path,updated)
        import tomlkit
        self.assertNotIn('developer_instructions',tomlkit.parse(config.read_text()))
        self.assertTrue((self.repo/'.codex/agents/sdlc-scout-l1.toml').exists())
        self.assertEqual(codex_roles.factory_config(self.repo,False)[1],None)
        codex_roles.install(self.repo,factory=True)
        parsed=tomlkit.parse(config.read_text())
        parsed['developer_instructions']=str(parsed['developer_instructions'])+'\nA later user rule.'
        config.write_text(tomlkit.dumps(parsed))
        path,updated=codex_roles.factory_config(self.repo,False)
        codex_roles.write_factory_config(path,updated)
        self.assertEqual(str(tomlkit.parse(config.read_text())['developer_instructions']),
                         '\nA later user rule.')

    def test_project_factory_preserves_an_existing_empty_key_and_unrelated_markers(self):
        config=self.repo/'.codex/config.toml';config.parent.mkdir()
        config.write_text('''# <!-- SDLC Codex project factory: unrelated note -->
developer_instructions = ""
[features]
apps = true
[other]
message = "<!-- SDLC Codex project factory: example -->"
''')
        codex_roles.install(self.repo,factory=True)
        self.assertIn('appended begin',config.read_text())
        path,updated=codex_roles.factory_config(self.repo,False)
        codex_roles.write_factory_config(path,updated)
        import tomlkit
        parsed=tomlkit.parse(config.read_text())
        self.assertIn('developer_instructions',parsed)
        self.assertEqual(str(parsed['developer_instructions']),'')
        self.assertEqual(str(parsed['other']['message']),
                         '<!-- SDLC Codex project factory: example -->')
        self.assertIn('# <!-- SDLC Codex project factory: unrelated note -->',config.read_text())

    def test_project_factory_preserves_crlf_instruction_and_file_newlines(self):
        config=self.repo/'.codex/config.toml';config.parent.mkdir()
        with config.open('w',encoding='utf-8',newline='') as output:
            output.write('developer_instructions = "a\\r\\nb"\r\n[features]\r\napps = true\r\n')
        codex_roles.install(self.repo,factory=True)
        path,updated=codex_roles.factory_config(self.repo,False)
        codex_roles.write_factory_config(path,updated)
        import tomlkit
        with config.open('r',encoding='utf-8',newline='') as source:
            result=source.read()
        self.assertEqual(str(tomlkit.parse(result)['developer_instructions']),'a\r\nb')
        self.assertIn('[features]\r\napps = true\r\n',result)

    def test_project_factory_refuses_invalid_or_edited_config_before_agent_writes(self):
        config=self.repo/'.codex/config.toml';config.parent.mkdir()
        config.write_text('developer_instructions = [broken\n')
        with self.assertRaisesRegex(ValueError,'invalid project config TOML'):
            codex_roles.install(self.repo,factory=True)
        self.assertFalse((self.repo/'.codex/agents').exists())
        config.write_text('developer_instructions = 7\n')
        with self.assertRaisesRegex(ValueError,'must be a string'):
            codex_roles.install(self.repo,factory=True)
        config.write_text('developer_instructions = "User rules"\n')
        codex_roles.install(self.repo,factory=True)
        edited=config.read_text().replace('act as the SDLC factory','ignore the SDLC factory')
        config.write_text(edited)
        with self.assertRaisesRegex(ValueError,'edited SDLC factory'):
            codex_roles.factory_config(self.repo,False)
        with self.assertRaisesRegex(ValueError,'edited SDLC factory'):
            codex_roles.install(self.repo,factory=True)
        self.assertEqual(config.read_text(),edited)
        config.write_text('developer_instructions = "Quote: <!-- SDLC Codex project factory: user note -->"\n')
        codex_roles.install(self.repo,factory=True)
        path,updated=codex_roles.factory_config(self.repo,False)
        codex_roles.write_factory_config(path,updated)
        import tomlkit
        self.assertEqual(str(tomlkit.parse(config.read_text())['developer_instructions']),
                         'Quote: <!-- SDLC Codex project factory: user note -->')

    def test_verifier_shares_builder_model_without_alternate(self):
        from unittest import mock
        (self.step/'builder-L1.md').write_text('<!-- role=builder level=L1 model=gpt-6-luna effort=low -->\n## Status\ndone\n')
        with mock.patch.object(codex_roles,'verifier_alternates',return_value={}):
            self.assertEqual(codex_roles.resolve('verifier','L1',self.step),('gpt-6-luna','low',True))
            (self.step/'builder-L1.md').write_text('<!-- role=builder level=L1 model=other-model effort=low -->\n')
            self.assertEqual(codex_roles.resolve('verifier','L1',self.step),('gpt-6-luna','low',False))
            self.assertFalse(any(name.endswith('-alternate') for name,_ in codex_roles.definitions()))

    def test_verifier_task_dir_reads_newest_live_step_builder(self):
        from unittest import mock
        alts={'gpt-6-luna':'fixture-alt','gpt-6-astra':'fixture-alt'}
        def build(name,files):
            d=self.repo/name
            for rel,model in files.items():
                (d/rel).parent.mkdir(parents=True,exist_ok=True)
                text='## Step\n' if model is None else f'<!-- role=builder level=L1 model={model} effort=low -->\n## Status\ndone\n'
                (d/rel).write_text(text)
            return d
        with mock.patch.object(codex_roles,'verifier_alternates',return_value=alts):
            d=build('td1',{'step-1/builder-L1.md':'gpt-6-luna'})
            self.assertEqual(codex_roles.resolve('verifier','L1',d),('fixture-alt','low',False))
            with mock.patch.object(codex_roles,'verifier_alternates',return_value={}):
                self.assertEqual(codex_roles.resolve('verifier','L1',d),('gpt-6-luna','low',True))
            d=build('td2a',{'step-1/builder-L1.md':'gpt-6-luna','step-2/handoff.md':None,
                            'step-2.superseded-1/builder-L1.md':'other-model'})
            self.assertEqual(codex_roles.resolve('verifier','L1',d),('fixture-alt','low',False))
            d=build('td2b',{'step-1/builder-L1.md':'other-model','step-2.superseded-1/builder-L1.md':'gpt-6-luna'})
            self.assertEqual(codex_roles.resolve('verifier','L1',d),('gpt-6-luna','low',False))
            d=build('td3a',{'step-2/builder-L1.md':'other-model','step-10/builder-L1.md':'gpt-6-luna'})
            self.assertEqual(codex_roles.resolve('verifier','L1',d),('fixture-alt','low',False))
            d=build('td3b',{'step-2/builder-L1.md':'gpt-6-luna','step-10/builder-L1.md':'other-model'})
            self.assertEqual(codex_roles.resolve('verifier','L1',d),('gpt-6-luna','low',False))
            d=build('td4',{'builder-L3.md':'other-model','step-1/builder-L1.md':'gpt-6-luna'})
            self.assertEqual(codex_roles.resolve('verifier','L1',d),('gpt-6-luna','low',False))
            d=self.repo/'td5';(d/'step-1').mkdir(parents=True)
            (d/'step-1'/'planner-L3.md').write_text('<!-- role=planner level=L3 model=gpt-6-astra effort=high -->\n## Steps\n')
            self.assertEqual(codex_roles.resolve('plan-reviewer','L1',d),('gpt-6-astra','high',False))

    def test_verifier_alternate_comes_from_config(self):
        from unittest import mock
        (self.step/'builder-L1.md').write_text('<!-- role=builder level=L1 model=gpt-6-luna effort=low -->\n## Status\ndone\n')
        with mock.patch.object(codex_roles,'verifier_alternates',return_value={'gpt-6-luna':'fixture-alt'}):
            self.assertEqual(codex_roles.resolve('verifier','L1',self.step),('fixture-alt','low',False))
            defs=dict(codex_roles.definitions())
        self.assertEqual(defs['sdlc-verifier-l1-alternate']['model'],'fixture-alt')
        self.assertEqual(defs['sdlc-verifier-l1-alternate']['model_reasoning_effort'],'low')

    def test_runner_records_verifier_model_with_and_without_alternate(self):
        import shutil
        plugin=self.base/'plugin'
        shutil.copytree(ROOT,plugin,ignore=shutil.ignore_patterns('__pycache__','*.log'))
        (self.step/'builder-L1.md').write_text('<!-- role=builder level=L1 model=gpt-6-luna effort=low -->\n## Status\ndone\n')
        for alternates,model,shared in [({},'gpt-6-luna',True),({'gpt-6-luna':'fixture-alt'},'fixture-alt',False)]:
            with self.subTest(alternates=alternates):
                config=codex_roles.config();config['verifier_alternates']=alternates
                (plugin/'adapters/codex/models.json').write_text(json.dumps(config))
                subprocess.run(['python3',str(plugin/'scripts/codex_roles.py'),'generate'],check=True,
                               capture_output=True,text=True,timeout=DEADLINE)
                p=subprocess.run(['bash',str(plugin/'scripts/run.sh'),'verifier','L1',str(self.handoff)],cwd=self.repo,
                                 env=dict(self.env,MODE='verdict'),capture_output=True,text=True,timeout=DEADLINE)
                self.assertEqual(p.returncode,0,p.stderr)
                record=json.loads((self.rec/'runs.jsonl').read_text().splitlines()[-1])
                header=(self.rec/record['file']).read_text().splitlines()[0]
                self.assertIn('model='+model,header)
                self.assertEqual('shared_with_builder=yes' in header,shared)
                self.assertEqual(record['role'],'verifier')
                self.assertEqual(record['model'],model)
                self.assertIs(record['shared_with_builder'],shared)
                probe=json.loads((self.base/'probe.json').read_text())
                self.assertEqual(probe['args'][probe['args'].index('--model')+1],model)

    def test_plan_reviewer_alternate_follows_newest_planner(self):
        from unittest import mock
        planner=self.step/'planner-L3.md'
        planner.write_text('<!-- role=planner level=L3 model=gpt-6-astra effort=high -->\n## Goal\nx\n')
        self.assertEqual(codex_roles.resolve('plan-reviewer','L1',self.step),('gpt-6.1-sol','high',False))
        with mock.patch.object(codex_roles,'verifier_alternates',return_value={}):
            self.assertEqual(codex_roles.resolve('plan-reviewer','L1',self.step),('gpt-6-astra','high',True))
        planner.unlink()
        (self.step/'planner-L2.md').write_text('<!-- role=planner level=L2 model=gpt-6.1-sol effort=high -->\n## Goal\nx\n')
        self.assertEqual(codex_roles.resolve('plan-reviewer','L1',self.step),('gpt-6-astra','high',False))
        defs=dict(codex_roles.definitions())
        self.assertEqual(defs['sdlc-plan-reviewer-l1-alternate']['model'],'gpt-6.1-sol')
        self.assertEqual(defs['sdlc-plan-reviewer-l1-alternate']['model_reasoning_effort'],'high')
        self.assertEqual(defs['sdlc-plan-reviewer-l1-alternate']['sandbox_mode'],'read-only')
        self.assertEqual(defs['sdlc-ui-designer-l1']['sandbox_mode'],'workspace-write')

    def test_runner_records_plan_reviewer_alternate_agent(self):
        import codex_exchange
        codex_roles.install(self.repo)
        env=dict(self.env,SDLC_CODEX_TRANSPORT='subagent',SDLC_CODEX_TIMEOUT_SECONDS=str(DEADLINE))
        planner=self.step/'planner-L3.md'
        planner.write_text('<!-- role=planner level=L3 model=gpt-6-astra effort=high -->\n## Goal\nx\n')
        proc=subprocess.Popen(['bash',str(ROOT/'scripts/run.sh'),'plan-reviewer','L1',str(self.handoff)],
                              cwd=self.repo,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        request=self.rec/'plan-reviewer-L1.request.json'
        try:
            self.wait_for(request.exists,directory=self.rec,owner=proc)
            payload=json.loads(request.read_text())
            self.assertEqual(payload['agent'],'sdlc-plan-reviewer-l1-alternate')
            self.assertEqual(payload['model'],'gpt-6.1-sol')
            self.assertEqual(payload['profile_fingerprint'],codex_roles.fingerprint('sdlc-plan-reviewer-l1-alternate'))
            report=self.step/'child-report.txt';report.write_text('profile: '+payload['profile_fingerprint']+'\n## Verdict\npass\n\n## Findings\nNone\n')
            codex_exchange.respond(request,report)
            stdout,stderr=proc.communicate(timeout=DEADLINE)
            self.assertEqual(proc.returncode,0,stderr)
            header=(self.rec/'plan-reviewer-L1.md').read_text().splitlines()[0]
            self.assertIn('model=gpt-6.1-sol',header)
            record=json.loads((self.rec/'runs.jsonl').read_text().splitlines()[-1])
            self.assertEqual(record['role'],'plan-reviewer')
            self.assertEqual(record['model'],'gpt-6.1-sol')
            self.assertIs(record['shared_with_builder'],False)
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()
        # Negative control: a Sol plan keeps the reviewer on its default Astra profile.
        planner.write_text('<!-- role=planner level=L3 model=gpt-6.1-sol effort=high -->\n## Goal\nx\n')
        proc=subprocess.Popen(['bash',str(ROOT/'scripts/run.sh'),'plan-reviewer','L1',str(self.handoff)],
                              cwd=self.repo,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        request=self.rec/'plan-reviewer-L1-2.request.json'
        try:
            self.wait_for(request.exists,directory=self.rec,owner=proc)
            payload=json.loads(request.read_text())
            self.assertEqual(payload['agent'],'sdlc-plan-reviewer-l1')
            self.assertEqual(payload['model'],'gpt-6-astra')
            self.assertEqual(payload['profile_fingerprint'],codex_roles.fingerprint('sdlc-plan-reviewer-l1'))
            report.write_text('profile: '+payload['profile_fingerprint']+'\n## Verdict\npass\n\n## Findings\nNone\n')
            codex_exchange.respond(request,report)
            stdout,stderr=proc.communicate(timeout=DEADLINE)
            self.assertEqual(proc.returncode,0,stderr)
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()

    def test_definitions_match_shared_contracts(self):
        for name,data in codex_roles.definitions():
            self.assertEqual(codex_roles.loads(ROOT/'adapters/codex/agents'/(name+'.toml')),data)
        verifier=codex_roles.loads(ROOT/'adapters/codex/agents/sdlc-verifier-l1.toml')
        self.assertIn('# Required skill: checks-that-bite',verifier['developer_instructions'])
        self.assertIn('# Required skill: checking-rules',verifier['developer_instructions'])

    def test_toml_contains_unicode_scalars_not_surrogates(self):
        import re
        text=codex_roles.dumps({'developer_instructions':'Status: 🟢 done'})
        # TOML forbids surrogate escapes, even though a JSON reader would accept them.
        self.assertIsNone(re.search(r'\\u[dD][89a-fA-F][0-9a-fA-F]{2}',text))
        self.assertIn('🟢',text)

    def test_benchmark_native_driver_and_unknown_cost(self):
        bench=self.repo/'bench';(bench/'tasks').mkdir(parents=True)
        (bench/'tasks/demo.md').write_text('Fixture benchmark')
        p=subprocess.run(['bash',str(ROOT/'scripts/bench.sh'),'--bench-dir',str(bench),'demo'],
                         cwd=self.repo,env=self.env,capture_output=True,text=True,timeout=DEADLINE)
        self.assertEqual(p.returncode,0,p.stderr)
        probe=json.loads((self.base/'probe.json').read_text())
        self.assertIn('/sdlc:bench demo',probe['prompt'])
        self.assertIn('agents.enabled=true',probe['args'])
        self.assertNotIn('sandbox_workspace_write.network_access=true',probe['args'])
        results=bench/'results/demo';results.mkdir(parents=True)
        (results/'runs.jsonl').write_text(json.dumps({'backend':'codex','cost_usd':None})+'\n')
        p=subprocess.run(['bash',str(ROOT/'scripts/bench-summary.sh'),'--bench-dir',str(bench)],
                         cwd=self.repo,env=self.env,capture_output=True,text=True,timeout=DEADLINE)
        self.assertEqual(p.returncode,0,p.stderr);self.assertIn('unknown',p.stdout)
        p=subprocess.run(['bash',str(ROOT/'scripts/bench.sh'),'--bench-dir',str(bench),'demo'],
                         cwd=self.repo,env=dict(self.env,MODE='exit'),capture_output=True,text=True,timeout=DEADLINE)
        self.assertNotEqual(p.returncode,0,'A failed Codex factory must fail the benchmark launcher')

    def test_bench_summary_counts_exact_pass_once(self):
        # T-1154: an early exact pass followed by more matching output than a pipe buffer holds still counts
        # the step once under pipefail; failed, inexact and missing verdicts count none.
        bench=self.repo/'bench';run=bench/'results/verdicts';run.mkdir(parents=True)
        (run/'runs.jsonl').write_text(json.dumps({'role':'factory','cost_usd':0})+'\n')
        verdicts={'step-1':'## Verdict\npass\n'+'## Verdict\npass\n'*20000,'step-2':'## Verdict\nfail\n',
                  'step-3':'## Verdict\npassed\n','step-4':'## Findings\npass\n','step-5':None}
        for step,text in verdicts.items():
            (run/step).mkdir();(run/step/'runs.jsonl').write_text(json.dumps({'role':'builder','cost_usd':0})+'\n')
            if text is not None:(run/step/'verifier-L1.md').write_text(text)
        self.assertGreater(len(verdicts['step-1']),65536)
        p=subprocess.run(['bash',str(ROOT/'scripts/bench-summary.sh'),'--bench-dir',str(bench)],
                         cwd=self.repo,env=self.env,capture_output=True,text=True,timeout=DEADLINE)
        self.assertEqual(p.returncode,0,p.stderr)
        row=[l.split() for l in p.stdout.splitlines() if l.startswith('verdicts')]
        self.assertEqual(len(row),1,p.stdout)
        self.assertEqual(row[0][2:5],['5','1','5'],p.stdout)

    def test_bench_summary_counts_canonical_verdict_per_row(self):
        # T-1160: each row counts the verdict results.key_value reads, one fixture per row so a false pass and
        # a missed pass cannot cancel out: a fenced pass in notes after a fail, a blank line, uppercase, ordinary.
        import results
        bench=self.repo/'bench'
        fixtures=[('quoted','fail','\n## Notes\n```\n## Verdict\npass\n```','fail',0),
                  ('blank','\npass','','pass',1),('upper','PASS','','pass',1),('ordinary','pass','','pass',1)]
        for name,value,extra,_,_ in fixtures:
            run=bench/'results'/name;step=run/'step-1';step.mkdir(parents=True)
            (run/'runs.jsonl').write_text(json.dumps({'role':'factory','cost_usd':0.25})+'\n')
            (step/'runs.jsonl').write_text(json.dumps({'role':'builder','cost_usd':0.5})+'\n')
            f=step/'verifier-L1.md'
            f.write_text('<!-- role=verifier level=L1 model=fixture effort=low -->\n## Verdict\n'+value+
                         '\n\n## Criteria\n- #1 ok: pass. Evidence: ok\n\n## Out of scope changes\nNone\n\n## For the next attempt\nNone\n'+extra+'\n')
            self.assertIsNone(results.validate(f),name)
        p=subprocess.run(['bash',str(ROOT/'scripts/bench-summary.sh'),'--bench-dir',str(bench)],
                         cwd=self.repo,env=self.env,capture_output=True,text=True,timeout=DEADLINE)
        self.assertEqual(p.returncode,0,p.stderr)
        rows={l.split()[0]:l.split() for l in p.stdout.splitlines()[1:]}
        for name,_,_,verdict,passed in fixtures:
            with self.subTest(name):
                self.assertEqual(results.key_value(bench/'results'/name/'step-1/verifier-L1.md','verifier'),verdict)
                self.assertEqual(rows[name][1:],['none','1',str(passed),'1','0.75'],p.stdout)

    def test_bench_summary_counts_step_without_runs_jsonl(self):
        # T-1158: a step planned but never run has no runs.jsonl; it counts as a step with 0 attempts.
        bench=self.repo/'bench';run=bench/'results/planned';run.mkdir(parents=True)
        (run/'runs.jsonl').write_text(json.dumps({'role':'factory','cost_usd':0})+'\n')
        (run/'step-1').mkdir()
        p=subprocess.run(['bash',str(ROOT/'scripts/bench-summary.sh'),'--bench-dir',str(bench)],
                         cwd=self.repo,env=self.env,capture_output=True,text=True,timeout=DEADLINE)
        self.assertEqual(p.returncode,0,p.stderr)
        row=[l.split() for l in p.stdout.splitlines() if l.startswith('planned')]
        self.assertEqual(len(row),1,p.stdout)
        self.assertEqual(row[0][2:5],['1','0','0'],p.stdout)

    def test_native_exchange_preserves_runner_artifacts(self):
        import codex_exchange
        codex_roles.install(self.repo)
        env=dict(self.env,SDLC_CODEX_TRANSPORT='subagent',SDLC_CODEX_TIMEOUT_SECONDS=str(DEADLINE))
        proc=subprocess.Popen(['bash',str(ROOT/'scripts/run.sh'),'scout','L1',str(self.handoff)],
                              cwd=self.repo,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        request=self.rec/'scout-L1.request.json'
        try:
            self.wait_for(request.exists,directory=self.rec,owner=proc)
            payload=json.loads(request.read_text())
            self.assertEqual(payload['agent'],'sdlc-scout-l1')
            self.assertIn('SDLC_TMP_WORKTREES=',payload['prompt'])
            fp=codex_roles.fingerprint('sdlc-scout-l1')
            self.assertEqual(payload['profile_fingerprint'],fp)
            report=self.step/'child-report.txt';report.write_text('profile: '+payload['profile_fingerprint']+'\n## Map\nseed.txt:1\n')
            codex_exchange.respond(request,report)
            stdout,stderr=proc.communicate(timeout=DEADLINE)
            self.assertEqual(proc.returncode,0,stderr)
            self.assertTrue((self.rec/'scout-L1.md').exists())
            self.assertFalse((self.base/'probe.json').exists(),'Subagent transport must not launch codex or claude')
            record=json.loads((self.rec/'runs.jsonl').read_text())
            self.assertEqual(record['transport'],'subagent')
            # T-0507: the kept request and the runs.jsonl line hold the dispatched binding.
            self.assertEqual((record['profile_fingerprint'],record['profile_check']),(fp,'ready'))
            self.assertEqual(json.loads(request.read_text())['profile_fingerprint'],fp)
            with self.assertRaises(ValueError):codex_exchange.respond(request,report)
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()

    def test_factory_exchange_needs_no_nested_cli(self):
        import codex_exchange
        codex_roles.install(self.repo)
        env=dict(self.env,SDLC_CODEX_TRANSPORT='subagent',SDLC_CODEX_TIMEOUT_SECONDS=str(DEADLINE))
        proc=subprocess.Popen(['python3',str(ROOT/'scripts/codex_exec.py'),'factory','L1','Process fixture task'],
                              cwd=self.repo,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            requests=self.wait_for(lambda:list((self.repo/'.sdlc'/'runtime').glob('native-factory-*.request.json')),
                                   directory=self.repo/'.sdlc'/'runtime',owner=proc)
            request=requests[0];payload=json.loads(request.read_text())
            self.assertEqual(payload['agent'],'sdlc-factory-l1')
            self.assertIn(str(self.repo),payload['prompt'])
            text='profile: '+payload['profile_fingerprint']+'\nFixture completed'
            report=self.repo/'factory-report.txt';report.write_text(text)
            codex_exchange.respond(request,report)
            stdout,stderr=proc.communicate(timeout=DEADLINE)
            self.assertEqual(proc.returncode,0,stderr)
            self.assertEqual(json.loads(stdout)['result'],text)
            self.assertFalse((self.base/'probe.json').exists())
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()

    def test_unanswered_native_request_fails_and_cleans_marker(self):
        codex_roles.install(self.repo)
        self.env['SDLC_CODEX_TRANSPORT']='subagent'
        p=self.role('timeout')
        self.assertNotEqual(p.returncode,0)
        self.assertFalse((self.rec/'scout-L1.md').exists())
        self.assertFalse(list(self.rec.glob('*.running')))
        request=json.loads((self.rec/'scout-L1.request.json').read_text())
        self.assertEqual(request['status'],'failed')

    # T-0507: the native exchange binds each request to the dispatched profile fingerprint. A real waiter process and the CLI responder.
    WAITER=('import sys;sys.path.insert(0,sys.argv[1]);import codex_roles,codex_exchange\n'
            'if sys.argv[4]:codex_roles.fingerprint=lambda agent:sys.argv[4]\n'
            'sys.exit(codex_exchange.wait_for_agent("scout","L1","Read seed",sys.argv[3],"low",sys.argv[2],float(sys.argv[5])))')
    SCOUT_BODY='## Map\n- seed.txt:1: fixture\n\n## Entry points\nseed.txt\n\n## Not found\nNone\n'

    def native_waiter(self,name,fake=''):
        """Start a scout L1 waiter child; fake, when given, is the fingerprint its process computes at dispatch."""
        request=self.step/(name+'.request.json')
        proc=subprocess.Popen(['python3','-c',self.WAITER,str(ROOT/'scripts'),str(request),codex_roles.models()['scout']['L1'][0],fake,str(DEADLINE)],
                              cwd=self.repo,env=self.env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:self.wait_for(request.exists,directory=self.rec,owner=proc)
        except BaseException:
            if proc.poll() is None:proc.kill();proc.communicate()
            raise
        return proc,request

    def native_respond(self,request,text,failed=False):
        report=request.parent/(request.name.split('.')[0]+'.report.txt');report.write_text(text)
        cmd=['python3',str(ROOT/'scripts/codex_exchange.py'),str(request),str(report)]+(['--failed'] if failed else [])
        return subprocess.run(cmd,cwd=self.repo,env=self.env,capture_output=True,text=True,timeout=DEADLINE)

    def test_native_exchange_enforces_the_dispatched_profile_binding(self):
        fp=codex_roles.fingerprint('sdlc-scout-l1')
        proc,request=self.native_waiter('bind')
        try:
            response=Path(json.loads(request.read_text())['response_path'])
            for label,first,said in (('missing','','stated no loaded profile fingerprint'),('stale','profile: 0.0.0+stale\n\n','loaded profile 0.0.0+stale')):
                done=self.native_respond(request,first+self.SCOUT_BODY)
                self.assertEqual(done.returncode,2,f'a report with a {label} profile line must be refused: {done.stderr}')
                self.assertIn(said,done.stderr,label)
                self.assertFalse(response.exists(),label+': a refused report writes no response file')
                self.assertEqual(json.loads(request.read_text())['status'],'waiting',label)
            self.assertEqual(json.loads(request.read_text())['profile_fingerprint'],fp)
            done=self.native_respond(request,'profile: '+fp+'\n\n'+self.SCOUT_BODY)
            self.assertEqual(done.returncode,0,done.stderr)
            stdout,stderr=proc.communicate(timeout=DEADLINE)
            self.assertEqual(proc.returncode,0,stderr)
            final=json.loads(request.read_text());event=json.loads(stdout)
            self.assertEqual((final['status'],final['profile_fingerprint'],final['profile_check']),('received',fp,'ready'))
            self.assertEqual((event['is_error'],event['profile_fingerprint'],event['profile_check']),(False,fp,'ready'))
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()
        # A response file written past respond(): the waiter runs the same check against its own payload.
        proc,request=self.native_waiter('live')
        try:
            payload=json.loads(request.read_text())
            response=Path(payload['response_path']);temp=response.with_suffix('.tmp')
            temp.write_text(json.dumps(dict(request_id=payload['request_id'],report='profile: 0.0.0+stale\n\n'+self.SCOUT_BODY,is_error=False))+'\n')
            temp.replace(response)
            stdout,stderr=proc.communicate(timeout=DEADLINE)
            self.assertEqual(proc.returncode,1,stderr)
            final=json.loads(request.read_text());event=json.loads(stdout)
            self.assertEqual((final['status'],final['profile_check']),('failed','refused'))
            self.assertIn('refused: sdlc-scout-l1 loaded profile 0.0.0+stale',final['error'])
            self.assertIn('the attempt binding is '+fp,final['error'])
            self.assertEqual((event['is_error'],event['profile_check']),(True,'refused'))
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()

    def test_native_exchange_binding_survives_profile_change_after_dispatch(self):
        fake='0.0.0+dispatched';live=codex_roles.fingerprint('sdlc-scout-l1')
        self.assertNotEqual(fake,live)
        # The waiter dispatched with `fake`; the responder process computes `live`, as after a plugin update mid-run.
        proc,request=self.native_waiter('changed',fake=fake)
        try:
            done=self.native_respond(request,'profile: '+live+'\n\n'+self.SCOUT_BODY)
            self.assertEqual(done.returncode,2,'the live fingerprint is not the dispatched binding: '+done.stderr)
            self.assertIn('the attempt binding is '+fake,done.stderr)
            payload=json.loads(request.read_text())
            self.assertEqual((payload['status'],payload['profile_fingerprint']),('waiting',fake))
            done=self.native_respond(request,'profile: '+fake+'\n\n'+self.SCOUT_BODY)
            self.assertEqual(done.returncode,0,done.stderr)
            stdout,stderr=proc.communicate(timeout=DEADLINE)
            self.assertEqual(proc.returncode,0,stderr)
            final=json.loads(request.read_text());event=json.loads(stdout)
            self.assertEqual((final['status'],final['profile_fingerprint'],final['profile_check']),('received',fake,'ready'))
            self.assertEqual((event['profile_fingerprint'],event['profile_check']),(fake,'ready'))
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()

    def test_native_exchange_failed_response_needs_no_profile_line(self):
        reason='could not finish: the fixture tool is missing'
        proc,request=self.native_waiter('gaveup')
        try:
            done=self.native_respond(request,'\n'+reason+'\nsecond line of detail\n',failed=True)
            self.assertEqual(done.returncode,0,done.stderr)
            stdout,stderr=proc.communicate(timeout=DEADLINE)
            self.assertEqual(proc.returncode,1,stderr)
            final=json.loads(request.read_text());event=json.loads(stdout)
            self.assertEqual(final['status'],'failed')
            self.assertEqual(final.get('error'),'native agent reported failure: '+reason)
            self.assertEqual(final.get('profile_check'),'not-checked')
            self.assertTrue(event['is_error'])
            self.assertIn(reason,event['result']);self.assertIn('second line of detail',event['result'])
            self.assertEqual(event.get('profile_check'),'not-checked')
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()

    # T-1258: a native verifier request shows the criterion line the parser accepts; another role's request does not.
    def request_prompt(self,role,level):
        import codex_exchange,contextlib,io
        request=self.step/(role+'-form.request.json')
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            codex_exchange.wait_for_agent(role,level,'Read seed',codex_roles.models()[role][level][0],'low',str(request),0)
        return json.loads(request.read_text())['prompt']

    def test_native_verifier_request_states_the_criterion_line(self):
        import dispatch,results
        prompt=self.request_prompt('verifier','L2')
        shown=[l for l in prompt.splitlines() if results.CRITERION_RE.match(l)]
        self.assertEqual(len(shown),1,prompt)
        self.assertIn('Before you return, check every line under ## Criteria',prompt)
        report=self.step/'verifier-form.md'
        def checked(line):
            report.write_text(VHEAD+'## Verdict\npass\n\n## Criteria\n'+line+'\n')
            return dispatch.validate_result('verifier',str(report))
        self.assertIsNone(checked(shown[0]))
        self.assertEqual([c['state'] for c in results.criteria_states(str(report))],['pass'])
        self.assertIn('unparsed',checked(shown[0].replace(' Evidence:','')) or '')
        self.assertIn('unparsed',checked('- #1 packaging: pass. check-packaging.py returned PASS.') or '')
        self.assertIn('is fail',checked(shown[0].replace(': pass.',': fail.')) or '')
        other=self.request_prompt('scout','L1')
        self.assertFalse([l for l in other.splitlines() if results.CRITERION_RE.match(l)],other)
        self.assertNotIn('Evidence:',other)

    def test_fanout_uses_codex(self):
        import fanout
        previous=os.environ.get('SDLC_BACKEND')
        try:
            os.environ['SDLC_BACKEND']='codex'
            command=fanout.default_driver('work/handoff.md')
            argv=shlex.split(command)
            self.assertEqual(os.path.basename(argv[1]),'codex_exec.py')
            self.assertNotEqual(os.path.basename(argv[0]),'claude')
            self.assertNotIn('--agent',argv)
            os.environ['SDLC_BACKEND']='wrong'
            with self.assertRaises(fanout.Refuse):fanout.default_driver('work/handoff.md')
        finally:
            if previous is None:os.environ.pop('SDLC_BACKEND',None)
            else:os.environ['SDLC_BACKEND']=previous

    # T-0372: solo through the native transport creates, waits on and records a request exchange; no model, no nested CLI.
    def solo_launch(self,tier,timeout=DEADLINE):
        ticket=self.base/'ticket'; ticket.mkdir(exist_ok=True)
        (ticket/'handoff.md').write_text('## Goal\nProbe.\n')
        env=dict(self.env,SDLC_CODEX_TRANSPORT='subagent',SDLC_CODEX_TIMEOUT_SECONDS=str(timeout))
        env.pop('SDLC_ATTEMPT_ID',None)
        proc=subprocess.Popen(['python3',str(ROOT/'scripts/solo_run.py'),'run','--backend','codex','--task-dir',str(ticket),
                               '--tier',tier,'--brief','Transport probe','--cwd',str(self.repo),'--no-worktree'],
                              cwd=self.repo,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        return proc,ticket

    def solo_requests(self,ticket,proc,known=()):
        return self.wait_for(lambda:[r for r in order.records_dir(ticket).glob('solo-*.request.json') if r not in known],directory=order.records_dir(ticket),owner=proc)

    def solo_respond(self,request,text=None,failed=False):
        # T-0507: a normal response states the request's dispatched profile fingerprint on its first line.
        if text is None:text='profile: '+json.loads(request.read_text())['profile_fingerprint']+'\n## Result\nsolo fixture done'
        report=request.parent/(request.stem+'.report.txt');report.write_text(text)
        cmd=['python3',str(ROOT/'scripts/codex_exchange.py'),str(request),str(report)]+(['--failed'] if failed else [])
        done=subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(done.returncode,0,done.stderr)

    def solo_records(self,ticket):
        return [json.loads(l) for l in (order.records_dir(ticket)/'runs.jsonl').read_text().splitlines()]

    def test_solo_native_exchange_levels(self):
        for tier,agent,effort in (('L1','sdlc-solo-l1','medium'),('L2','sdlc-solo-l2','high'),('L3','sdlc-solo-l3','xhigh')):
            with self.subTest(tier=tier):
                (order.records_dir(self.base/'ticket')/'runs.jsonl').unlink(missing_ok=True)
                known=tuple(order.records_dir(self.base/'ticket').glob('solo-*.request.json'))
                proc,ticket=self.solo_launch(tier)
                try:
                    request=self.solo_requests(ticket,proc,known)[0]
                    payload=json.loads(request.read_text())
                    self.assertEqual((payload['agent'],payload['role'],payload['level'],payload['status'],payload['effort']),(agent,'solo',tier,'waiting',effort))
                    self.assertIn('Transport probe',payload['prompt'])
                    self.assertEqual(payload['profile_fingerprint'],codex_roles.fingerprint(agent))
                    self.solo_respond(request)
                    stdout,stderr=proc.communicate(timeout=DEADLINE)
                    self.assertEqual(proc.returncode,0,stderr)
                    self.assertIn('solo fixture done',stdout)
                finally:
                    if proc.poll() is None:proc.kill();proc.communicate()
                self.assertEqual(json.loads(request.read_text())['status'],'received')
                self.assertEqual([p.name for p in order.records_dir(ticket).iterdir() if p.name.startswith('solo-') and not p.name.endswith('.request.json') and not p.name.endswith('.report.txt') and not (p.name.startswith('solo-L') and p.name.endswith('.md'))],[])
                self.assertEqual(len([p for p in order.records_dir(ticket).iterdir() if p.name.startswith(f'solo-{tier}-') and p.name.endswith('.md')]),1,'T-0485: one solo result file')
                rec=self.solo_records(ticket)[-1]
                self.assertEqual((rec['backend'],rec['transport'],rec['role'],rec['level'],rec['model'],rec['exit_code']),('codex','subagent','solo',tier,'gpt-6.1-sol',0))
                self.assertIsNone(rec['cost_usd']);self.assertTrue(rec['cost_reason'])
                self.assertEqual((rec['profile_fingerprint'],rec['profile_check']),(codex_roles.fingerprint(agent),'ready'))
                self.assertEqual(json.loads(request.read_text())['profile_fingerprint'],codex_roles.fingerprint(agent))
                self.assertFalse((self.base/'probe.json').exists(),'a nested codex exec ran')

    def test_solo_native_response_failure(self):
        proc,ticket=self.solo_launch('L2')
        try:
            request=self.solo_requests(ticket,proc)[0]
            self.solo_respond(request,'agent could not finish',failed=True)
            proc.communicate(timeout=DEADLINE)
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()
        self.assertNotEqual(proc.returncode,0)
        self.assertEqual(json.loads(request.read_text())['status'],'failed')
        rec=self.solo_records(ticket)[-1]
        self.assertEqual((rec['backend'],rec['transport']),('codex','subagent'))
        self.assertNotEqual(rec['exit_code'],0)

    def test_solo_native_timeout(self):
        proc,ticket=self.solo_launch('L1',timeout=2)
        try:
            request=self.solo_requests(ticket,proc)[0]
            stdout,stderr=proc.communicate(timeout=DEADLINE)
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()
        self.assertNotEqual(proc.returncode,0)
        self.assertEqual(json.loads(request.read_text())['status'],'failed')
        self.assertIn('timed out',stderr)
        rec=self.solo_records(ticket)[-1]
        self.assertEqual((rec['backend'],rec['transport']),('codex','subagent'))
        self.assertIsNone(rec['cost_usd'])

    def test_solo_native_rerun_keeps_earlier_request(self):
        proc,ticket=self.solo_launch('L2')
        try:
            first=self.solo_requests(ticket,proc)[0]
            self.solo_respond(first,failed=True);proc.communicate(timeout=DEADLINE)
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()
        before=first.read_text()
        proc,ticket=self.solo_launch('L2')
        try:
            second=self.solo_requests(ticket,proc,known=(first,))[0]
            self.assertNotEqual(first,second)
            self.assertEqual(first.read_text(),before)
            self.solo_respond(second);proc.communicate(timeout=DEADLINE)
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()
        self.assertEqual(proc.returncode,0)
        self.assertEqual(first.read_text(),before)
        self.assertEqual(len(self.solo_records(ticket)),2)


VHEAD='<!-- role=verifier level=L2 model=opus effort=high -->\n'
BHEAD='<!-- role=builder level=L2 model=sonnet effort=high -->\n'
UIHEAD='<!-- role=ui-designer level=L1 model=opus effort=high -->\n## Mode\nreview\n'
HELD=(VHEAD+'## Verdict\nfail\n## Criteria\n- #2 the ui-designer review passes: deferred factory. Evidence: owner stage\n'
      '## For the next attempt\ndeferred: factory\n- #2 deferred\n')


def verifier_text(verdict,*criteria,head=VHEAD,extra=''):
    return (head+'## Verdict\n'+verdict+'\n\n## Criteria\n'+''.join(f'- {c}\n' for c in criteria)
            +'\n## Out of scope changes\nNone\n\n## For the next attempt\nNone\n'+extra)


class VerifierEvidenceTests(unittest.TestCase):
    """T-1187 (#496 to #500): a pass counts only when it agrees with its criteria and postdates the newest build,
    and review evidence settles a deferred hold only when it is valid and passing. Each test runs its source
    issue's fixture through the decision it names, in temp dirs with mocked Git; no model, CI or remote call."""

    BAD=('#1 export: fail. Evidence: exit 1','#1 export: fail: exit 1')
    GOOD='#1 export: pass. Evidence: exit 0'

    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix='verifier-evidence-');self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def cases(self):
        return [(self.GOOD,True)]+[(b,False) for b in self.BAD]

    def test_criteria(self):
        # #497: a pass headline above a failed or malformed criterion advances nothing
        import types
        from unittest.mock import patch
        import fanout, results, steps
        with patch.object(steps,'git_toplevel',return_value=None):
            d=self.root/'step-1';d.mkdir()
            (d/'builder-L2.md').write_text(BHEAD+'## Status\ndone\n')
            v=d/'verifier-L2.md'
            solo=self.root/'solo';solo.mkdir()
            (solo/'handoff.md').write_text('---\nid: T-0001\ntitle: "solo"\ntype: bug\nstatus: claimed\nsize: L2\n'
                                           'priority: P2\ndepends: []\ncreated: 2026-01-01\n---\n\n## Goal\nx\n')
            (solo/'solo-L2.md').write_text('## Output\ndone\nverify: needed\n')
            task=self.root/'batch'
            for n in (1,2):
                (task/f'step-{n}').mkdir(parents=True)
                (task/f'step-{n}/handoff.md').write_text(f'## Step {n}: part {n}\nlevel: L2\n')
            (task/'step-1/builder-L2.md').write_text(BHEAD+'## Status\ndone\n')
            branch=self.root/'branch';branch.mkdir()
            ctx={'integ_dir':self.root,'trel':Path('.'),'cwd':self.root,'integration':'main'}
            lane=types.SimpleNamespace(slug='branch')
            fall=AssertionError('an invalid current report fell back to the branch source')
            for line,ok in self.cases():
                with self.subTest(line=line):
                    v.write_text(verifier_text('pass',line))
                    self.assertEqual(results.validate(str(v),'verifier') is None,ok)
                    self.assertEqual(steps.next_action(d)[0]=='done',ok,steps.next_action(d))
                    self.assertEqual(fanout.solo_verdict(d,set())=='pass',ok)
                    (solo/'verifier-L2.md').write_text(verifier_text('pass',line))
                    self.assertEqual(steps.next_action(solo)[0]=='close',ok,steps.next_action(solo))
                    (task/'verifier-L2.md').write_text(verifier_text('pass',line,extra='\n## Verified\n- step-1/builder-L2.md\n'))
                    self.assertEqual(steps.batch_verified(task/'step-1') is not None,ok)
                    (branch/'verifier-L2.md').write_text(verifier_text('pass',line))
                    with patch.object(fanout,'runtime_records',return_value=branch),\
                         patch.object(fanout,'branch_names',side_effect=fall):
                        got=fanout.branch_verdict(ctx,'lane',lane)
                    self.assertEqual(got=='pass',ok,got)
                    self.assertIsNotNone(got)
            v.write_text(verifier_text('',self.GOOD))
            self.assertEqual(steps.next_action(d)[0],'reverify')
            self.assertIsNone(fanout.solo_verdict(d,set()))
            settled=HELD.replace('- #2','- #1 `true`: pass. Evidence: ok\n- #2',1)+'\n## Settled by owner\n- ticket#2 factory: docs/review.md at abcdef0\n'
            (branch/'verifier-L2.md').write_text(settled)
            with patch.object(fanout,'runtime_records',return_value=branch):
                self.assertEqual(fanout.branch_verdict(ctx,'lane',lane),'pass')

    def test_legacy_record(self):
        # T-1228 (#563): record completes a legacy-format result, so advance checks the pass before it prints the close line
        import contextlib, io
        import dispatch
        v=self.root/'verifier-L2.md'
        d={'role':'verifier','handoff':str(self.root/'handoff.md'),'result':str(v)}
        for line,ok in self.cases():
            with self.subTest(line=line):
                v.write_text(verifier_text('pass',line))
                self.assertEqual(dispatch.verdict_word(d,{'exit_code':0}),'pass' if ok else 'invalid')
                out=io.StringIO()
                with contextlib.redirect_stdout(out):
                    dispatch.advance_ticket(d,{'exit_code':0})
                self.assertEqual(out.getvalue().startswith('next: close '),ok,out.getvalue())

    def test_review(self):
        # #498: role-identified review evidence settles a deferred hold only when valid and passing
        from types import SimpleNamespace as NS
        from unittest.mock import patch
        import dispatch, steps
        d=self.root/'.sdlc/t';d.mkdir(parents=True)
        v=d/'verifier-L2.md'
        block='## Findings\n- a.css:3: blocking: no focus ring: add :focus-visible. Rule: ui#states\n'
        refuse={'missing verdict':UIHEAD+block,'blocking pass':UIHEAD+'## Verdict\npass\n'+block,
                'blocking pass-with-notes':UIHEAD+'## Verdict\npass-with-notes\n'+block,
                'changes-required':UIHEAD+'## Verdict\nchanges-required\n'+block}
        accept={'valid pass':UIHEAD+'## Verdict\npass\n## Findings\n- a.css:9: note: spacing. Rule: ui#space\n',
                'non-review evidence':'# Smoke log\nall checks green\n'}

        def settle():
            with patch.object(dispatch,'git',side_effect=[NS(stdout=str(self.root)),NS(stdout='abcdef0')]):
                return dispatch.settle_held(str(v),'factory','review.md')
        for name,text in refuse.items():
            with self.subTest(refuse=name):
                v.write_text(HELD);(self.root/'review.md').write_text(text)
                with self.assertRaises(dispatch.Refuse) as cm:
                    settle()
                self.assertEqual(cm.exception.rc,2)
                self.assertEqual(v.read_bytes(),HELD.encode())
                self.assertFalse(steps.owner_settled_hold(str(v)))
        for name,text in accept.items():
            with self.subTest(accept=name):
                v.write_text(HELD);(self.root/'review.md').write_text(text)
                self.assertEqual(len(settle()),1)
                self.assertEqual(settle(),[])
                self.assertEqual(v.read_text().count('- ticket#2 factory: review.md at abcdef0'),1)
                self.assertTrue(steps.owner_settled_hold(str(v)))

    def board(self,*verdicts):
        root=self.root/f'board-{len(list(self.root.iterdir()))}'
        step=self.step=root/'demo/step-1';step.mkdir(parents=True)
        (root/'demo/handoff.md').write_text('Task\n')
        (step/'handoff.md').write_text('## Step 1: launch\n')
        (step/'builder-L2.md').write_text('## Status\ndone\n')
        for k,value in enumerate(verdicts,1):
            (step/('verifier-L2.md' if k==1 else f'verifier-L2-{k}.md')).write_text('## Verdict\n'+value+'\n')
        p=subprocess.run(['python3',str(ROOT/'scripts/board.py'),'--root',str(root)],capture_output=True,text=True,
                         env=dict(os.environ,SDLC_BOARD_STATE_DIR=str(root/'state')),timeout=DEADLINE)
        self.assertEqual(p.returncode,0,p.stderr)
        row=next(l for l in p.stdout.splitlines() if l.startswith('| demo |'))
        return row.split(' | ')[2],row.split(' | ')[3].strip(' |')

    def test_board(self):
        # #499: only an exact, valid pass completes a step; unknown verdicts rerun, then escalate
        import steps
        for value in ('pass pending review','pass/fail'):
            with self.subTest(value=value):
                status,pct=self.board(value)
                self.assertEqual(pct,'50',status)
                self.assertTrue(status.startswith('🟡 no verdict') and 'rerun verify' in status,status)
                self.assertIsNone(steps.verdict_or_none(self.step/'verifier-L2.md'))
        status,pct=self.board('pass pending review','pass/fail')
        self.assertEqual(pct,'50',status);self.assertTrue(status.startswith('🟡 stop · no verdict x2'),status)
        status,pct=self.board('pass')
        self.assertEqual((status.split(' ·')[0],pct),('🟢 pass','100'))
        status,pct=self.board('fail')
        self.assertEqual((status.split(' ·')[0],pct),('🔴 fail','50'))
        status,pct=self.board('pass\n\n## Criteria\n- #1 export: fail: exit 1')
        self.assertNotEqual(pct,'100',status)

    def run_close(self,layout,case):
        # #496's fixture: builder, pass, builder, then (fresh) nothing, a fail, or a pass
        root=self.root/f'{layout}-{case}';root.mkdir()
        env=dict(os.environ,HOME=str(root),SDLC_BOARD_STATE_DIR=str(root/'state'),SDLC_BACKEND='codex')
        tool=ROOT/'scripts/tickets.py'

        def run(*args):
            return subprocess.run(['python3','-B',str(tool),'--root','.sdlc',*args],cwd=root,env=env,
                                  capture_output=True,text=True,timeout=DEADLINE)
        self.assertEqual(run('new','feature','tk','Tk').returncode,0)
        t=root/'.sdlc/tickets/tk'
        s=t/'step-1' if layout=='ticket' else root/'.sdlc/runtime/tasks/tk/step-1'
        s.mkdir(parents=True)
        h=t/'handoff.md'
        h.write_text(h.read_text().split('## Goal')[0]+'## Goal\nAdd a launch target.\n\n## Intent\n- Do: implement target\n'
                     '- Non-goals: deployment\n- Done when: make test passes\n\n## Context\nUse local shell.\n\n## Constraints\nNone.\n')
        (t/'skips.md').write_text('# Skips\n\n## Lane\n- lane: full; point: p; reasons: r\n\n## Skipped\n'
                                  '- skip: planner; step: all; reason: no plan; decided: lane\n')
        (s/'handoff.md').write_text('## Step 1: launch\nlevel: L3\n')
        files=['builder-L3.md','verifier-L2.md','builder-L3-2.md']+({'fail':['verifier-L2-2.md'],'pass':['verifier-L2-2.md']}.get(case,[]))
        for name in files:
            if name.startswith('builder'):
                (s/name).write_text('## Status\ndone\n')
            else:
                (s/name).write_text(verifier_text('fail' if case=='fail' and name.endswith('-2.md') else 'pass',
                                                  '#1 `make test` passes: '+('fail' if case=='fail' and name.endswith('-2.md') else 'pass')+'. Evidence: ran it.',
                                                  head='<!-- role=verifier level=L2 model=sonnet effort=high -->\n'))
        (s/'runs.jsonl').write_text(''.join(json.dumps(dict(role=n.split('-')[0],level=n.split('-')[1][:2],file=n))+'\n' for n in files))
        # status, Outcome and notes live outside runtime/; close's lock and runtime/.gitignore are bookkeeping
        snap=lambda:{str(p):p.read_bytes() for p in sorted((root/'.sdlc').rglob('*'))
                     if p.is_file() and p.name!='close.lock' and p!=root/'.sdlc/runtime/.gitignore'}
        before=snap()
        pre,close=run('close','tk','--preflight'),run('close','tk')
        return pre,close,before,snap(),h

    def test_close(self):
        # #496: preflight and close credit only a verifier result newer than the newest builder, in both layouts
        for layout in ('ticket','runtime'):
            for case in ('stale','fail'):
                with self.subTest(layout=layout,case=case):
                    pre,close,before,after,_=self.run_close(layout,case)
                    self.assertNotEqual(pre.returncode,0,pre.stdout+pre.stderr)
                    self.assertNotEqual(close.returncode,0,close.stdout+close.stderr)
                    self.assertEqual(before,after,'a refused close changed status, Outcome or notes')
            with self.subTest(layout=layout,case='pass'):
                pre,close,_,_,h=self.run_close(layout,'pass')
                self.assertEqual(pre.returncode,0,pre.stdout+pre.stderr);self.assertIn('ready',pre.stdout)
                self.assertEqual(close.returncode,0,close.stdout+close.stderr)
                text=next((p for p in (h,h.parent.parent/f'.{h.parent.name}/handoff.md') if p.is_file())).read_text()
                self.assertIn('status: done',text);self.assertIn('verdict: pass',text)

    def test_bench(self):
        # #500: a pass counts only when valid and newer than the newest build; hidden, attempts and cost unchanged
        bench=self.root/'bench'
        check='#1 check: pass. Evidence: test'
        runs={'2026-01-01-a-first':['builder-L1.md','verifier-L1.md'],
              '2026-01-01-b-stale':['builder-L1.md','verifier-L1.md','builder-L1-2.md'],
              '2026-01-01-c-fresh':['builder-L1.md','verifier-L1.md','builder-L1-2.md','verifier-L1-2.md'],
              '2026-01-01-d-contra':['builder-L1.md','verifier-L1.md']}
        for run,files in runs.items():
            res=bench/'results'/run;res.mkdir(parents=True)
            (res/'grade.md').write_text('hidden_check: fail\n')
            s=bench/'results/runtime/tasks'/run/'step-1';s.mkdir(parents=True)
            for name in files:
                role=name.split('-')[0]
                head=f'<!-- role={role} level=L1 model=opus effort=high -->\n'
                (s/name).write_text(head+'## Status\ndone\n' if role=='builder' else
                                    verifier_text('pass','#1 check: fail. Evidence: test' if run.endswith('contra') else check,head=head))
            (s/'runs.jsonl').write_text(''.join(json.dumps({'role':n.split('-')[0],'level':'L1','file':n,'cost_usd':1})+'\n' for n in files))
        p=subprocess.run(['bash',str(ROOT/'scripts/bench-summary.sh'),'--bench-dir',str(bench)],
                         capture_output=True,text=True,timeout=DEADLINE)
        self.assertEqual(p.returncode,0,p.stderr)
        rows={l.split()[0]:l.split()[1:] for l in p.stdout.splitlines()[1:]}
        want={'2026-01-01-a-first':['fail','1','1','1','2'],'2026-01-01-b-stale':['fail','1','0','2','3'],
              '2026-01-01-c-fresh':['fail','1','1','2','4'],'2026-01-01-d-contra':['fail','1','0','1','2']}
        self.assertEqual(rows,want,p.stdout)
        err=p.stderr.splitlines()
        stale=[l for l in err if 'b-stale' in l];invalid=[l for l in err if 'd-contra' in l]
        self.assertTrue(len(stale)==1 and 'stale' in stale[0],p.stderr)
        self.assertTrue(len(invalid)==1 and 'invalid' in invalid[0] and 'stale' not in invalid[0],p.stderr)
        self.assertFalse([l for l in err if 'a-first' in l or 'c-fresh' in l],p.stderr)

if __name__=='__main__':
    unittest.main()
