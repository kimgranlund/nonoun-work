import './node-version.mjs';
// Optional read-only projection of a trusted producer's CSS inventory and observations.
import { existsSync, realpathSync } from 'node:fs';
import { isDeepStrictEqual } from 'node:util';
import { pathToFileURL } from 'node:url';
import { read, readSnapshot } from './contracts.mjs';
import { sha256, validDay } from './conformance.mjs';
// Resolve npm packages only after the Node version check.
const { default: Ajv } = await import('ajv/dist/2020.js');

const { id, text, target, check } = read(new URL('../assets/conformance.schema.json', import.meta.url)).$defs;
const list = (items, minItems = 1) => ({ type: 'array', items, uniqueItems: true, minItems });
const record = (required, optional = {}) => ({
  type: 'object', additionalProperties: false, required: Object.keys(required),
  properties: { ...required, ...optional },
});
const { design, implementation } = target.properties;
const validSource = new Ajv({ ownProperties: true }).compile({
  $defs: { id, text },
  ...record({
    format: { const: 1 }, revision: text,
    tokens: list(record({ id: { type: 'string', pattern: '^--[a-zA-Z_][a-zA-Z0-9_-]*$' }, source: text }), 0),
    declarations: list(record({ id, source: text, selector: text, property: text, value: text })),
    targets: list(record({
      context: id, consumer: id, surface: { enum: ['guide', 'product'] },
      state: id, variant: id, environment: text, design, implementation, candidates: list(id),
    }, {
      trace: record({ evidence: text, matched: list(id, 0) }, {
        winner: id, computed: text, verification: text, exception: check,
      }),
      delivery: text,
    })),
  }),
});

function requireThat(ok, code, detail = '') {
  if (!ok) throw Object.assign(Error(code + ' ' + detail), { code });
}
function index(items) {
  const map = new Map(items.map((x) => [x.id, x]));
  requireThat(map.size === items.length, 'DUPLICATE_ID');
  return map;
}

export function projectStyles(path, today = new Date().toISOString().slice(0, 10)) {
  const { data, bytes } = readSnapshot(path);
  requireThat(validSource(data), 'INVALID_SOURCE', validSource.errors?.[0].instancePath);
  const declarations = index(data.declarations), tokens = index(data.tokens);
  for (const [declaration, item] of declarations) {
    const { value } = item;
    // This example accepts a single direct reference or a simple literal.
    const token = /^var\((--[\w-]+)\)$/.exec(value)?.[1] ?? null;
    requireThat(token || /^[\w#.%+-]+$/.test(value), 'UNSUPPORTED_VALUE', declaration);
    requireThat(!token || tokens.has(token), 'UNKNOWN_TOKEN', declaration);
    item.token = token;
  }
  const contexts = new Set(), bindings = [];
  for (const t of data.targets) {
    const { context, consumer, surface, state, variant, environment, trace } = t;
    requireThat(!contexts.has(context), 'DUPLICATE_CONTEXT', context);
    contexts.add(context);
    const candidates = t.candidates.map((key) => declarations.get(key));
    requireThat(candidates.every(Boolean), 'UNKNOWN_DECLARATION', context);
    requireThat(new Set(candidates.map((c) => c.property)).size === 1, 'MIXED_PROPERTIES', context);
    if (trace) {
      requireThat(trace.matched.every((key) => t.candidates.includes(key)), 'UNKNOWN_MATCH', context);
      requireThat(!trace.winner || trace.matched.includes(trace.winner), 'UNMATCHED_WINNER', context);
      requireThat(!trace.computed || trace.winner, 'NO_WINNER', context);
      requireThat(!trace.verification || trace.computed, 'NO_COMPUTED_VALUE', context);
      if (trace.exception) {
        const { status, evidence, owner, reason, decision, reviewBy } = trace.exception;
        requireThat(trace.winner && !trace.verification && status === 'accepted-exception' &&
          evidence && owner && reason && decision && validDay(reviewBy), 'INVALID_EXCEPTION', context);
        requireThat(validDay(today) && reviewBy >= today, 'EXPIRED_EXCEPTION', context);
      }
    }
    if (t.delivery) {
      requireThat(surface === 'product', 'GUIDE_ONLY_SHIPPED', context);
      requireThat(t.design === 'approved' && t.implementation === 'implemented' && trace?.winner,
        'UNSUPPORTED_SHIPMENT', context);
    }
    for (const { id: declaration, selector, property, value, token } of candidates) {
      const effective = trace?.winner ? trace.winner === declaration : null;
      bindings.push({
        context, consumer, surface, state, variant, environment, selector, declaration, property, value, token,
        matched: trace ? trace.matched.includes(declaration) : null,
        effective, computed: effective ? trace.computed ?? null : null,
        verified: Boolean(effective && trace.verification), shipped: Boolean(effective && t.delivery),
        exception: Boolean(effective && trace.exception),
      });
    }
  }
  return { format: 1, profile: 'style-bindings', revision: data.revision, sourceSha256: sha256(bytes), bindings };
}

export function checkStyles(registry, path) {
  const expected = projectStyles(path);
  requireThat(registry?.revision === expected.revision && registry.sourceSha256 === expected.sourceSha256,
    'STALE_REGISTRY');
  if (Array.isArray(registry.bindings))
    for (const row of registry.bindings)
      requireThat(!(row?.surface === 'guide' && row.shipped), 'GUIDE_ONLY_SHIPPED');
  requireThat(isDeepStrictEqual(registry, expected), 'PROJECTION_DRIFT');
  return { state: 'current', revision: registry.revision, bindings: registry.bindings.length };
}

const fields = ['consumer', 'selector', 'declaration', 'token', 'context', 'property'];
export function lookupStyles(registry, path, query) {
  checkStyles(registry, path);
  requireThat(query && typeof query === 'object' && !Array.isArray(query), 'INVALID_QUERY');
  const filters = Object.entries(query);
  requireThat(filters.length && filters.every(([k, v]) => fields.includes(k) && typeof v === 'string' && v.trim()),
    'INVALID_QUERY');
  const rows = registry.bindings.filter((row) => filters.every(([key, value]) => row[key] === value));
  const ambiguous = !query.token && new Set(rows.map((row) => row.context)).size > 1;
  return { state: !rows.length ? 'unknown' : ambiguous ? 'ambiguous' : 'resolved', rows };
}

if (process.argv[1] && existsSync(process.argv[1]) &&
    import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href) {
  try {
    const [source, file, query, ...extra] = process.argv.slice(2);
    requireThat(source && file && !extra.length && !(file === '--build' && query !== undefined),
      'USAGE', 'styles.mjs SOURCE.json (--build | REGISTRY.json [QUERY_JSON])');
    const result = file === '--build' ? projectStyles(source) : query !== undefined
      ? lookupStyles(read(file), source, JSON.parse(query)) : checkStyles(read(file), source);
    console.log(JSON.stringify(result, null, 2));
    if (['unknown', 'ambiguous'].includes(result.state)) process.exitCode = 2;
  } catch (err) {
    console.error(JSON.stringify({ state: 'invalid', error: err.message }));
    process.exitCode = 1;
  }
}
