import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const base=fileURLToPath(new URL('../examples/fixture/',import.meta.url));
const cli=fileURLToPath(new URL('./brand-system.mjs',import.meta.url));
const name='brand-system.manifest.json';
const fixture=JSON.parse(fs.readFileSync(path.join(base,name),'utf8'));
const record=(m,id)=>m.records.find(r=>r.id===id);
const invoke=(command,dir=base,query)=> {
  const r=spawnSync(process.execPath,[cli,command,dir,...(query===undefined?[]:[JSON.stringify(query)])],{encoding:'utf8'});
  assert.equal(r.signal,null,r.stderr);
  return {code:r.status,body:JSON.parse(r.stdout),text:r.stdout};
};
const scope=(surface,logicalPx,density)=>({surface,logicalPx,density,bitmapPx:32});
const request=scope=>({kind:'export',role:'identity.icon',scope});
function scratch(t,update=()=>{}) {
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'brand-system-fixture-'));
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
  fs.cpSync(base,dir,{recursive:true});
  const m=structuredClone(fixture);
  update(m,dir); fs.writeFileSync(path.join(dir,name),JSON.stringify(m));
  return dir;
}
function invalid(t,update,expected) {
  const result=invoke('validate',scratch(t,update));
  assert.equal(result.code,2);
  assert.equal(result.body.status,'invalid');
  assert.ok(result.body.errors.includes(expected),JSON.stringify(result.body));
}

test('valid standalone entry, deterministic discovery and read-only input',()=>{
  const before=fs.readFileSync(path.join(base,name));
  assert.deepEqual(invoke('validate').body,{status:'valid'});
  const first=invoke('discover'),second=invoke('discover');
  assert.equal(first.code,0);
  assert.equal(first.text,second.text);
  assert.deepEqual(fs.readFileSync(path.join(base,name)),before);
  assert.ok(first.body.records.every(r=>r.visibility==='public'));
  assert.ok(first.body.records.some(r=>r.id==='application.toolbar' && r.states.adoption==='adopted'));
});

test('two 32 bitmap exports resolve their logical masters, not equal physical size',()=>{
  const a=invoke('lookup',base,request(scope('toolbar',16,2)));
  const b=invoke('lookup',base,request(scope('listing',32,1)));
  assert.equal(a.code,0); assert.equal(b.code,0);
  for(const [result,surface,size] of [[a,'toolbar',16],[b,'listing',32]]) {
    const master=result.body.related.find(r=>r.kind==='variant');
    assert.equal(result.body.record.id,'identity.'+surface+'.export');
    assert.equal(master.id,'identity.'+surface+'.master');
    assert.equal(master.scope.logicalPx,size);
    assert.equal(result.body.related.find(r=>r.kind==='authority').id,'identity.rule');
    assert.equal(result.body.related.find(r=>r.kind==='proof').proof.subjectRevision,result.body.record.source.revision);
    assert.equal(result.body.related.find(r=>r.kind==='proof').proof.subjectArtifactSha256,result.body.record.artifact.sha256);
  }
  assert.notEqual(a.body.record.artifact.sha256,b.body.record.artifact.sha256);
  assert.equal(a.body.record.scope.bitmapPx,b.body.record.scope.bitmapPx);
  const only=invoke('lookup',base,request({bitmapPx:32}));
  assert.equal(only.code,4); assert.equal(only.body.status,'ambiguous');
  assert.deepEqual(only.body.candidates.map(c=>c.id),['identity.listing.export','identity.toolbar.export']);
});

test('planted master swap fails at equal bitmap dimensions',t=>{
  invalid(t,m=>{record(m,'identity.toolbar.export').links[0].target='identity.listing.master';},'logical-master-mismatch');
});
test('planted bitmap bytes swapped; dimensions still equal but digest rejects',t=>{
  invalid(t,(_m,dir)=>{fs.copyFileSync(path.join(dir,'assets/listing-32.png'),path.join(dir,'assets/toolbar-32.png'));},'artifact-digest');
});
test('replacing the bitmap receipt itself cannot reuse the old proof',t=>{
  invalid(t,m=>{const a=record(m,'identity.toolbar.export'),b=record(m,'identity.listing.export');a.artifact=structuredClone(b.artifact);},'stale-or-missing-proof');
  invalid(t,m=>{delete record(m,'proof.toolbar').proof.subjectArtifactSha256;},'proof-artifact-shape');
});
test('planted dimension assertion fails even if digest still matches',t=>{
  invalid(t,m=>{const r=record(m,'identity.toolbar.export');r.scope.density=1; r.scope.bitmapPx=16;
    record(m,'application.toolbar').scope={...r.scope};record(m,'proof.toolbar').scope={...r.scope};},'artifact-dimensions');
});
test('file escape is refused',t=>{
  invalid(t,m=>{record(m,'identity.toolbar.export').artifact.path='../unrelated.png';},'artifact-path');
});
test('a PNG link to the same bytes outside the folder is refused',t=>{
  const outside=path.join(scratch(t),'assets/toolbar-32.png');
  invalid(t,(_m,dir)=>{const file=path.join(dir,'assets/toolbar-32.png');fs.unlinkSync(file);fs.symlinkSync(outside,file);},'artifact-path');
});
test('a bitmap that is not logical size times density is refused, so 32 px never passes as 16',t=>{
  invalid(t,m=>{for(const id of ['identity.toolbar.export','application.toolbar','proof.toolbar'])record(m,id).scope.density=1;},'bitmap-scale');
});
test('a raster export needs its file receipt',t=>{
  invalid(t,m=>{delete record(m,'identity.toolbar.export').artifact;delete record(m,'proof.toolbar').proof.subjectArtifactSha256;},'bitmap-receipt-required');
});
test('a record outside the scope of what it links to is refused',t=>{
  invalid(t,m=>{record(m,'application.listing').links[0].target='identity.toolbar.export';},'relation-scope');
  invalid(t,m=>{record(m,'identity.rule').scope={surface:'toolbar'};},'relation-scope');
});
test('a master without its authority and an export without its master are refused',t=>{
  invalid(t,m=>{record(m,'identity.toolbar.master').links=[];record(m,'identity.rule').states.decision='inferred';},'relation-cardinality');
  invalid(t,m=>{record(m,'identity.toolbar.export').links=[];},'relation-cardinality');
});
test('approval is not borrowed from an authority of another role',t=>{
  invalid(t,m=>{const other=structuredClone(record(m,'identity.rule'));other.id='wordmark.rule';other.role='identity.wordmark';other.aliases=['wordmark rule'];m.records.push(other);
    record(m,'identity.rule').states.decision='inferred';record(m,'identity.toolbar.master').links[0].target='wordmark.rule';},'relation-role');
});
test('schema version, malformed record and unknown property are refused',t=>{
  invalid(t,m=>{m.schemaVersion='9.0';},'unsupported-version');
  invalid(t,m=>{m.records[0].id='INVALID ID';},'schema');
  invalid(t,m=>{delete m.records[0].source;},'schema');
  invalid(t,m=>{m.records[0].secret='not allowed';},'schema');
});
test('malformed graph: duplicate id, dangling id, wrong kind and conflicting authority',t=>{
  invalid(t,m=>{m.records.push(structuredClone(m.records[0]));},'duplicate-id');
  invalid(t,m=>{record(m,'identity.toolbar.master').links[0].target='missing.id';},'dangling-id');
  invalid(t,m=>{record(m,'identity.toolbar.master').links[0].target='application.toolbar';},'relation-kind');
  invalid(t,m=>{const conflict=structuredClone(m.records[0]);conflict.id='authority.other';conflict.scope={surface:'toolbar'};m.records.push(conflict);},'conflicting-authorities');
});
test('alias ambiguity is not hidden by source ordering, exact id is distinct',t=>{
  const dir=scratch(t,m=>m.records.reverse());
  const a=invoke('lookup',dir,{kind:'variant',alias:'  ICON   '});
  assert.equal(a.code,4); assert.equal(a.body.status,'ambiguous');
  assert.equal(invoke('lookup',dir,{id:'identity.toolbar.master'}).body.record.id,'identity.toolbar.master');
  invalid(t,m=>{record(m,'identity.toolbar.master').aliases.push(' ICON ');},'duplicate-alias');
});
test('stale evidence cannot make a verified claim, stale history is allowed but blocks recommendation',t=>{
  const drift=m=>{record(m,'proof.toolbar').proof.subjectRevision='sha256:'+'0'.repeat(64);};
  invalid(t,drift,'stale-or-missing-proof');
  invalid(t,m=>{record(m,'proof.toolbar').states.verification='failed';},'stale-or-missing-proof');
  invalid(t,m=>{record(m,'proof.toolbar').states.decision='superseded';},'stale-or-missing-proof');
  invalid(t,m=>{record(m,'proof.toolbar').proof.verdict='fail';},'stale-or-missing-proof');
  const dir=scratch(t,m=>{drift(m);record(m,'identity.toolbar.export').states.verification='stale';});
  assert.equal(invoke('validate',dir).code,0);
  const r=invoke('lookup',dir,request(scope('toolbar',16,2)));
  assert.equal(r.code,5);assert.equal(r.body.reason,'evidence-not-current');
});
test('observed, inferred, proposed and superseded master never inherit export approval',t=>{
  for (const decision of ['observed','inferred','proposed','superseded']) {
    const dir=scratch(t,m=>{const r=record(m,'identity.toolbar.master');r.states.decision=decision;
      r.states.adoption='adopted';r.states.publication='published';});
    assert.equal(invoke('validate',dir).code,0);
    const result=invoke('lookup',dir,request(scope('toolbar',16,2)));
    assert.equal(result.code,5);
    assert.equal(result.body.reason,'decision-not-approved');
  }
});
test('rights are independent of publication; unknown rights stop',t=>{
  const dir=scratch(t,m=>{const r=record(m,'identity.rule');r.rights.status='unknown';r.states.publication='published';});
  assert.equal(invoke('validate',dir).code,0);
  assert.equal(invoke('lookup',dir,request(scope('toolbar',16,2))).body.reason,'rights-unconfirmed');
});
test('no restricted fields, identifiers, counts, or privileged switch from public queries',t=>{
  const publicResult=invoke('discover');
  for(const marker of ['private.sentinel','private-owner-marker','PRIVATE-LOCATOR-MARKER','PRIVATE-RIGHTS-MARKER','do-not-return-marker']) {
    assert.ok(!publicResult.text.includes(marker),marker);
    assert.ok(!invoke('lookup',base,{alias:marker}).text.includes(marker),marker);
  }
  assert.equal(invoke('lookup',base,{id:'private.sentinel'}).code,3);
  assert.equal(invoke('lookup',base,{role:'identity.private',includePrivate:true}).code,2);
  invalid(t,m=>{record(m,'identity.toolbar.master').links[0].target='private.sentinel';},'public-reference-restricted');
  const dir=scratch(t,m=>{m.records=m.records.filter(r=>r.visibility==='restricted');});
  const noIndex=path.join(dir,'absent');
  for(const [command,query] of [['discover'],['lookup',{id:'private.sentinel'}],['lookup',{id:'unknown.id'}]]) {
    const hidden=invoke(command,dir,query),none=invoke(command,noIndex,query);
    assert.equal(hidden.code,3); assert.deepEqual([hidden.code,hidden.text],[none.code,none.text]);
  }
  const noPrivate=scratch(t,m=>{m.records=m.records.filter(r=>r.visibility==='public');});
  assert.equal(invoke('discover',noPrivate).text,publicResult.text);
});
test('a broken restricted record leaves every public answer unchanged',t=>{
  const query=request(scope('toolbar',16,2));
  const hidden=(m,change)=>{const r=structuredClone(record(m,'identity.rule'));r.id='hidden.rule';r.visibility='restricted';change(r);m.records.push(r);};
  for(const update of [m=>hidden(m,()=>{}),m=>hidden(m,r=>{r.role='identity.hidden';r.links=[{relation:'supersedes',target:'missing.id'}];})]) {
    const dir=scratch(t,update);
    assert.equal(invoke('validate',dir).code,2);
    assert.equal(invoke('discover',dir).text,invoke('discover').text);
    assert.equal(invoke('lookup',dir,query).text,invoke('lookup',base,query).text);
  }
});
test('unknown query, missing manifest, ambiguous manifest discovery, missing match',t=>{
  assert.equal(invoke('lookup',base,{}).code,2);
  assert.equal(invoke('lookup',base,{scope:{}}).code,2);
  assert.equal(invoke('lookup',base,{scope:{size:32}}).code,2);
  assert.equal(invoke('lookup',base,{id:'unknown.id'}).code,3);
  const dir=scratch(t);
  assert.equal(invoke('discover',path.join(dir,'absent')).code,3);
  fs.mkdirSync(path.join(dir,'brand-system'));
  fs.copyFileSync(path.join(dir,name),path.join(dir,'brand-system',name));
  assert.equal(invoke('discover',dir).code,4);
});

test('discovery never traverses a directory symlink outside the explicit root',t=>{
  const root=scratch(t), external=scratch(t);
  fs.unlinkSync(path.join(root,name));
  fs.symlinkSync(external,path.join(root,'brand-system'),'dir');
  assert.equal(invoke('discover',root).code,3);
});

test('commands through a linked skill match direct runs and imports are silent',t=>{
  const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'brand-links-'));
  t.after(()=>fs.rmSync(tmp,{recursive:true,force:true}));
  const run=args=>{
    const r=spawnSync(process.execPath,args,{encoding:'utf8'});
    assert.equal(r.signal,null,r.stderr);
    return [r.status,r.stdout,r.stderr];
  };
  const commands=[['validate',path.join(tmp,'missing')],['discover',base],
    ['lookup',base,JSON.stringify(request(scope('toolbar',16,2)))]];
  const direct=commands.map(args=>run([cli,...args]));
  assert.deepEqual(direct.map(([code])=>code),[3,0,0]);
  for (const link of ['linked','linked skill']) {
    const dir=path.join(tmp,link);
    fs.symlinkSync(path.dirname(path.dirname(cli)),dir,'dir');
    const script=path.join(dir,'scripts','brand-system.mjs');
    for (const [i,args] of commands.entries()) assert.deepEqual(run([script,...args]),direct[i]);
    const importer=path.join(tmp,'import.mjs');
    fs.writeFileSync(importer,`import ${JSON.stringify('./'+link+'/scripts/brand-system.mjs')};`);
    assert.deepEqual(run([importer,'validate',base]),[0,'','']);
  }
});

test('guide lookups show the toolbar and handle expected ambiguity under set -e',()=>{
  const guide=fs.readFileSync(new URL('../SKILL.md',import.meta.url),'utf8');
  const lines=guide.split('\n').filter(line=>line.startsWith('node scripts/brand-system.mjs lookup '));
  assert.equal(lines.length,2);
  for(const [i,line] of lines.entries()) {
    const match=line.match(/^node scripts\/brand-system\.mjs lookup examples\/fixture '([^']+)'(.*)$/);
    assert.ok(match,line);
    const {code,body}=invoke('lookup',base,JSON.parse(match[1]));
    assert.equal(code,i===0?0:4);
    assert.equal(body.status,i===0?'found':'ambiguous');
    if(i===0) assert.equal(body.record.id,'identity.toolbar.export');
    assert.equal(match[2],code===0?'':' || test "$?" -eq '+code);
  }
});
