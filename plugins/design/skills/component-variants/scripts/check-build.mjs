import './node-version.mjs';
import {pathToFileURL} from 'node:url';
// Dependency and preservation checks, plus optional Chromium cases for the review helper.
//   node scripts/check-build.mjs                                   build guards only (no browser)
//   node scripts/check-build.mjs <project-with-playwright> [case]  build guards, then the named cases (default: all)
// Cases are the issue numbers 419 420 421 437 1406. Each builds a review, serves it from an intercepted origin (no network)
// and must pass with the shipped helper, then fail with one behaviour edited out of the served copy (the control).
// --helper <file> serves that review-support.mjs instead and skips the controls, to run a case on an older helper.
import fs from 'node:fs';import os from 'node:os';import path from 'node:path';import assert from 'node:assert/strict';import {spawnSync} from 'node:child_process';import {createRequire} from 'node:module';
const args=process.argv.slice(2),helperAt=args.indexOf('--helper'),helperFile=helperAt<0?null:args.splice(helperAt,2)[1];
const [project,...picked]=args,known=['1406','419','420','421','437'];
if((helperAt>=0&&(!helperFile||!project))||picked.some(c=>!known.includes(c))){console.error(`usage: node scripts/check-build.mjs [<project-with-playwright> [${known.join('|')}]... [--helper <file>]]`);process.exit(2)}
const root=path.resolve(import.meta.dirname,'..'),work=fs.mkdtempSync(path.join(os.tmpdir(),'component-variants-build-check-'));
const fixture=path.join(work,'component-variants'),source=path.join(work,'source');
fs.mkdirSync(source);fs.writeFileSync(path.join(source,'review.mjs'),'export default {};\n');fs.writeFileSync(path.join(source,'preview.html'),'<p>Baseline stays unchanged</p>');
for(const dir of ['scripts','assets'])fs.cpSync(path.join(root,dir),path.join(fixture,dir),{recursive:true});
const calculator=path.join(fixture,'scripts/derive.mjs');
const run=name=>spawnSync(process.execPath,[path.join(fixture,'scripts/build.mjs'),source,path.join(work,name)],{encoding:'utf8'});
let result=run('valid');assert.equal(result.status,0,result.stderr);
assert.equal(fs.readFileSync(path.join(work,'valid/preview.html'),'utf8'),fs.readFileSync(path.join(source,'preview.html'),'utf8'));
assert(fs.readFileSync(path.join(work,'valid/review-support.mjs')).equals(fs.readFileSync(path.join(root,'assets/review-support.mjs'))));
assert(!fs.existsSync(path.join(work,'valid/ui-kit.lock.json')));
// Geometry in the page is the derive output, not a copied number.
const index=fs.readFileSync(path.join(work,'valid/index.html'),'utf8');
const rows=JSON.parse(spawnSync(process.execPath,[calculator,'--json','--preset','ladder','--n','14','--density','default','--kappa','0.75','--kappa-card','0.5','--card','4'],{encoding:'utf8'}).stdout);
const px=(stratum,symbol)=>rows.find(r=>r.stratum===stratum&&r.symbol===symbol).px;
assert(index.includes(`--g-height: ${px('controls','h')}px;`));assert(index.includes(`--g-inset: ${px('controls','I')}px;`));assert(index.includes(`--r-card: ${px('containers','R card-3  κ=0.5')}px;`));
assert.match(index,/<span class="select__root"><select id="theme">[\s\S]*?<\/select><span data-slot="indicator"/);assert.match(index,/\.select__root\{position:relative/);assert(!index.includes('.select-control'));assert.match(index,/\.select__root \[data-slot="indicator"\]\{position:absolute/);assert.match(index,/--md-color-primary:/);assert.match(index,/--type-body-lg-size:/);assert.match(index,/@font-face \{ font-family:"IBM Plex Mono"/);
const original=fs.readFileSync(path.join(work,'valid/index.html'));assert.notEqual(run('valid').status,0);assert(fs.readFileSync(path.join(work,'valid/index.html')).equals(original));
fs.writeFileSync(path.join(source,'index.html'),'reserved');assert.notEqual(run('reserved').status,0);assert(!fs.existsSync(path.join(work,'reserved')));fs.unlinkSync(path.join(source,'index.html'));
fs.writeFileSync(path.join(source,'bad.mjs'),"import {phosphorIcon} from '../review-support.mjs';");assert.match(run('bad-import').stderr,/Missing local asset/);assert(!fs.existsSync(path.join(work,'bad-import')));fs.writeFileSync(path.join(source,'bad.mjs'),"import {phosphorIcon} from './review-support.mjs';");assert.equal(run('supplied-import').status,0);fs.unlinkSync(path.join(source,'bad.mjs'));
// Build the two examples together, exactly as the standalone contract instructs.
const guide=fs.readFileSync(path.join(root,'references/template-contract.md'),'utf8');
const config=guide.match(/```js\n(export default [^]*?)\n```/)[1];
const previewHTML=guide.match(/```html\n([^]*?)\n```/)[1];
const moduleFile=path.join(source,'review.mjs');
fs.writeFileSync(moduleFile,config);
const {default:review}=await import(pathToFileURL(moduleFile));
assert.deepEqual(review.variants.map(v=>v.id),['A','B','C']);
assert.equal(review.context().stateModel,'independent');
for(const {id,name,src} of review.variants){
  assert.equal(src,`./${id}.html`);
  fs.writeFileSync(path.join(source,src),previewHTML.replace('<button>Order</button>',()=>`<button>${name}</button>`));
}
result=run('bakery');assert.equal(result.status,0,result.stderr);
const shell=path.join(fixture,'assets/shell.css'),shellText=fs.readFileSync(shell,'utf8');fs.writeFileSync(shell,shellText+'\nbody{gap:var(--not-in-kit)}');result=run('unknown-token');assert.notEqual(result.status,0);assert.match(result.stderr,/Unknown shell tokens: \["--not-in-kit"\]/);assert(!fs.existsSync(path.join(work,'unknown-token')));fs.writeFileSync(shell,shellText);
fs.unlinkSync(calculator);result=run('missing-geometry');assert.notEqual(result.status,0);assert.match(result.stderr,/Missing scripts\/derive\.mjs/);assert(!fs.existsSync(path.join(work,'missing-geometry')));fs.copyFileSync(path.join(root,'scripts/derive.mjs'),calculator);
fs.rmSync(path.join(fixture,'assets/kit'),{recursive:true});result=run('missing-kit');assert.notEqual(result.status,0);assert.match(result.stderr,/Missing vendored kit/);assert(!fs.existsSync(path.join(work,'missing-kit')));
console.log('PASS build, derived geometry, unchanged preview/helper, no overwrite, reserved name, unknown token, missing calculator and missing-kit guards. Evidence: '+work);

if(project)await browserCases();

async function browserCases(){
const req=createRequire(path.join(path.resolve(project),'package.json'));let pw;try{pw=req('playwright')}catch{pw=req('playwright-core')}
const shipped=fs.readFileSync(path.join(root,'assets/review-support.mjs'),'utf8'),origin='http://component-review.test';
const types={'.html':'text/html','.mjs':'text/javascript','.css':'text/css'};
let builds=0;
// files: {name: text}; returns the built directory. build.mjs is the shipped one, so the page is what an author gets.
function buildReview(review,files){
  const src=path.join(work,`case-src-${++builds}`),out=path.join(work,`case-${builds}`);fs.mkdirSync(src);
  fs.writeFileSync(path.join(src,'review.mjs'),`export default {title:'Fixture',brief:'b',baseline:'fixture',context:()=>(${review.context||'{}'}),id:${JSON.stringify(review.id)},revision:${review.revision||1},variants:${JSON.stringify(review.variants.map(id=>({id,name:`Option ${id}`,rationale:'r',tradeoff:'t',src:`./${id}.html`,previewHeight:160})))}};\n`);
  for(const [name,text] of Object.entries(files))fs.writeFileSync(path.join(src,name),text);
  const built=spawnSync(process.execPath,[path.join(root,'scripts/build.mjs'),src,out],{encoding:'utf8'});assert.equal(built.status,0,built.stderr);
  return out;
}
const preview=(body,script)=>`<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="./preview.css"><body>${body}<script type="module">import {registerPreview} from './review-support.mjs';\n${script}\n</script></body>`;
const counter=preview('<button id="go" style="width:80px;height:32px">Add</button> <button id="later" style="width:80px;height:32px">Later</button>',`let n=0;const element=document.querySelector('#go');
element.onclick=()=>{n++};document.querySelector('#later').onclick=()=>setTimeout(()=>{n++;document.dispatchEvent(new Event('reviewstatechange'))},60);
registerPreview({element,readState:()=>({n})});`);
const browser=await pw.chromium.launch();
// One isolated context per case. hooks[path] may replace a response: it returns a body, or undefined for the built file.
async function open(dirs,helper,hooks={}){
  const context=await browser.newContext({viewport:{width:1280,height:900}});context.setDefaultTimeout(8000);
  await context.addInitScript(()=>Object.defineProperty(navigator,'clipboard',{value:{writeText:()=>Promise.reject(new Error('denied'))}}));
  await context.route('**/*',async route=>{
    const url=new URL(route.request().url()),[,mount,...rest]=url.pathname.split('/'),name=rest.join('/')||'index.html',dir=dirs[mount];
    if(url.origin!==origin||!dir||!fs.existsSync(path.join(dir,name)))return route.fulfill({status:404,body:'missing'});
    const replaced=await hooks[`${mount}/${name}`]?.();
    const body=replaced??(name==='review-support.mjs'?helper:fs.readFileSync(path.join(dir,name)));
    await route.fulfill({contentType:types[path.extname(name)]||'application/octet-stream',body}).catch(()=>{});
  });
  return {context,page:await context.newPage()};
}
const frames=page=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>setTimeout(r)))));
const ready=page=>page.waitForFunction(()=>{const c=document.querySelector('#combine');return c?.oninput&&!c.readOnly&&[...document.querySelectorAll('iframe')].every(f=>f.contentWindow.componentReview)},null,{timeout:15000});
const load=async(page,mount)=>{await page.goto(`${origin}/${mount}/`);await ready(page)};
const article=(page,id)=>page.locator('article',{has:page.locator(`input[name=preferred][value="${id}"]`)});
const note=(page,id,field='Keep')=>article(page,id).locator('label',{hasText:field}).locator('textarea');
const write=async(page,id,value,field)=>{await article(page,id).locator('details').evaluate(d=>{d.open=true});await note(page,id,field).fill(value)};
const inside=(page,id)=>article(page,id).frameLocator('iframe');
const draft=(page,key)=>page.evaluate(k=>JSON.parse(localStorage.getItem(k)||'null'),`component-variants:${key}`);
const stored=(d,id,field='Keep')=>d.notes.find(n=>n.id===id&&n.field===field);
const show=async page=>{await page.locator('#show').click();return page.locator('#export').inputValue()};
// Reads the JSON contexts of one variant, or of the shared direction, back out of the exported text.
const section=(text,id)=>text.split('\n\n').find(part=>part.startsWith(`${id} (`));
const line=(text,label)=>JSON.parse(text.split('\n').find(l=>l.startsWith(label+': ')).slice(label.length+2));
const current=(text,id)=>line(section(text,id),'Current context').state,noted=(text,id)=>line(section(text,id),'Context when note last edited').state;

const cases={
async 1406(helper){
  const {context,page}=await open({bakery:path.join(work,'bakery')},helper);
  await load(page,'bakery');
  for(const {id,name} of review.variants){
    await inside(page,id).getByRole('button',{name,exact:true}).click();
    await write(page,id,'Keep '+id);
    await article(page,id).locator('summary').click();
  }
  await article(page,'B').locator('[name=preferred]').check();
  await page.locator('#combine').fill('Use A only');
  await page.locator('#copy').click();
  const text=await page.locator('#export').inputValue();
  assert.match(text,/Preferred: B /);
  assert.match(text,/Combine or other direction: Use A only/);
  for(const {id} of review.variants){
    assert(section(text,id).includes('Keep: Keep '+id),'missing note on '+id);
    assert.deepEqual(noted(text,id),{orders:1});
  }
  await context.close();
},
async 419(helper){
  const files={'A.html':counter,'B.html':counter,'C.html':counter},variants=['A','B','C'];
  const dirs={r1:buildReview({id:'drafts',variants},files),r2:buildReview({id:'drafts',revision:2,variants},files)};
  let hold=null,broken=false;
  const {context,page}=await open(dirs,helper,{'r1/B.html':async()=>{if(broken)return '<!doctype html><p>never registers</p>';await hold?.promise}});
  const facts=()=>page.evaluate(()=>({C:document.querySelector('[name=preferred][value=C]')?.checked,combine:document.querySelector('#combine').value}));
  await load(page,'r1');
  await inside(page,'C').locator('#go').click();await article(page,'C').locator('[name=preferred]').check();
  await write(page,'C','Keep C');await page.locator('#combine').fill('B then C');
  await page.reload();await ready(page);assert.deepEqual(await facts(),{C:true,combine:'B then C'},'plain reload');
  const before=await draft(page,'drafts:r1');assert.equal(stored(before,'C').context.state.n,1);assert.equal(before.combineContext.variants.C.state.n,1);
  // Edit A while B is still loading.
  hold=Promise.withResolvers();await page.reload({waitUntil:'commit'});await note(page,'A').waitFor({state:'attached'});
  await page.waitForFunction(()=>document.querySelector('iframe')?.contentWindow.componentReview&&!document.querySelector('article textarea').readOnly);
  await inside(page,'A').locator('#go').click();await write(page,'A','Keep A');
  const during=await draft(page,'drafts:r1'),locked=await page.evaluate(()=>[...document.querySelectorAll('article')].map(a=>a.querySelector('textarea').readOnly).concat(document.querySelector('#combine').readOnly));
  hold.resolve();hold=null;await ready(page);await page.reload();await ready(page);
  const after=await draft(page,'drafts:r1');
  assert.deepEqual(await facts(),{C:true,combine:'B then C'},'preference and direction after the second reload');
  assert.equal(await note(page,'C').inputValue(),'Keep C');assert.equal(await note(page,'A').inputValue(),'Keep A');
  assert.deepEqual(stored(after,'C'),stored(before,'C'));assert.deepEqual(after.combineContext,before.combineContext);assert.equal(stored(after,'A').context.state.n,1);
  assert.deepEqual(during,after,'the draft saved while B loads is already whole');
  assert.deepEqual(locked,[false,true,true,true],'fields without a live preview are read-only');
  // B never registers: the draft stays readable and exportable, other notes still save, and a retry restores everything.
  broken=true;await page.reload();await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('B: preview not ready'),null,{timeout:15000});
  await write(page,'A','Keep A again');const failedText=await show(page);
  for(const part of ['Preferred: C','Keep: Keep A again','Keep: Keep C','Combine or other direction: B then C'])assert(failedText.includes(part),`failed B export lacks ${part}`);
  broken=false;await page.reload();await ready(page);
  assert.deepEqual(await facts(),{C:true,combine:'B then C'},'retry');assert.equal(await note(page,'A').inputValue(),'Keep A again');
  assert.deepEqual(stored(await draft(page,'drafts:r1'),'C'),stored(before,'C'));await write(page,'B','Keep B');
  await load(page,'r2');assert.deepEqual(await facts(),{C:false,combine:''},'revision 2 starts empty');assert.equal(await note(page,'C').inputValue(),'');
  await load(page,'r1');for(const id of variants)await write(page,id,'');await page.locator('#combine').fill('');await page.locator('#clear').click();
  await page.reload();await ready(page);assert.deepEqual(await facts(),{C:false,combine:''},'clearing persists');
  const cleared=await draft(page,'drafts:r1');assert(cleared.notes.every(n=>n.value===''&&n.context===null)&&cleared.combineContext===null&&cleared.preferred==='');
  await context.close();
},
async 420(helper){
  const dirs={r1:buildReview({id:'counts',variants:['A']},{'A.html':counter})};
  for(const act of ['click','Enter']){
    const {context,page}=await open(dirs,helper);await load(page,'r1');await write(page,'A','At zero');
    assert.equal(current(await show(page),'A').n,0);const go=inside(page,'A').locator('#go'),text=page.locator('#export');
    const matches=async(n,what)=>{await frames(page);const seen=await text.inputValue();assert.equal(current(seen,'A').n,n,`${what}: open text`);assert.equal(noted(seen,'A').n,0,`${what}: note context`);assert.equal(await show(page),seen,`${what}: fresh Show`)};
    for(let n=1;n<=3;n++){if(act==='click')await go.click();else{await go.focus();await page.keyboard.press('Enter')}await matches(n,`${act} ${n}`)}
    for(let i=0;i<2;i++)await go.click();await matches(5,'consecutive clicks');
    await inside(page,'A').locator('#later').click();await page.waitForFunction(()=>document.querySelector('iframe').contentWindow.componentReview.readState().n===6);await matches(6,'reviewstatechange');
    await context.close();
  }
},
async 421(helper){
  const menu=preview('<style id="override">#menu{display:flex !important}</style><style>#menu{width:100px;height:48px}</style><button id="trigger" aria-expanded="false">Menu</button><div id="wrap"><div id="menu" hidden>Item</div></div>',`const trigger=document.querySelector('#trigger'),menu=document.querySelector('#menu');
const set=open=>{menu.hidden=!open;trigger.setAttribute('aria-expanded',String(open));if(!open)trigger.focus()};
trigger.onclick=()=>set(true);document.addEventListener('keydown',e=>{if(e.key==='Escape')set(false)});registerPreview({element:trigger,readState:()=>({open:!menu.hidden})});`);
  const {context,page}=await open({r1:buildReview({id:'popup',variants:['A']},{'A.html':menu})},helper);await load(page,'r1');
  const frame=page.frames().find(f=>f.url().endsWith('/A.html')),trigger=frame.locator('#trigger');
  const check=async open=>{await frames(page);return frame.evaluate(async open=>{const {checkPopupVisibility}=await import('./review-support.mjs');try{checkPopupVisibility({trigger:document.querySelector('#trigger'),popup:document.querySelector('#menu'),open});return 'pass'}catch(e){return e.message}},open)};
  const painted=()=>frame.evaluate(()=>{const m=document.querySelector('#menu'),r=m.getBoundingClientRect();return {hidden:m.hidden,visible:m.checkVisibility(),hit:document.elementFromPoint(r.left+4,r.top+4)===m,focused:document.activeElement.id}});
  await trigger.click();assert.equal(await check(true),'pass');await page.keyboard.press('Escape');
  const mismatch=await check(false);assert.deepEqual(await painted(),{hidden:true,visible:true,hit:true,focused:'trigger'},'fixture paints the dismissed menu');
  assert.match(mismatch,/expected=false, expanded=false, visible=true/);
  await frame.evaluate(()=>document.querySelector('#override').remove());
  assert.equal(await check(false),'pass');assert.deepEqual(await painted(),{hidden:true,visible:false,hit:false,focused:'trigger'});
  await trigger.click();assert.equal(await check(true),'pass','reopen');
  const aria=value=>frame.evaluate(v=>document.querySelector('#trigger').setAttribute('aria-expanded',v),value);
  await aria('false');assert.match(await check(true),/expanded=false/);await aria('true');
  await page.keyboard.press('Escape');await aria('true');assert.match(await check(false),/expanded=true/);await aria('false');
  // The popup itself is not hidden; an ancestor removes it.
  for(const hide of ['display:none','visibility:hidden','content-visibility:hidden']){
    await frame.evaluate(css=>{document.querySelector('#menu').hidden=false;document.querySelector('#wrap').style.cssText=css},hide);
    assert.equal(await check(false),'pass',`ancestor ${hide}`);assert.match(await check(true),/visible=false/);
  }
  await context.close();
},
async 437(helper){
  const collections=preview('<button id="add">Add</button>',`const element=document.querySelector('#add'),sends=new Set(),counts=new Map();let next=1;
element.onclick=()=>{const id='noise/'+next++;sends.add(id);counts.set(id,1)};
registerPreview({element,readState:()=>({route:{sends,counts},asArray:[...sends],empty:{set:new Set(),map:new Map(),list:[]},off:false,zero:0,none:null})});`);
  const state=(...ids)=>({route:{sends:ids,counts:ids.map(id=>[id,1])},asArray:ids,empty:{set:[],map:[],list:[]},off:false,zero:0,none:null});
  const cyclic=preview('<button id="go">Break</button>',`const element=document.querySelector('#go'),shared={ok:1},tree={name:'root',first:shared,second:shared};tree.children=[{parent:tree}];let broken=false;
element.onclick=()=>{broken=true};registerPreview({element,readState:()=>{if(broken)throw new Error('fixture lost');return {tree,pick:()=>1,big:10n,ratio:NaN,kept:'yes'}}});`);
  const dirs={r1:buildReview({id:'sets',context:"{palette:new Set(['noise'])}",variants:['A']},{'A.html':collections}),r2:buildReview({id:'cycle',variants:['A','B']},{'A.html':collections,'B.html':cyclic})};
  const {context,page}=await open(dirs,helper);await load(page,'r1');const add=inside(page,'A').locator('#add');
  await add.click();await write(page,'A','Needs a second send');await page.locator('#combine').fill('Merge sends');
  const first=await show(page),direction=text=>line(text,'Context when direction last edited');
  assert.deepEqual(current(first,'A'),state('noise/1'),'current');assert.deepEqual(noted(first,'A'),state('noise/1'),'note');
  assert.deepEqual(direction(first).variants.A.state,state('noise/1'),'direction');assert.deepEqual(direction(first).palette,['noise'],'review facts');
  await add.click();await frames(page);
  const second=await show(page);assert.deepEqual(current(second,'A'),state('noise/1','noise/2'));assert.deepEqual(noted(second,'A'),state('noise/1'),'live changes leave the note alone');assert.deepEqual(direction(second),direction(first));
  const saved=await draft(page,'sets:r1');assert.deepEqual(stored(saved,'A').context.state,state('noise/1'));assert.deepEqual(saved.combineContext,direction(first));
  await page.reload();await ready(page);await page.locator('#copy').click();await page.waitForFunction(()=>document.querySelector('#status').textContent.startsWith('Select and copy'));
  const fallback=await page.locator('#export').inputValue();assert.deepEqual(current(fallback,'A'),state());assert.deepEqual(noted(fallback,'A'),state('noise/1'),'after reload');assert.deepEqual(direction(fallback),direction(first));
  assert.equal(await show(page),fallback);
  await load(page,'r2');await write(page,'B','First');await write(page,'B','Still editable');const text=await show(page),facts=noted(text,'B');
  assert(text.includes('Keep: Still editable'));assert.equal(facts.kept,'yes');assert.deepEqual([facts.tree.first,facts.tree.second],[{ok:1},{ok:1}],'a shared object is not a cycle');
  assert.deepEqual(facts.tree.children[0].parent,{unsupported:'circular reference',at:'B: state.tree.children[0].parent'});
  for(const key of ['pick','big','ratio'])assert.equal(facts[key].at,`B: state.${key}`);
  await inside(page,'B').locator('#go').click();await write(page,'B','After failure');await page.reload();await ready(page);
  assert.equal(await note(page,'B').inputValue(),'After failure');assert.deepEqual(stored(await draft(page,'cycle:r1'),'B').context.state,{unsupported:'Error: fixture lost',at:'B: state'});
  await context.close();
},
};
// The behaviour each control edits out of the served helper; the text must still be there, so a control cannot go stale.
const controls={
  1406:[['dropping unselected notes',[['for(const e of entries.filter(e=>e.id===v.id&&e.input.value.trim()))','for(const e of entries.filter(e=>e.id===preferred?.id&&e.id===v.id&&e.input.value.trim()))']],/missing note on A/]],
  419:[['restoring each variant only as it mounts',[['const mounts=review.variants.map(restoreVariant);\n',''],['await mountVariant(v,mounts[i])','await mountVariant(v,restoreVariant(v))']],/after the second reload/]],
  420:[['reading state in a capture-phase microtask',[['()=>requestAnimationFrame(changed),true','()=>queueMicrotask(changed),true']],/click 1: open text/],
    ['ignoring reviewstatechange',[["doc.addEventListener('reviewstatechange',()=>queueMicrotask(changed),true);",'']],/reviewstatechange: open text/]],
  421:[['trusting the hidden flag',[["if((node!==popup &&",'if(node.hidden || (node!==popup &&']],/visible=true/],
    ['ignoring aria-expanded',[['if(expanded!==open || ','if(']],/expanded=false/]],
  437:[['plain JSON serialization',[['try{return portable(read(),at)}','try{return structuredClone(read())}']],/^current/]],
};
const edited=pairs=>pairs.reduce((text,[from,to])=>{assert(text.includes(from),`control: the helper no longer holds ${from}`);return text.replace(from,()=>to)},shipped);
let failed=0;
try{
  for(const name of picked.length?picked:known){
    try{await cases[name](helperFile?fs.readFileSync(helperFile,'utf8'):shipped);console.log(`PASS ${name}`)}catch(error){failed++;console.log(`FAIL ${name}: ${error.message}`);continue}
    if(helperFile)continue;
    for(const [what,pairs,expected] of controls[name]){
      const caught=await cases[name](edited(pairs)).then(()=>null,error=>error);
      if(caught&&expected.test(caught.message))console.log(`PASS ${name} control: ${what} fails as expected`);
      else{failed++;console.log(`FAIL ${name} control: ${what}: ${caught?'unexpected failure: '+caught.message:'the case still passes'}`)}
    }
  }
}finally{await browser.close()}
if(failed)process.exitCode=1;
}
