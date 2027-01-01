import './node-version.mjs';
// Portable, read-only v1 reader. JSON Schema owns shape; here are graph and evidence invariants.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const schema = JSON.parse(fs.readFileSync(new URL('../references/brand-system.schema.json', import.meta.url), 'utf8'));
const isObject = x => x !== null && typeof x === 'object' && !Array.isArray(x);
const has = (obj, key) => Object.hasOwn(obj, key);
const norm = s => s.trim().replace(/\s+/g, ' ').toLowerCase();
const eq = (a, b) => a === b;
const scopeKeys = Object.keys(schema.$defs.scope.properties);

// This is deliberately a small evaluator for the closed schema's keywords, not a general
// JSON Schema implementation. A future keyword cannot silently become unenforced.
function shape(spec, value) {
  const supported = new Set(['$schema', '$id', 'title', '$defs', '$ref', 'type', 'properties',
    'required', 'additionalProperties', 'const', 'enum', 'minLength', 'maxLength',
    'pattern', 'minimum', 'maximum', 'minItems', 'maxItems', 'items', 'uniqueItems']);
  if (Object.keys(spec).some(k => !supported.has(k))) throw Error('unsupported-schema-keyword');
  if (spec.$ref) {
    const name = spec.$ref.match(/^#\/\$defs\/([a-z]+)$/)?.[1];
    if (!name || !has(schema.$defs, name)) throw Error('unsupported-schema-reference');
    return shape(schema.$defs[name], value);
  }
  if (has(spec,'const') && !eq(value,spec.const)) return false;
  if (spec.enum && !spec.enum.includes(value)) return false;
  if (spec.type === 'object') {
    if (!isObject(value)) return false;
    if (spec.required?.some(k => !has(value,k))) return false;
    return Object.keys(value).every(k =>
      has(spec.properties,k) ? shape(spec.properties[k],value[k]) : spec.additionalProperties !== false);
  }
  if (spec.type === 'array') {
    if (!Array.isArray(value) || value.length < (spec.minItems ?? 0) ||
        value.length > (spec.maxItems ?? Infinity)) return false;
    if (spec.uniqueItems && new Set(value.map(v => JSON.stringify(v))).size !== value.length) return false;
    return value.every(v => shape(spec.items,v));
  }
  if (spec.type === 'string') return typeof value === 'string' && value.trim().length > 0 &&
    value.length >= (spec.minLength ?? 0) && value.length <= (spec.maxLength ?? Infinity) &&
    (!spec.pattern || new RegExp(spec.pattern).test(value));
  if (spec.type === 'number' || spec.type === 'integer') return typeof value === 'number' &&
    Number.isFinite(value) && (spec.type !== 'integer' || Number.isInteger(value)) &&
    value >= (spec.minimum ?? -Infinity) && value <= (spec.maximum ?? Infinity);
  return spec.type === undefined && has(spec,'const');
}

const scopeContains = (parent, child) => scopeKeys.every(k => !has(parent,k) || (has(child,k) && eq(parent[k],child[k])));
const scopeOverlap = (a,b) => scopeKeys.every(k => !has(a,k) || !has(b,k) || eq(a[k],b[k]));
const sameScope = (a,b) => scopeContains(a,b) && scopeContains(b,a);
const active = r => r.states.decision !== 'superseded';
const currentProof = (p,subject) => active(p) &&
  !['stale','failed'].includes(p.states.verification) && p.proof.verdict==='pass' &&
  p.proof.subjectRevision===subject.source.revision &&
  (subject.artifact ? p.proof.subjectArtifactSha256===subject.artifact.sha256 : !has(p.proof,'subjectArtifactSha256'));
const allowed = r => r.visibility === 'public';
const primaryRelation = { authority:null, variant:'variant-of', consumer:'uses', export:'export-of', proof:'verifies' };
const allowedTargets = { 'variant-of':['authority'], uses:['variant','export'], 'export-of':['variant'],
  verifies:['authority','variant','consumer','export'] };

function pngProblems(record, directory) {
  const a = record.artifact;
  // File bytes are read only for explicitly declared local PNG receipts. No URLs,
  // escape through "..", filename tricks, symlink escapes or unbounded file reads.
  if (a.path.includes('\\') || a.path.includes('\0') || path.isAbsolute(a.path) ||
      a.path.split('/').some(p => !p || p === '.' || p === '..')) return ['artifact-path'];
  try {
    const root = fs.realpathSync(directory);
    const file = fs.realpathSync(path.resolve(root,a.path));
    const rel = path.relative(root,file);
    if (!rel || path.isAbsolute(rel) || rel === '..' || rel.startsWith('..'+path.sep)) return ['artifact-path'];
    const stat = fs.statSync(file);
    if (!stat.isFile() || stat.size > 16*1024*1024) return ['artifact-file'];
    const bytes = fs.readFileSync(file);
    const errors = [];
    if (crypto.createHash('sha256').update(bytes).digest('hex') !== a.sha256) errors.push('artifact-digest');
    if (bytes.length < 33 || bytes.subarray(0,8).toString('hex') !== '89504e470d0a1a0a' ||
        bytes.readUInt32BE(8) !== 13 || bytes.subarray(12,16).toString() !== 'IHDR' ||
        bytes.readUInt32BE(16) !== record.scope.bitmapPx || bytes.readUInt32BE(20) !== record.scope.bitmapPx) {
      errors.push('artifact-dimensions');
    }
    return errors;
  } catch { return ['artifact-file']; }
}

export function validate(manifest, directory) {
  const errors = new Set();
  const add = code => errors.add(code);
  if (!isObject(manifest) || manifest.schemaVersion !== '1.0') return ['unsupported-version'];
  if (!shape(schema,manifest)) return ['schema'];
  const records = manifest.records, byId = new Map();
  for (const record of records) {
    if (byId.has(record.id)) add('duplicate-id');
    byId.set(record.id,record);
  }
  if (errors.size) return [...errors].sort();
  const authorities = new Map(), proofs = new Map();
  for (const record of records) {
    const {kind,scope,links} = record;
    const aliases = record.aliases.map(norm);
    if (aliases.some(a=>!a) || new Set(aliases).size !== aliases.length) add('duplicate-alias');
    if (has(scope,'bitmapPx') && (!has(scope,'logicalPx') || !has(scope,'density') ||
         Math.abs(scope.logicalPx*scope.density-scope.bitmapPx)>1e-9)) add('bitmap-scale');
    if ((kind === 'proof') !== has(record,'proof')) add('proof-shape');
    if (record.artifact && (kind !== 'export' || !has(scope,'bitmapPx'))) add('artifact-shape');
    else if (record.artifact) for (const code of pngProblems(record,directory)) add(code);
    if (kind === 'export' && has(scope,'bitmapPx') && !record.artifact) add('bitmap-receipt-required');
    const linkKeys = links.map(l=>l.relation+':'+l.target);
    if (new Set(linkKeys).size !== linkKeys.length) add('duplicate-relation');
    const expected = primaryRelation[kind];
    if (expected && links.filter(l=>l.relation===expected).length!==1) add('relation-cardinality');
    for (const link of links) {
      const other = byId.get(link.target);
      if (!other) { add('dangling-id'); continue; }
      if (other.id === record.id) { add('self-relation'); continue; }
      if (allowed(record) && !allowed(other)) add('public-reference-restricted');
      if (link.relation === 'supersedes') {
        if (other.kind!==kind || other.role!==record.role || other.states.decision!=='superseded')
          add('supersedes-target');
        continue;
      }
      if (link.relation!==expected || !allowedTargets[link.relation]?.includes(other.kind)) {
        add('relation-kind'); continue;
      }
      if (record.role!==other.role) add('relation-role');
      if (kind === 'proof') {
        if (!sameScope(scope,other.scope)) add('proof-scope');
        if (record.proof) {
          if (Boolean(other.artifact)!==has(record.proof,'subjectArtifactSha256')) add('proof-artifact-shape');
          if (!proofs.has(other.id)) proofs.set(other.id,[]);
          proofs.get(other.id).push(record);
        }
      } else if (!scopeContains(other.scope,scope)) add('relation-scope');
      // Raster delivery selects by the master logical size and surface, not bitmap size.
      if (kind==='export' && has(scope,'bitmapPx') && (!has(other.scope,'logicalPx') ||
          !has(other.scope,'surface') || other.scope.logicalPx!==scope.logicalPx ||
          other.scope.surface!==scope.surface)) add('logical-master-mismatch');
    }
    if (kind==='authority' && active(record)) {
      const peers = authorities.get(record.role) ?? [];
      if (peers.some(a=>scopeOverlap(a.scope,scope))) add('conflicting-authorities');
      peers.push(record); authorities.set(record.role,peers);
    }
  }
  for (const record of records) {
    if (record.kind==='proof') continue;
    if (record.states.verification === 'verified' && !(proofs.get(record.id) ?? []).some(p =>
        (record.visibility!=='public' || allowed(p)) && currentProof(p,record))) add('stale-or-missing-proof');
  }
  // Primary links are acyclic by kind; supersedes edges need cycle checks.
  const visited = new Set(), visiting = new Set();
  function cycle(record) {
    if (visiting.has(record.id)) return true;
    if (visited.has(record.id)) return false;
    visiting.add(record.id);
    const cyclic = record.links.filter(l=>l.relation==='supersedes').some(l=>byId.has(l.target) && cycle(byId.get(l.target)));
    visiting.delete(record.id); visited.add(record.id);
    return cyclic;
  }
  if (records.some(cycle)) add('supersedes-cycle');
  return [...errors].sort();
}

function findManifest(input) {
  try {
    const stat = fs.statSync(input);
    if (stat.isFile()) return {file:input};
    if (!stat.isDirectory()) return {status:'missing'};
    const root=fs.realpathSync(input);
    const candidates = ['brand-system.manifest.json','brand-system/brand-system.manifest.json']
      .filter(p=> { try {
        const full=path.join(root,p), rel=path.relative(root,fs.realpathSync(full));
        return fs.lstatSync(full).isFile() && rel!== '..' && !rel.startsWith('..'+path.sep) && !path.isAbsolute(rel);
      } catch {return false;} });
    if (candidates.length===0) return {status:'missing'};
    if (candidates.length>1) return {status:'ambiguous',candidates};
    return {file:path.join(input,candidates[0])};
  } catch { return {status:'missing'}; }
}

function readManifest(input, publicOnly) {
  const found = findManifest(input);
  if (!found.file) return found;
  try {
    if (fs.statSync(found.file).size>8*1024*1024) return {status:'invalid',errors:['manifest-size']};
    let manifest = JSON.parse(fs.readFileSync(found.file,'utf8'));
    if (publicOnly) {
      // Reject an unknown format, then project before any graph traversal or asset read.
      if (!shape(schema,manifest)) return {status:'invalid',errors:['schema']};
      manifest={...manifest,records:manifest.records.filter(allowed)};
      // Same answer as no index at all, so restricted records do not show by their absence.
      if (manifest.records.length===0) return {status:'missing'};
    }
    const errors=validate(manifest,path.dirname(found.file));
    return errors.length ? {status:'invalid',errors} : {manifest};
  } catch { return {status:'invalid',errors:['manifest-read']}; }
}

const querySpec={type:'object',additionalProperties:false,required:[],properties:{
  id:{$ref:'#/$defs/id'},kind:schema.$defs.record.properties.kind,role:{$ref:'#/$defs/id'},
  alias:{type:'string',minLength:1,maxLength:128},scope:{$ref:'#/$defs/scope'}}};
function goodQuery(q) {
  return isObject(q) && Object.keys(q).length>0 && shape(querySpec,q) &&
    Object.keys(q).some(k=>k!=='scope' || Object.keys(q.scope).length>0);
}
function matches(record,q) {
  return ['id','kind','role'].every(k=>!has(q,k) || q[k]===record[k]) &&
    (!has(q,'alias') || record.aliases.some(a=>norm(a)===norm(q.alias))) &&
    (!q.scope || scopeContains(q.scope,record.scope));
}

function ancestors(record,byId) {
  const found=new Map([[record.id,record]]);
  for (const r of found.values()) {
    for (const l of r.links) if (l.relation!=='supersedes' && byId.has(l.target)) found.set(l.target,byId.get(l.target));
  }
  return [...found.values()];
}
function issue(record,byId) {
  if (record.kind==='proof') {
    const subject = byId.get(record.links.find(l=>l.relation==='verifies')?.target);
    if (!subject || !currentProof(record,subject))
      return 'proof-not-current-pass';
    return null;
  }
  if (record.states.decision !== 'approved') return 'decision-not-approved';
  if (record.rights.status!=='cleared' && record.rights.status!=='not-applicable') return 'rights-unconfirmed';
  if (['stale','failed'].includes(record.states.verification)) return 'evidence-not-current';
  return null;
}

function lookup(manifest,query) {
  if (!goodQuery(query)) return {status:'invalid',reason:'query'};
  // The one output projection. No authentication or "include private" switch.
  const records=manifest.records.filter(allowed);
  const byId=new Map(records.map(r=>[r.id,r]));
  const hits=records.filter(r=>matches(r,query) && (active(r) || has(query,'id')));
  if (!hits.length) return {status:'missing'};
  if (hits.length>1) return {status:'ambiguous',candidates:hits.map(r=>({id:r.id,kind:r.kind,role:r.role,scope:r.scope})).sort((a,b)=>a.id.localeCompare(b.id,'en'))};
  const hit=hits[0], chain=ancestors(hit,byId);
  const evidence=records.filter(r=>r.kind==='proof' && r.links.some(l=>
      l.relation==='verifies' && chain.some(x=>x.id===l.target)));
  const attached=[...new Map([...chain.slice(1),...evidence.filter(r=>r.id!==hit.id)].map(r=>[r.id,r])).values()]
    .sort((a,b)=>a.id.localeCompare(b.id,'en'));
  const problem=chain.map(r=>issue(r,byId)).find(Boolean);
  return {status:problem?'unresolved':'found',...(problem?{reason:problem}:{}),record:hit,related:attached};
}

export function run(command,input,query) {
  if (!['validate','discover','lookup'].includes(command) || !input) return {status:'invalid',reason:'usage'};
  const read=readManifest(input,command!=='validate');
  if (!read.manifest) {
    if (read.status==='invalid' && command!=='validate') return {status:'invalid',reason:'manifest'};
    return read;
  }
  if (command==='validate') return {status:'valid'};
  if (command==='discover') return {status:'found',schemaVersion:'1.0',
    records:read.manifest.records.filter(allowed).sort((a,b)=>a.id.localeCompare(b.id,'en'))};
  return lookup(read.manifest,query);
}

const exits={valid:0,found:0,invalid:2,missing:3,ambiguous:4,unresolved:5};
const isMain = () => { try { return fs.realpathSync(process.argv[1]) === fileURLToPath(import.meta.url); } catch { return false; } };
if (isMain()) {
  const [command,input,raw,...extra]=process.argv.slice(2);
  let query, result;
  if (extra.length || (raw!==undefined && command!=='lookup')) result={status:'invalid',reason:'usage'};
  else {
    try { if (raw!==undefined) query=JSON.parse(raw); result=run(command,input,query); }
    catch { result={status:'invalid',reason:'input'}; }
  }
  console.log(JSON.stringify(result,null,2));
  process.exitCode=exits[result.status] ?? 2;
}
