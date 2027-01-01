import './node-version.mjs';
// Validate a trusted release envelope before interpreting its independent observations.
import { createHash } from 'node:crypto';
import { readdirSync, realpathSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { read, readSnapshot } from './contracts.mjs';
// Resolve npm packages only after the Node version check.
const { default: Ajv } = await import('ajv/dist/2020.js');

const schema = read(new URL('../assets/conformance.schema.json', import.meta.url));
const ajv = new Ajv({ ownProperties: true }).addSchema(schema);
export const dimensions = Object.keys(schema.$defs.checks.properties);
export const sha256 = (bytes) => createHash('sha256').update(bytes).digest('hex');
function requireThat(ok, message) {
  if (!ok) throw Error(message);
}
function validate(data, kind, label) {
  const check = ajv.getSchema(schema.$id + '#/$defs/' + kind);
  if (!check(data)) throw Error(label + ' ' + ajv.errorsText(check.errors));
}
const key = (x) => JSON.stringify([x.subject, x.surface, x.variant, x.environment]);
function unique(map, id, value) {
  requireThat(!map.has(id), 'Duplicate ' + id);
  map.set(id, value);
}

// Only the release graph is acyclic. Domain links such as reverse lookup may be cyclic.
export function inspectRelease(path) {
  const { data: index, bytes: indexBytes } = readSnapshot(path);
  validate(index, 'release', 'Release');
  const dir = dirname(path),
    names = new Set(readdirSync(dir)),
    files = new Set(),
    items = new Map();
  for (const { id, file, sha256: pin } of index.artifacts) {
    requireThat(names.has(file) && !files.has(file), 'Missing or repeated file ' + file);
    files.add(file);
    const location = join(dir, file);
    const { data: item, bytes } = readSnapshot(location);
    requireThat(sha256(bytes) === pin, 'Artifact drift ' + file);
    validate(item, 'artifact', file);
    requireThat(item.id === id, 'Wrong artifact ' + file);
    requireThat(index.audience !== 'public' || item.audience === 'public', 'Private artifact ' + id);
    requireThat(id === index.root || !item.targets, 'Only root declares targets: ' + id);
    unique(items, id, item);
  }
  const seen = new Set(),
    stack = new Set();
  function visit(id) {
    requireThat(!stack.has(id), 'Dependency cycle ' + id);
    if (seen.has(id)) return;
    const item = items.get(id);
    requireThat(item, 'Missing artifact ' + id);
    stack.add(id);
    const deps = new Set();
    for (const dep of item.requires) {
      requireThat(!deps.has(dep.id), 'Duplicate dependency ' + dep.id);
      deps.add(dep.id);
      const target = items.get(dep.id);
      requireThat(target, id + ' missing dependency ' + dep.id);
      requireThat(target.version === dep.version, 'Version mismatch ' + dep.id);
      for (const cap of dep.capabilities)
        requireThat(target.provides.includes(cap), dep.id + ' lacks ' + cap);
      visit(dep.id);
    }
    stack.delete(id);
    seen.add(id);
  }
  visit(index.root);
  requireThat(seen.size === items.size, 'Unreachable artifact in release');
  const targets = new Map();
  for (const t of items.get(index.root).targets ?? []) unique(targets, key(t), t);
  requireThat(targets.size, 'Root needs declared targets');
  return { revision: index.revision, releaseSha256: sha256(indexBytes), targets, items };
}

export function blankReport({ revision, releaseSha256, targets }) {
  return {
    format: 1,
    revision,
    releaseSha256,
    assessments: [...targets.values()].map(({ subject, surface, variant, environment }) => ({
      subject,
      surface,
      variant,
      environment,
      checks: Object.fromEntries(
        dimensions.map((k) => [k, { status: 'unknown', reason: 'Awaiting evidence' }]),
      ),
    })),
  };
}
export function validDay(d) {
  return (
    typeof d === 'string' &&
    /^\d{4}-\d{2}-\d{2}$/.test(d) &&
    Number.isFinite(Date.parse(d)) &&
    new Date(d).toISOString().slice(0, 10) === d
  );
}
export function assess(release, report, today = new Date().toISOString().slice(0, 10)) {
  requireThat(validDay(today), 'Invalid UTC day');
  validate(report, 'report', 'Evidence');
  requireThat(
    report.revision === release.revision && report.releaseSha256 === release.releaseSha256,
    'Stale release evidence',
  );
  const excluded = [];
  const pending = new Map(release.targets),
    counts = Object.fromEntries(schema.$defs.check.properties.status.enum.map((s) => [s, 0]));
  for (const row of report.assessments) {
    const id = key(row),
      target = pending.get(id);
    requireThat(target, 'Unexpected or duplicate assessment ' + id);
    pending.delete(id);
    for (const dim of dimensions) {
      const check = row.checks[dim],
        s = check.status,
        label = id + ' ' + dim;
      counts[s]++;
      if (['pass', 'fail', 'accepted-exception'].includes(s))
        requireThat(check.evidence, label + ' needs evidence');
      if (s !== 'pass') requireThat(check.reason, label + ' needs a reason');
      if (s === 'accepted-exception') {
        const d = check.reviewBy;
        requireThat(
          check.owner && check.decision && validDay(d),
          label + ' needs owner, decision and review date',
        );
        requireThat(d >= today, label + ' exception expired');
      } else requireThat(!check.decision && !check.reviewBy, label + ' exception metadata without exception');
    }
    const applicable = dimensions.some((d) => d !== 'verified' && row.checks[d].status !== 'not-applicable');
    requireThat(
      applicable === (row.checks.verified.status !== 'not-applicable'),
      id + ' verification scope differs from observations',
    );
    if (!applicable) excluded.push(JSON.parse(id));
    if (row.checks.published.status === 'pass')
      requireThat(
        target.implementation === 'implemented' && target.design === 'approved',
        id + ' cannot claim product release',
      );
    if (row.checks.verified.status === 'pass')
      requireThat(
        dimensions.every((d) => !['unknown', 'fail'].includes(row.checks[d].status)),
        id + ' verification contradicts observations',
      );
  }
  requireThat(!pending.size, 'Missing assessment ' + pending.keys().next().value);
  const state = counts.fail
    ? 'fail'
    : counts.unknown
      ? 'unknown'
      : counts['accepted-exception']
        ? 'accepted-exception'
        : counts.pass
          ? 'pass'
          : 'not-applicable';
  return {
    state,
    revision: release.revision,
    releaseSha256: release.releaseSha256,
    targets: release.targets.size,
    excluded,
    counts,
  };
}

// The caller supplies code, never a command from a record. Verify the clean control first.
export function challenge(fixture, check, cases) {
  function synchronous(result, fn) {
    requireThat(!result?.then, 'Use synchronous mutations and checks');
    requireThat(fn !== check || result !== false, 'Validator must throw a diagnostic on failure');
  }
  synchronous(check(structuredClone(fixture)), check);
  for (const { name, edit, expect } of cases) {
    const copy = structuredClone(fixture);
    synchronous(edit(copy), edit);
    let result;
    try {
      result = check(copy);
    } catch (err) {
      if (expect.test(err.message)) continue;
      throw Error(name + ' failed for the wrong reason: ' + err.message);
    }
    synchronous(result, check);
    throw Error('Mutation survived: ' + name);
  }
}

if (
  process.argv[1] &&
  existsSync(process.argv[1]) &&
  import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href
) {
  try {
    const [path, evidence, ...extra] = process.argv.slice(2);
    requireThat(path && !extra.length, 'Usage: conformance.mjs RELEASE.json [REPORT.json | --template]');
    const r = inspectRelease(path);
    const outcome =
      evidence === '--template'
        ? blankReport(r)
        : evidence
          ? assess(r, read(evidence))
          : {
              state: 'current',
              revision: r.revision,
              releaseSha256: r.releaseSha256,
              targets: [...r.targets.values()],
            };
    console.log(JSON.stringify(outcome, null, 2));
    if (evidence !== '--template' && !['current', 'pass'].includes(outcome.state)) process.exitCode = 2;
  } catch (error) {
    console.error(JSON.stringify({ state: 'invalid', error: error.message }));
    process.exitCode = 1;
  }
}
