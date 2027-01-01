import './node-version.mjs';
import fs from 'node:fs';import path from 'node:path';import assert from 'node:assert/strict';import {execFileSync,spawnSync} from 'node:child_process';import{createRequire}from'node:module';import{pathToFileURL}from'node:url';import{newReview,validateReview,selectVariant,resolveParts}from'../assets/model.mjs';
const[runtime,out]=process.argv.slice(2);if(!runtime||!out)throw Error('Usage: check-proposal-count.mjs PLAYWRIGHT OUTPUT');const root=path.resolve(import.meta.dirname,'..');fs.mkdirSync(out,{recursive:true});const pw=createRequire(import.meta.url)(runtime),evidence=[];
// A note may only name a proposal its own unit has (#422): the CLI, a saved review and an import all refuse it, naming the comment and the proposal.
const headerText=m=>`${m.projectId} / ${m.revision}`;
const note=(m,id,unitId,variantId,scope='unit',elementId=null)=>({id,revision:m.revision,target:{scope,pageId:null,unitId,variantId,elementId,viewport:'all',position:null},quote:'',category:'other',priority:'suggestion',text:`Note ${id}`,status:'open',createdAt:'2026-01-01T00:00:00.000Z',updatedAt:'2026-01-01T00:00:00.000Z',response:null,migration:null});
const withNotes=(m,...comments)=>({...newReview(m),comments});
function checkReferences(m,manifestFile,label,cases){
 const cli=(review,name)=>{const file=path.join(out,`feedback-${label}-${name}.json`);fs.writeFileSync(file,JSON.stringify(review));return {file,...spawnSync(process.execPath,[path.join(root,'scripts/validate.mjs'),file,manifestFile],{encoding:'utf8'})};};
 const good=cli(withNotes(m,note(m,'valid-a',cases[0].unitId,'A'),note(m,'valid-decision',cases[0].unitId,null,'decision')),'valid');assert.equal(good.status,0,good.stderr);
 const replacement=cli(withNotes(m,note(m,'replacement-a',cases[0].unitId,'A')),'replacement');assert.equal(replacement.status,0,replacement.stderr);
 const bad=cases.map(({unitId,variantId,scope='unit',elementId=null})=>{const id=`absent-${unitId}-${variantId.toLowerCase()}-${scope}`,r=cli(withNotes(m,note(m,id,unitId,variantId,scope,elementId)),id);assert.equal(r.status,1,`CLI accepted ${id}`);assert(r.stderr.includes(id)&&r.stderr.includes(`proposal ${variantId}`),`CLI does not name ${id} and ${variantId}: ${r.stderr}`);return {file:r.file,id,variantId};});
 return {good:good.file,replacement:replacement.file,bad};
}
async function checkReferencesInBrowser(browser,m,html,files){
 const page=await browser.newPage(),dialogs=[];page.on('dialog',d=>{dialogs.push(d.message());return d.accept();});
 const key=`wireframe-review:1:${m.projectId}:${m.revision}`,url=pathToFileURL(path.resolve(html)).href,read=f=>fs.readFileSync(f,'utf8');
 const seed=async text=>{await page.evaluate(([k,v])=>localStorage.setItem(k,v),[key,text]);await page.reload();},total=async()=>Number((await page.locator('#comment-count').innerText()).split('/')[1]);
 const stored=()=>page.evaluate(k=>JSON.parse(localStorage.getItem(k)).comments.map(c=>c.id),key),named=async({id,variantId},prefix)=>{await page.waitForFunction(p=>document.querySelector('#notice').textContent.startsWith(p),prefix);const text=await page.locator('#notice').textContent();assert(text.includes(id)&&text.includes(`proposal ${variantId}`),text);};
 await page.goto(url);
 for(const bad of files.bad){await seed(read(bad.file));await named(bad,'Saved review could not be loaded');assert.equal(await total(),0,'saved load kept an absent proposal note');}
 await seed(read(files.good));assert.equal(await total(),2);
 for(const bad of files.bad){await page.locator('#import-file').setInputFiles(bad.file);await named(bad,'Import refused');assert.deepEqual(dialogs,[],'rejected import asked for confirmation');assert.equal(await total(),2);assert.deepEqual(await stored(),['valid-a','valid-decision']);}
 await page.locator('#import-file').setInputFiles(files.replacement);await page.waitForFunction(()=>document.querySelector('#notice').textContent==='Imported validated review.');assert.equal(dialogs.length,1);assert.deepEqual(await stored(),['replacement-a']);
 await page.close();
}
for(const count of [1,2,3]){const m=JSON.parse(fs.readFileSync(path.join(root,'assets/example.manifest.json')));m.units=[m.units.find(u=>u.id==='hero')];m.units[0].variants=m.units[0].variants.slice(0,count);m.interactions=[];const file=path.join(out,`manifest-${count}.json`),html=path.join(out,`artifact-${count}.html`);fs.writeFileSync(file,JSON.stringify(m));execFileSync(process.execPath,[path.join(root,'scripts/build.mjs'),file,html]);const r=newReview(m);selectVariant(r,'hero','A');validateReview(JSON.parse(JSON.stringify(r)),JSON.parse(fs.readFileSync(path.join(root,'references/feedback.schema.json'))),m);if(count===1){const bad=structuredClone(r);bad.choices.hero.states.B='selected';assert.throws(()=>validateReview(bad,JSON.parse(fs.readFileSync(path.join(root,'references/feedback.schema.json'))),m));}
const files=count<3?checkReferences(m,file,`count-${count}`,[{unitId:'hero',variantId:['B','C'][count-1]},{unitId:'hero',variantId:['B','C'][count-1],scope:'element',elementId:'headline'}]):null;
for(const name of ['chromium','firefox','webkit']){const b=await pw[name].launch();try{const p=await b.newPage(),errors=[];p.on('pageerror',e=>errors.push(e.message));await p.goto(pathToFileURL(path.resolve(html)).href);assert.equal(await p.locator('#revision').textContent(),headerText(m));assert.equal(await p.locator('.proposal').count(),count);assert.equal(await p.locator('#preview option').count(),count);assert.equal(await p.locator('#note-variant option').count(),count);await p.locator('#view').selectOption('inspect');await p.locator('#preview').selectOption(['A','B','C'][count-1]);assert.equal(await p.locator('.proposal').count(),1);await p.locator('#view').selectOption('compare');assert.equal(await p.locator('.proposal').count(),count);assert.deepEqual(errors,[]);if(files)await checkReferencesInBrowser(b,m,html,files);evidence.push({name,count,rendered:true,header:true,roundTrip:true,absentProposalRejected:!!files});}finally{await b.close()}}}
// The All pages line names the letters its page rows have; hero keeps a C that no row shows.
const homeCases=[[[1,1],'Proposal A in each row'],[[2,2],'Compare A and B in each row'],[[3,3],'Compare A, B and C in each row'],[[1,2],'Compare A and B where a row has them']].map(([rows,words])=>{
 const m=JSON.parse(fs.readFileSync(path.join(root,'assets/example.manifest.json'))),name=rows.join('-'),file=path.join(out,`manifest-pages-${name}.json`),html=path.join(out,`artifact-pages-${name}.html`);
 m.units.filter(u=>u.kind==='page').forEach((u,i)=>{u.variants=u.variants.slice(0,rows[i]);});
 fs.writeFileSync(file,JSON.stringify(m));execFileSync(process.execPath,[path.join(root,'scripts/build.mjs'),file,html]);
 return {rows,html,line:`All pages · ${words}. Choose explicitly to record a preference.`};
});
for(const name of ['chromium','firefox','webkit']){
 const browser=await pw[name].launch();try{for(const {rows,html,line} of homeCases){
  const page=await browser.newPage();await page.goto(pathToFileURL(path.resolve(html)).href);
  assert.deepEqual(await page.locator('.page-alternatives').evaluateAll(all=>all.map(row=>row.querySelectorAll('.home-proposal').length)),rows);
  assert.equal(await page.locator('#context').textContent(),line,`${name}, page rows of ${rows.join(' and ')}`);
  await page.close();evidence.push({name,pageRows:rows,allPagesLine:line});
 }}finally{await browser.close()}
}
// Mixed page/leaf counts exercise both global choices and page overrides.
const mixed=JSON.parse(fs.readFileSync(path.join(root,'assets/example.manifest.json')));
const counts={home:2,header:1,hero:3,proof:2,footer:1};
for(const unit of mixed.units){unit.variants=unit.variants.slice(0,counts[unit.id]||1);for(const variant of unit.variants)for(const part of variant.composition||[])if(!['A','B','C'].slice(0,counts[part.unitId]||1).includes(part.variantId))part.variantId='A';}
const mixedFile=path.join(out,'manifest-mixed.json'),mixedHtml=path.join(out,'artifact-mixed.html');
fs.writeFileSync(mixedFile,JSON.stringify(mixed));execFileSync(process.execPath,[path.join(root,'scripts/build.mjs'),mixedFile,mixedHtml]);
const feedbackSchema=JSON.parse(fs.readFileSync(path.join(root,'references/feedback.schema.json'))),review=newReview(mixed);
selectVariant(review,'home','B');selectVariant(review,'hero','C');review.pageOverrides.home={proof:'A'};
validateReview(JSON.parse(JSON.stringify(review)),feedbackSchema,mixed);
assert.equal(resolveParts(mixed,review,'home','B').find(x=>x.unitId==='hero').variantId,'C');
assert.equal(resolveParts(mixed,review,'home','B').find(x=>x.unitId==='proof').variantId,'A');
const invalid=structuredClone(review);invalid.pageOverrides.home.header='B';assert.throws(()=>validateReview(invalid,feedbackSchema,mixed));
// hero has a C, so a C on proof or a B on header must be judged against its own unit.
const mixedFiles=checkReferences(mixed,mixedFile,'mixed',[{unitId:'header',variantId:'B'},{unitId:'proof',variantId:'C'}]);
for(const name of ['chromium','firefox','webkit']){
 const browser=await pw[name].launch();try{
  const page=await browser.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));await page.goto(pathToFileURL(path.resolve(mixedHtml)).href);
  assert.equal(await page.locator('#revision').textContent(),headerText(mixed));
  await page.locator('#page').selectOption('home');
  for(const [id,count]of Object.entries(counts)){
   await page.locator('#unit').selectOption(id);await page.locator('#view').selectOption('compare');
   assert.equal(await page.locator('.proposal').count(),count,id);assert.equal(await page.locator('#preview option').count(),count,id);
   await page.locator('#view').selectOption('inspect');await page.locator('#preview').selectOption(['A','B','C'][count-1]);
   assert.equal(await page.locator('.proposal').count(),1);
   await page.locator('#view').selectOption('selection');assert.equal(await page.locator('.proposal').count(),1);
  }
  assert.deepEqual(errors,[]);await checkReferencesInBrowser(browser,mixed,mixedHtml,mixedFiles);evidence.push({name,mixedCounts:counts,header:true,absentProposalRejected:true,roundTrip:true,globalSelection:true,pageOverride:true,invalidOverrideRejected:true});
 }finally{await browser.close()}
}
fs.writeFileSync(path.join(out,'verification.json'),JSON.stringify(evidence,null,2));console.log('PASS twelve proposal-count browser cases including mixed page/leaf composition, project and revision header, feedback round trips, and notes on absent proposals refused by the CLI, saved load and import; the All pages line names the letters of four sets of page rows');
