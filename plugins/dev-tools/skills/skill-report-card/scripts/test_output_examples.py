"""Run the --output examples exactly as SKILL.md documents them, on synthetic inputs."""
import json,os,re,shlex,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.dont_write_bytecode=True
from test_semantic_results import case,SKILL

SCRIPTS=['scan_traces.py','scan.py','verify_split_study.py','semantic_results.py']
CHILDREN=['traces','audit','split','semantic']

def documented(text):
    """The setup block (the sh fence that assigns base) and the one command per script."""
    setup=[b for b in re.findall(r'```sh\n(.*?)```',text,re.S) if re.search(r'^base=',b,re.M)]
    commands={}
    for span in re.findall(r'`(python3 scripts/[^`]*--output [^`]*)`',text):
        commands.setdefault(span.split()[1].removeprefix('scripts/'),[]).append(span)
    return ''.join(setup),commands

def snapshot(folder):
    return {str(p.relative_to(folder)):p.read_bytes() if p.is_file() else None for p in sorted(folder.rglob('*'))}

class WeeklyExample(unittest.TestCase):
    def test_four_weeks(self):
        # The supplied sample has no June 8 row. Check the published answer independently.
        sample = {1: (3, 4), 15: (5, 4), 22: (2, 4)}
        rows = re.findall(r'^\| 2026-06-(\d+) \| ([^|]+?) \| ([^|]+?) \|$',
                          (SKILL/'SKILL.md').read_text(), re.M)
        self.assertEqual([int(day) for day, _, _ in rows], [1, 8, 15, 22])
        for day, counts, result in rows:
            if int(day) not in sample:
                self.assertEqual((counts, result.lower()), ('missing', 'unknown'))
                continue
            passed, total = sample[int(day)]
            self.assertEqual(counts, f'{passed}/{total}')
            if passed > total:
                self.assertIn(f'{passed} passes exceed {total} attempts', result)
                self.assertNotIn('%', result)
            else:
                self.assertEqual(result, f'{passed/total:.0%}')

class OutputExamples(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(prefix='output-examples-');self.addCleanup(t.cleanup)
        self.tmp=Path(t.name).resolve();(self.tmp/'real').mkdir();(self.tmp/'link').symlink_to(self.tmp/'real')
        self.inputs=self.tmp/'inputs';self.batch=self.tmp/'batch';self.inputs.mkdir();self.batch.mkdir()
        # Packet B of issue 491.
        self.review=self.tmp/'b.json';self.review.write_text(json.dumps({'schemaVersion':1,'skillId':'component-variants','cases':[case()],'coverage':{'eligibleCases':1,'streamsReviewed':1}}))
        self.setup,self.commands=documented((SKILL/'SKILL.md').read_text())

    def sh(self,script,base=None):
        # mktemp hands back a symlinked parent, as macOS does, and stays inside this test's folder.
        prelude='python3(){ '+shlex.quote(sys.executable)+' -B "$@"; }\nmktemp(){ command mktemp -d '+shlex.quote(str(self.tmp/'link/parent.XXXXXX'))+'; }\n'
        env={k:v for k,v in os.environ.items() if k!='base'};env['PYTHONDONTWRITEBYTECODE']='1'
        if base is not None:env['base']=base
        return subprocess.run(['sh','-c',prelude+script],cwd=SKILL,env=env,capture_output=True,text=True,timeout=120)

    def fill(self,command,traces):
        for name,path in {'PATH_TO_EVIDENCE':self.inputs,'PATH_TO_APPROVED_BATCH':self.batch,'PATH_TO_REPORT_CARD_JSON':traces/'report-card.json','PATH_TO_NORMALIZED_REVIEW':self.review}.items():
            command=command.replace(name,shlex.quote(str(path)))
        self.assertNotIn('PATH_TO_',command)
        # Never let a scan reach its default roots, whatever the document says.
        if '/scan' in command and '--root' not in command:command+=' --root '+shlex.quote(str(self.inputs))
        return command

    def test_documented_commands_run_first_time_and_refuse_reuse(self):
        self.assertEqual(sorted(self.commands),sorted(SCRIPTS))
        self.assertEqual([len(self.commands[s]) for s in SCRIPTS],[1]*4)
        r=self.sh(self.setup+'\nprintf "\\n%s" "$base"');self.assertEqual(r.returncode,0,r.stderr)
        base=r.stdout.rsplit('\n',1)[-1];outputs={}
        for s in SCRIPTS:
            argument=re.search(r'--output ("[^"]*")',self.commands[s][0])[1]
            outputs[s]=Path(self.sh('printf %s '+argument,base).stdout)
        traces=outputs['scan_traces.py'];filled={s:self.fill(self.commands[s][0],traces) for s in SCRIPTS}
        first={}
        for s in SCRIPTS:
            existed=outputs[s].exists();r=self.sh(filled[s],base);first[s]=(r.returncode,existed)
            if s=='verify_split_study.py' and r.returncode==1:self.assertEqual(json.loads(r.stdout)['status'],'verification-failed')
        self.assertEqual(first,{'scan_traces.py':(0,False),'scan.py':(0,False),'verify_split_study.py':(1,False),'semantic_results.py':(0,False)})
        # Four distinct children of one physical parent, outside the inputs and the skill.
        parent=Path(base);self.assertEqual(parent.resolve(),parent);self.assertEqual(parent.parent,self.tmp/'real')
        self.assertEqual([outputs[s] for s in SCRIPTS],[parent/c for c in CHILDREN])
        for s in SCRIPTS:
            self.assertTrue(outputs[s].is_dir())
            if s!='verify_split_study.py':self.assertNotIn('__REPORT_DATA__',(outputs[s]/'index.html').read_text())
        self.assertEqual(json.loads((outputs['semantic_results.py']/'report-card.json').read_text())['coverage']['measuredPerformanceKpis'],1)
        before=snapshot(parent)
        for s in SCRIPTS:
            r=self.sh(filled[s],base);self.assertEqual(r.returncode,2,s);self.assertEqual(snapshot(parent),before,s)

    def test_control_precreated_destination_is_refused(self):
        """The form the document used before: mktemp makes the destination itself."""
        for s in SCRIPTS:
            old=re.sub(r'--output "[^"]*"','--output "$(mktemp -d)"',self.commands[s][0])
            r=self.sh(self.fill(old,self.tmp/'none'),'');self.assertEqual(r.returncode,2,s)
        made=list((self.tmp/'real').iterdir());self.assertEqual(len(made),4);self.assertTrue(all(not any(p.iterdir()) for p in made))

    def test_failed_or_skipped_setup_runs_no_command(self):
        r=self.sh('mktemp(){ return 1; }\n'+self.setup);self.assertNotEqual(r.returncode,0)
        for s in SCRIPTS:
            for start in ('mktemp(){ return 1; }\n'+self.setup,''):
                r=self.sh('python3(){ echo STARTED; }\n'+start+'\n'+self.fill(self.commands[s][0],self.tmp/'none'))
                self.assertNotEqual(r.returncode,0,s);self.assertNotIn('STARTED',r.stdout,s)
if __name__=='__main__':unittest.main()
