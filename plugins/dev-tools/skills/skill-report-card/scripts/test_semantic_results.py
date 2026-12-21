import unittest,copy,json,tempfile,subprocess,sys
from pathlib import Path
from semantic_results import aggregate,integrate,validate_packet,evidence_items,SKILL

def case(**kw):
    c=dict(skillId='component-variants',metricId='decision-usefulness',attemptId='attempt-a',criterionId='response',outcome='pass',origin='explicit-human',confidence='high',cohort={'task':'fixture','model':None},retrospectiveRubric=False,provenance=[{'path':'fixture','sha256':'a'*64}],rationale='Explicit supported choice')
    c.update(kw);return c

# Executes a generated index.html in Node. The DOM is strict: an id, property or method the page has not got throws.
DOM=r'''
const fs=require('fs'),vm=require('vm'),html=fs.readFileSync(process.argv[1],'utf8');
const strict=o=>new Proxy(o,{get(t,k){if(k in t||typeof k==='symbol')return t[k];throw Error('DOM stub lacks '+String(k));},set(t,k,v){if(!(k in t))throw Error('DOM stub lacks '+String(k));t[k]=v;return true;}});
function make(tag){const kids=[],on={};return strict({tag,kids,on,className:'',value:'',href:'',hidden:false,dataset:{},
 get textContent(){return kids.map(k=>typeof k==='string'?k:k.textContent).join('');},set textContent(v){kids.splice(0,kids.length,...(v===null?[]:[String(v)]));},
 get children(){return kids.filter(k=>typeof k!=='string');},
 append(...n){kids.push(...n.map(x=>x&&x.tag?x:String(x)));},prepend(...n){kids.unshift(...n.map(x=>x&&x.tag?x:String(x)));},addEventListener(e,f){on[e]=f;}});}
const ids={};for(const m of html.matchAll(/<(\w+)[^>]*\sid="([^"]+)"/g))ids['#'+m[2]]=make(m[1]);
ids['#data'].textContent=html.match(/id="data">([\s\S]*?)<\/script>/)[1];ids['#skill'].value='all';
const document={createElement:make,querySelector(q){if(!ids[q])throw Error('No element '+q);return ids[q];}};
vm.runInNewContext(html.match(/<script>([\s\S]*?)<\/script>/)[1],{document});
const plain=e=>typeof e==='string'?e:{tag:e.tag,text:e.textContent,kids:e.kids.map(plain)};
process.stdout.write(JSON.stringify({coverage:ids['#coverage'].textContent,skills:Object.fromEntries(ids['#skills'].children.map(s=>[s.dataset.skill,plain(s)]))}));
'''

def nodes(tree,tag):
    if isinstance(tree,str):return []
    return ([tree] if tree['tag']==tag else [])+[n for k in tree['kids'] for n in nodes(k,tag)]
def review_section(skill):return next(n for n in nodes(skill,'section') if n['kids'][0]['text']=='What the review found')
def shown(review):
    """Visible (not disclosed) facts, one dict per list, and visible paragraphs."""
    lists=[{a['text']:b['text'] for a,b in zip(n['kids'][::2],n['kids'][1::2])} for n in review['kids'] if n['tag']=='dl']
    return lists,[n['text'] for n in review['kids'] if n['tag']=='p']
def card(skill,label):return next(n for n in nodes(skill,'article') if n['kids'][0]['text']==label)

class DashboardTests(unittest.TestCase):
    """Issue 491: what the generated page says when reviews are combined."""
    @classmethod
    def setUpClass(cls):
        t=tempfile.TemporaryDirectory(prefix='dashboard-test-');cls.addClassCleanup(t.cleanup);cls.tmp=Path(t.name).resolve();cls.runs=0;(cls.tmp/'empty').mkdir()
        subprocess.run([sys.executable,'-B',str(SKILL/'scripts/scan_traces.py'),'--root',str(cls.tmp/'empty'),'--output',str(cls.tmp/'base')],check=True,capture_output=True)
    def page(self,*packets):
        type(self).runs+=1;run=self.tmp/f'run-{self.runs}';cmd=[sys.executable,'-B',str(SKILL/'scripts/semantic_results.py'),'--base',str(self.tmp/'base/report-card.json'),'--output',str(run)]
        for i,p in enumerate(packets):
            f=self.tmp/f'review-{self.runs}-{i}.json';f.write_text(json.dumps(p));cmd+=['--review',str(f)]
        r=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        r=subprocess.run(['node','-e',DOM,str(run/'index.html')],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)
        page=json.loads(r.stdout)
        for s in page['skills'].values():self.assertNotRegex(s['text'],r'undefined|NaN|\[object')
        return page
    @staticmethod
    def packet(cases=(),skill='component-variants',**kw):return {'schemaVersion':1,'skillId':skill,'cases':list(cases),**kw}
    def ab(self):return self.packet(coverage={'eligibleCases':0,'streamsReviewed':1}),self.packet([case()],coverage={'eligibleCases':1,'streamsReviewed':1})
    def view(self,page,skill='component-variants'):
        s=page['skills'][skill];lists,text=shown(review_section(s));return s,[x for x in lists if 'Qualifying real-use tasks' in x or 'Qualified test cases' in x],text
    def test_order_does_not_change_the_summary(self):
        a,b=self.ab();ab,ba=self.page(a,b),self.page(b,a)
        for page in (ab,ba):
            s,reviews,text=self.view(page)
            self.assertEqual(sorted(r['Qualifying real-use tasks'] for r in reviews),['0','1'])
            self.assertIn('1 / 1 (100%)',card(s,'Decision usefulness')['text'])
            self.assertTrue(any(t.startswith('1 of 6 KPIs has supported') for t in text),text)
            self.assertTrue(any('not added together' in t for t in text),text)
            self.assertFalse(any('No supported' in t for t in text),text)
        self.assertEqual(ab,ba)
    def test_duplicate_review_is_not_added_up(self):
        _,b=self.ab();s,reviews,text=self.view(self.page(b,b))
        self.assertEqual([r['Qualifying real-use tasks'] for r in reviews],['1','1'])
        self.assertIn('1 / 1 (100%)',card(s,'Decision usefulness')['text']);self.assertNotIn('2 / 2',s['text'])
        self.assertTrue(any('not added together' in t for t in text),text)
    def test_all_ineligible_has_no_supported_cases(self):
        a,_=self.ab();page=self.page(a,a);s,reviews,text=self.view(page)
        self.assertEqual([r['Qualifying real-use tasks'] for r in reviews],['0','0'])
        self.assertTrue(any(t.startswith('No supported') for t in text),text)
        self.assertIn('Not measured',card(s,'Decision usefulness')['text']);self.assertTrue(page['coverage'].startswith('No performance KPI'))
    def test_missing_counts_are_named_and_zero_is_kept(self):
        for skill,labels in {'component-variants':['Excluded','Additional search'],'wireframe-review':['Excluded','Older search']}.items():
            _,reviews,_=self.view(self.page(self.packet(skill=skill)),skill)
            self.assertEqual(reviews,[{k:'Not reported' for k in ['Logs reviewed','Qualifying real-use tasks',*labels]}])
        zero=self.packet(coverage={'eligibleCases':0,'streamsReviewed':0,'initialExcludedStudyOrMaintenanceStreams':0,'additionalOlderMetadataFiles':2})
        self.assertEqual(self.view(self.page(zero))[1],[{'Logs reviewed':'0','Qualifying real-use tasks':'0','Excluded':'0 test or maintenance logs','Additional search':'recent files: not reported; 2 older files selected'}])
        full=self.packet(skill='wireframe-review',coverage={'excludedSourceMaintenance':3,'excludedControlledStudy':0,'olderMetadataCandidatesSearched':5})
        r=self.view(self.page(full),'wireframe-review')[1][0]
        self.assertEqual((r['Excluded'],r['Older search']),('3 maintenance logs; 0 study logs','5 files checked; relevant logs: not reported'))
    def test_unreviewed_skill_claims_nothing(self):
        _,reviews,text=self.view(self.page(self.ab()[1]),'wireframe-review');self.assertEqual(reviews,[]);self.assertEqual(text,['No review covers this skill.'])
    def test_read_limit_warning_of_any_review(self):
        a,b=self.ab();b['coverage']['boundBreach']=True
        for packets in ((a,b),(b,a)):self.assertEqual(sum(t.startswith('Read-limit exception') for t in self.view(self.page(*packets))[2]),1)
    def test_controlled_tests_keep_their_label(self):
        packets=[self.packet(c,population='controlled-test',coverage={'eligibleCases':len(c)}) for c in ([],[case()])]
        page=self.page(*packets);_,reviews,text=self.view(page)
        self.assertEqual(sorted(r['Qualified test cases'] for r in reviews),['0','1']);self.assertTrue(text[0].startswith('Controlled test runs'));self.assertTrue(page['coverage'].startswith('Controlled test cohort'))
        self.assertNotIn('Qualifying real-use tasks',''.join(k for r in reviews for k in r))

class SemanticTests(unittest.TestCase):
    def test_duplicates_and_reanalysis(self):
        a=case();b=case(rationale='Reanalysis');r=aggregate([a,b])[0];self.assertEqual((r['numerator'],r['denominator']),(1,1))
    def test_failure_bites(self):
        r=aggregate([case(),case(attemptId='b',outcome='fail')])[0];self.assertEqual(r['value'],.5)
    def test_missing_not_failure(self):
        r=aggregate([case(outcome='unverified')])[0];self.assertIsNone(r['value']);self.assertEqual(r['missingCases'],1)
    def test_conflict_not_best_result(self):
        r=aggregate([case(),case(outcome='fail')])[0];self.assertIsNone(r['value']);self.assertEqual(r['conflictingCases'],1)
    def test_test_population_and_failure_phase_not_pooled(self):
        rows=aggregate([case(cohort={'population':'controlled-test','phase':'initial'},outcome='fail'),case(cohort={'population':'controlled-test','phase':'repaired'}),case(cohort={'population':'real-use','phase':'repaired'})])
        self.assertEqual(len(rows),3)
        self.assertEqual(sorted(r['value'] for r in rows),[0,1,1])
    def test_mixed_populations_cannot_be_mislabelled(self):
        registry=json.loads((SKILL/'references/kpis.json').read_text())
        base={'skills':registry['skills']}
        packet={'schemaVersion':1,'skillId':'component-variants','cases':[case(cohort={'population':'real-use'}),case(cohort={'population':'controlled-test'})]}
        with self.assertRaisesRegex(ValueError,'populations separately'):integrate(base,[packet])
    def test_telemetry_not_boolean_proportion(self):
        with self.assertRaisesRegex(ValueError,'unit-specific'):aggregate([case(skillId='component-variants',metricId='shell-overhead')])
    def test_cohorts_not_pooled(self):
        r=aggregate([case(),case(cohort={'task':'other'},outcome='fail')]);self.assertEqual(len(r),2);self.assertEqual(sorted(x['value'] for x in r),[0,1])
    def test_inference_and_retrospective_distinct(self):
        r=aggregate([case(origin='inferred',confidence='medium'),case(retrospectiveRubric=True)]);self.assertEqual(len(r),2);self.assertEqual(sum(x['inferredCases'] for x in r),1)
    def test_identity_required(self):
        with self.assertRaises(ValueError):aggregate([case(provenance=[])])
        with self.assertRaises(ValueError):aggregate([case(provenance=[{'sha256':'wrong'}])])
    def test_evidence_sentence_not_characters(self):
        sentence='No eligible consumer export was found.'
        self.assertEqual(evidence_items(sentence),[sentence])
        self.assertEqual(' '.join(dict.fromkeys(evidence_items(sentence))),sentence)
        registry=json.loads((SKILL/'references/kpis.json').read_text())
        base={'skills':[dict(s,metrics=[{'id':k['id'],'value':None,'reason':'Missing'} for k in s['kpis']]) for s in registry['skills']],'coverage':{'limitations':[]}}
        report,_=integrate(base,[{'schemaVersion':1,'skillId':'component-variants','cases':[case(outcome='unverified',missingEvidence=sentence)]}])
        metric=next(m for s in report['skills'] if s['id']=='component-variants' for m in s['metrics'] if m['id']=='decision-usefulness')
        self.assertEqual(metric['reason'],sentence)
    def test_raw_field_rejected(self):
        with self.assertRaisesRegex(ValueError,'Raw evidence'):validate_packet({'rawLog':'PRIVATE_MARKER'})
    def test_actual_cli_no_target_and_existing_output(self):
        with tempfile.TemporaryDirectory(prefix='semantic-test-') as tmp:
            p=Path(tmp);registry=json.loads((SKILL/'references/kpis.json').read_text())
            base={'skills':[dict(s,metrics=[{'id':k['id'],'value':None,'reason':'Missing','evidenceState':'insufficient'} for k in s['kpis']],candidateDocuments=0) for s in registry['skills']],'coverage':{'uniqueCandidateDocuments':1,'limitations':[],'stopReason':None}}
            (p/'base.json').write_text(json.dumps(base));(p/'review.json').write_text(json.dumps({'schemaVersion':1,'skillId':'component-variants','cases':[case()],'findings':[]}))
            cmd=[sys.executable,str(SKILL/'scripts/semantic_results.py'),'--base',str(p/'base.json'),'--review',str(p/'review.json'),'--output',str(p/'out')]
            result=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stdout);self.assertEqual(json.loads(result.stdout)['measuredKpis'],1)
            report=json.loads((p/'out/report-card.json').read_text());m=next(s for s in report['skills'] if s['id']=='component-variants')['metrics'][4]
            self.assertEqual(m['status'],'no-target');self.assertEqual(m['value'],'1/1 (100%)')
            again=subprocess.run(cmd,capture_output=True,text=True);self.assertNotEqual(again.returncode,0)
if __name__=='__main__':unittest.main()
