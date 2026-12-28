const fs = require('node:fs'),
  path = require('node:path');
const Ajv = require('ajv/dist/2020');
const { compile, rule } = require('./tokens.cjs');
const validate = new Ajv({ allErrors: true }).compile(require('../assets/system.schema.json'));
const norm = (s) => s.trim().toLowerCase();
function inspect(file, query, context, emit = false) {
  const root = path.dirname(fs.realpathSync(file));
  const read = (p) => {
    const dest = fs.realpathSync(path.resolve(root, p));
    rule(
      !path.isAbsolute(p) && dest.startsWith(root + path.sep) && fs.statSync(dest).isFile(),
      'REG001',
      p,
      'expected an internal file',
    );
    return fs.readFileSync(dest, 'utf8');
  };
  const d = JSON.parse(fs.readFileSync(file, 'utf8'));
  rule(validate(d), 'REG002', file, JSON.stringify(validate.errors));
  const { ids, mapped, ratios, output, trace } = compile(
    JSON.parse(read(d.tokens)),
    d.contrast,
    read(d.styles),
  );
  const records = new Map(),
    keys = new Map();
  for (const r of d.records) {
    rule(!records.has(r.id), 'REG003', r.id, 'duplicate ID');
    records.set(r.id, r);
    for (const key of [r.id, r.name, ...(r.aliases || [])].map(norm)) {
      rule(key && (!keys.has(key) || keys.get(key) === r.id), 'REG004', key, 'ambiguous lookup');
      keys.set(key, r.id);
    }
    read(r.source);
    if (r.kind === 'component') {
      rule(r.example && r.states?.length, 'REG005', r.id, 'example and states required');
      read(r.example);
    }
    if (r.kind === 'token') rule(ids.includes(r.id), 'REG006', r.id, 'missing token definition');
    if (r.kind === 'action')
      rule(
        r.requires?.length && r.requires.every((k) => d.contexts.includes(k)) && r.outcome && r.recovery,
        'REG007',
        r.id,
        'declare allowed contexts, outcome and recovery',
      );
    if (r.delivery === 'public') {
      rule(
        r.releaseEvidence && r.design !== 'proposed',
        'REG008',
        r.id,
        'a public claim needs release evidence and a reviewed design',
      );
      read(r.releaseEvidence);
    }
  }
  const edges = {
    'belongs-to': ['component', 'family'],
    uses: ['component', 'token'],
    invokes: ['component', 'action'],
    names: ['term', 'action'],
  };
  for (const r of d.records)
    for (const { rel, to } of r.links) {
      const [from, target] = edges[rel];
      rule(
        from === r.kind && records.get(to)?.kind === target,
        'REG009',
        r.id,
        'invalid ' + rel + ' edge to ' + to,
      );
    }
  if (emit) return output;
  rule(read('generated.css') === output, 'GEN001', 'generated.css', 'regenerate the CSS from the source');
  if (!query)
    return {
      product: d.product,
      revision: d.revision,
      records: records.size,
      tokens: ids.length,
      mapped,
      ratios,
    };
  if (ids.includes(query) && !keys.has(norm(query))) return trace(query);
  const record = records.get(keys.get(norm(query)));
  rule(record, 'REG010', query, 'unknown ID or term');
  const related = record.links.map((link) => records.get(link.to));
  const incoming = d.records.filter((r) => r.links.some((edge) => edge.to === record.id)).map((r) => r.id);
  const result = { record, related, incoming };
  result.tokens = [record, ...related].filter((r) => r.kind === 'token').map((t) => trace(t.id));
  if (context) {
    rule(d.contexts.includes(context), 'REG011', context, 'unknown context');
    const action = record.kind === 'action' ? record : related.find((r) => r.kind === 'action');
    rule(action, 'REG012', query, 'no directly related action');
    result.allowed = action.requires.includes(context);
    result.message = result.allowed ? action.outcome : action.recovery;
  }
  return result;
}
if (require.main === module) {
  try {
    const [file, query, flag, context, ...extra] = process.argv.slice(2);
    if (!file || extra.length || (flag && (flag !== '--context' || !context || query === '--css')))
      throw Error('usage: node scripts/inspect.cjs system.json [--css | query [--context id]]');
    const emit = query === '--css';
    const result = inspect(file, query, context, emit);
    process.stdout.write(emit ? result : JSON.stringify(result, null, 2) + '\n');
  } catch (e) {
    console.error(e.message);
    process.exitCode = 1;
  }
}
module.exports = inspect;
