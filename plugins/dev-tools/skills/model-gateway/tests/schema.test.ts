import assert from 'node:assert/strict';
import { test } from 'node:test';
import { prepareSchema } from '../core/schema.ts';
import type { Schema } from '../core/schema.ts';

/** A tool with one required property `x`. */
const tool = (x: Schema): Schema => ({ type: 'object', properties: { x }, required: ['x'] });
const sentX = (x: Schema) => prepareSchema(tool(x)).sent.properties?.x;
const optionalX = (x: Schema) => prepareSchema({ type: 'object', properties: { x } }).sent.properties?.x;
/** The messages for the value of `x`, each with its path. */
const problems = (x: Schema, value: unknown) =>
  prepareSchema(tool(x)).check({ x: value }).map(({ path, message }) => `${path} ${message}`);
/** For schema parts that the type does not even allow. */
const wild = (schema: object) => schema as Schema;

test('a full schema, nested parts included, becomes one that strict mode takes', () => {
  const { sent, removed } = prepareSchema({
    type: 'object',
    properties: {
      city: { type: 'string', description: 'Where.', minLength: 1 },
      days: { type: 'integer', minimum: 1, maximum: 7 },
      stops: {
        type: 'array',
        maxItems: 3,
        items: { type: 'object', properties: { name: { type: 'string', pattern: '^[a-z]+$' } }, required: ['name'] },
      },
    },
    required: ['city', 'stops'],
  });
  assert.deepEqual(sent, {
    type: 'object',
    properties: {
      city: { type: 'string', description: 'Where. Limits: minLength 1.' },
      days: { type: ['integer', 'null'], description: 'Limits: minimum 1, maximum 7.' },
      stops: {
        type: 'array',
        description: 'Limits: maxItems 3.',
        items: {
          type: 'object',
          properties: { name: { type: 'string', description: 'Limits: pattern ^[a-z]+$.' } },
          required: ['name'],
          additionalProperties: false,
        },
      },
    },
    required: ['city', 'days', 'stops'],
    additionalProperties: false,
  });
  assert.deepEqual(removed, [
    { path: '#/properties/city', keyword: 'minLength', value: 1 },
    { path: '#/properties/days', keyword: 'minimum', value: 1 },
    { path: '#/properties/days', keyword: 'maximum', value: 7 },
    { path: '#/properties/stops', keyword: 'maxItems', value: 3 },
    { path: '#/properties/stops/items/properties/name', keyword: 'pattern', value: '^[a-z]+$' },
  ]);
});

test('the full schema is not changed', () => {
  const full = tool({ type: 'string', minLength: 1 });
  prepareSchema(full);
  assert.deepEqual(full, { type: 'object', properties: { x: { type: 'string', minLength: 1 } }, required: ['x'] });
});

const limits: [string, Schema, unknown, unknown, string][] = [
  ['minimum', { type: 'number', minimum: 2 }, 2, 1.9, 'must be at least 2'],
  ['maximum', { type: 'integer', maximum: 2 }, 2, 3, 'must be at most 2'],
  ['exclusiveMinimum', { type: 'number', exclusiveMinimum: 2 }, 2.1, 2, 'must be more than 2'],
  ['exclusiveMaximum', { type: 'number', exclusiveMaximum: 2 }, 1.9, 2, 'must be less than 2'],
  ['minLength', { type: 'string', minLength: 2 }, 'ab', '\u{1f600}', 'must have at least 2 characters'],
  ['maxLength', { type: 'string', maxLength: 1 }, '\u{1f600}', 'ab', 'must have at most 1 characters'],
  ['pattern', { type: 'string', pattern: '^\\p{L}$' }, '\u00fc', '1', 'must match ^\\p{L}$'],
  ['minItems', { type: 'array', items: { type: 'integer' }, minItems: 2 }, [1, 2], [1], 'must have at least 2 items'],
  ['maxItems', { type: 'array', items: { type: 'integer' }, maxItems: 1 }, [1], [1, 2], 'must have at most 1 items'],
];
for (const [keyword, schema, good, bad, message] of limits) {
  test(`${keyword} is taken out, reported and still checked`, () => {
    const { sent, removed } = prepareSchema(tool(schema));
    assert.equal(keyword in (sent.properties?.x ?? {}), false);
    assert.deepEqual(removed.map((limit) => limit.keyword), [keyword]);
    assert.deepEqual(problems(schema, good), []);
    assert.deepEqual(problems(schema, bad), [`arguments.x ${message}`]);
  });
}

test('labels are taken out and reported too', () => {
  const { sent, removed } = prepareSchema({ $schema: 'https://example.org', title: 'Tool', type: 'object', properties: {} });
  assert.deepEqual(sent, { type: 'object', properties: {}, required: [], additionalProperties: false });
  assert.deepEqual(removed.map((label) => label.keyword), ['$schema', 'title']);
});

test('an unknown keyword is an error with its path', () => {
  assert.throws(() => prepareSchema(tool({ type: 'array', items: wild({ type: 'string', format: 'date' }) })), /^Error: #\/properties\/x\/items: format is not known here$/);
  assert.throws(() => sentX({ anyOf: [{ type: 'null' }, wild({ type: 'string', nullable: true })] }), /#\/properties\/x\/anyOf\/1: nullable is not known/);
  assert.throws(() => sentX(wild({ type: 'object', properties: {}, oneOf: [] })), /oneOf is not known/);
  assert.throws(() => sentX(wild({ anyOf: [{ type: 'string' }], allOf: [] })), /allOf is not known/);
});

test('a limit that does not belong to the type is unknown there', () => {
  assert.throws(() => sentX({ type: 'number', minLength: 1 }), /minLength is not known/);
  assert.throws(() => sentX({ type: 'string', minimum: 1 }), /minimum is not known/);
  assert.throws(() => sentX(wild({ type: 'boolean', enum: [true] })), /enum is not known/);
});

test('a limit written in an old or wrong way is an error', () => {
  assert.throws(() => sentX(wild({ type: 'number', minimum: 1, exclusiveMinimum: true })), /#\/properties\/x: exclusiveMinimum must be a number/);
  assert.throws(() => sentX(wild({ type: 'string', pattern: 1 })), /#\/properties\/x: pattern must be a string/);
});

test('an optional value becomes one that can be null', () => {
  assert.deepEqual(optionalX({ type: 'string' }), { type: ['string', 'null'] });
  assert.deepEqual(optionalX({ type: 'number' }), { type: ['number', 'null'] });
  assert.deepEqual(optionalX({ type: 'integer' }), { type: ['integer', 'null'] });
  assert.deepEqual(optionalX({ type: 'boolean' }), { type: ['boolean', 'null'] });
  assert.deepEqual(optionalX({ type: 'string', enum: ['a'] }), { anyOf: [{ type: 'string', enum: ['a'] }, { type: 'null' }] });
  assert.deepEqual(optionalX({ type: 'array', items: { type: 'string' } }), { anyOf: [{ type: 'array', items: { type: 'string' } }, { type: 'null' }] });
});

test('a value that can be null already is not wrapped twice', () => {
  assert.deepEqual(optionalX({ type: ['string', 'null'] }), { type: ['string', 'null'] });
  assert.deepEqual(optionalX({ anyOf: [{ type: 'string' }, { type: 'null' }] }), { anyOf: [{ type: 'string' }, { type: 'null' }] });
});

test('null beside an enum goes into its own form', () => {
  assert.deepEqual(sentX({ type: ['string', 'null'], enum: ['a', null] }), { anyOf: [{ type: 'string', enum: ['a'] }, { type: 'null' }] });
  assert.throws(() => sentX({ type: 'string', enum: ['a', null] }), /#\/properties\/x: null must stand in both type and enum/);
  assert.throws(() => sentX({ type: ['string', 'null'], enum: ['a'] }), /null must stand in both/);
});

test('a schema that strict mode cannot take is an error with its path', () => {
  assert.throws(() => prepareSchema({ type: 'string' }), /#: the root must be of type object/);
  assert.throws(() => prepareSchema({ anyOf: [tool({ type: 'string' })] }), /#: the root must be of type object/);
  assert.throws(() => sentX({}), /#\/properties\/x: type must be one of/);
  assert.throws(() => sentX({ type: 'text' }), /type must be one of/);
  assert.throws(() => sentX({ type: ['string', 'integer'] }), /type must be one of/);
  assert.throws(() => sentX({ type: 'string', anyOf: [{ type: 'string' }] }), /#\/properties\/x: anyOf and type cannot stand side by side/);
  assert.throws(() => sentX({ type: 'array' }), /#\/properties\/x: an array needs items/);
  assert.throws(() => sentX({ type: 'object' }), /#\/properties\/x: an object needs properties/);
  assert.throws(() => sentX(wild({ type: 'object', properties: {}, additionalProperties: { type: 'string' } })), /#\/properties\/x: free keys are not possible/);
  assert.throws(() => sentX({ type: 'object', properties: {}, required: ['y'] }), /#\/properties\/x: required names y/);
  assert.deepEqual(sentX({ type: 'object', properties: {}, additionalProperties: false }), { type: 'object', properties: {}, required: [], additionalProperties: false });
});

test('every type is checked', () => {
  const cases: [Schema, unknown, unknown][] = [
    [{ type: 'string' }, 'a', 1],
    [{ type: 'number' }, 1.5, '1'],
    [{ type: 'integer' }, 1, 1.5],
    [{ type: 'boolean' }, false, 0],
    [{ type: 'null' }, null, 0],
    [{ type: 'array', items: { type: 'string' } }, [], {}],
    [{ type: 'object', properties: {} }, {}, []],
  ];
  for (const [schema, good, bad] of cases) {
    assert.deepEqual(problems(schema, good), []);
    assert.deepEqual(problems(schema, bad), [`arguments.x must be of type ${schema.type}`]);
  }
  assert.deepEqual(problems({ type: 'object', properties: {} }, null), ['arguments.x must be of type object']);
  assert.deepEqual(problems({ type: 'object', properties: {} }, 'text'), ['arguments.x must be of type object']);
});

test('an object or a list that came as a JSON string says so', () => {
  const place: Schema = { type: 'object', properties: { city: { type: 'string' } } };
  assert.deepEqual(problems(place, '{"city":"Oslo"}'), ['arguments.x must be of type object, but came as a JSON string. Send the object itself, without quotes around it']);
  assert.deepEqual(problems({ type: 'array', items: place }, '[]'), ['arguments.x must be of type array, but came as a JSON string. Send the array itself, without quotes around it']);
  assert.deepEqual(problems({ type: 'array', items: place }, '{}'), ['arguments.x must be of type array']);
  assert.deepEqual(problems(place, ['{"city":"Oslo"}']), ['arguments.x must be of type object']);
  assert.deepEqual(problems(place, '{"city":'), ['arguments.x must be of type object']);
  assert.deepEqual(prepareSchema(tool(place)).check('{"x":{}}'), [{ path: 'arguments', message: 'must be of type object, but came as a JSON string. Send the object itself, without quotes around it' }]);
});

test('mistakes deep inside have their path', () => {
  const list: Schema = { type: 'array', items: { type: 'object', properties: { n: { type: 'integer', minimum: 1 } }, required: ['n'] } };
  assert.deepEqual(problems(list, [{ n: 1 }, { n: 0 }, {}]), ['arguments.x[1].n must be at least 1', 'arguments.x[2].n is missing']);
});

test('all mistakes come at once', () => {
  const { check } = prepareSchema({ type: 'object', properties: { a: { type: 'string' }, b: { type: 'string' } }, required: ['a', 'b'] });
  assert.deepEqual(check({ a: 1, c: 2 }).map((problem) => problem.path), ['arguments.c', 'arguments.a', 'arguments.b']);
});

test('missing and unknown properties are mistakes, also with names that every object inherits', () => {
  const { check } = prepareSchema(tool({ type: 'string' }));
  assert.deepEqual(check({}), [{ path: 'arguments.x', message: 'is missing' }]);
  assert.deepEqual(check({ x: 'a', toString: 1 }), [{ path: 'arguments.toString', message: 'is not a known property' }]);
  assert.deepEqual(prepareSchema({ type: 'object', properties: { constructor: { type: 'string' } } as Record<string, Schema> }).check({}), []);
  assert.throws(() => prepareSchema({ type: 'object', properties: {}, required: ['toString'] }), /required names toString/);
});

test('an optional property can be missing or null, a required one cannot', () => {
  const { check } = prepareSchema({ type: 'object', properties: { x: { type: 'string', minLength: 1 } } });
  assert.deepEqual([check({}), check({ x: null })], [[], []]);
  assert.equal(check({ x: '' }).length, 1);
  assert.deepEqual(problems({ type: 'string' }, null), ['arguments.x must be of type string']);
  assert.deepEqual(problems({ type: ['string', 'null'] }, null), []);
  assert.deepEqual(problems({ type: ['string', 'null'] }, 1), ['arguments.x must be of type string']);
});

test('enum and anyOf are checked', () => {
  assert.deepEqual(problems({ type: 'string', enum: ['a', 'b'] }, 'b'), []);
  assert.deepEqual(problems({ type: 'string', enum: ['a', 'b'] }, 'c'), ['arguments.x must be one of ["a","b"]']);
  assert.deepEqual(problems({ type: 'number', enum: [0.5, 1] }, 2), ['arguments.x must be one of [0.5,1]']);
  assert.deepEqual(problems({ type: 'integer', enum: [1, 2] }, 3), ['arguments.x must be one of [1,2]']);
  const forms: Schema = { anyOf: [{ type: 'integer', minimum: 1 }, { type: 'object', properties: { y: { type: 'string' } }, required: ['y'] }] };
  assert.deepEqual([problems(forms, 1), problems(forms, { y: 'a' })], [[], []]);
  assert.deepEqual(problems(forms, { y: 1 }), ['arguments.x fits none of the allowed forms: arguments.x must be of type integer; or arguments.x.y must be of type string']);
});

test('a nested definition expands at both uses, with local descriptions and limits', () => {
  const full: Schema = {
    $defs: {
      word: { type: 'string', minLength: 2, description: 'Name.' },
      place: tool({ $ref: '#/$defs/word', maxLength: 5, description: 'City.' }),
    },
    type: 'object',
    properties: {
      start: { $ref: '#/$defs/place' },
      stops: { type: 'array', items: { anyOf: [{ $ref: '#/$defs/place' }, { type: 'null' }] } },
    },
    required: ['start', 'stops'],
  };
  const before = structuredClone(full);
  const { sent, removed, check } = prepareSchema(full);
  const place = prepareSchema(tool({ type: 'string', description: 'City.', minLength: 2, maxLength: 5 })).sent;
  assert.deepEqual(sent, {
    type: 'object', additionalProperties: false, required: ['start', 'stops'],
    properties: { start: place, stops: { type: 'array', items: { anyOf: [place, { type: 'null' }] } } },
  });
  assert.deepEqual(removed.map(({ path, keyword }) => [path, keyword]), [
    ['#/properties/start/properties/x', 'minLength'], ['#/properties/start/properties/x', 'maxLength'],
    ['#/properties/stops/items/anyOf/0/properties/x', 'minLength'], ['#/properties/stops/items/anyOf/0/properties/x', 'maxLength'],
  ]);
  assert.deepEqual(check({ start: { x: 'Oslo' }, stops: [null, { x: 'Paris' }] }), []);
  assert.deepEqual(check({ start: { x: 'A' }, stops: [{ x: 'London' }] }).map(({ path }) => path), ['arguments.start.x', 'arguments.stops[0]']);
  assert.deepEqual(full, before);
});

test('the root can name an object and a nullable reference stays nullable', () => {
  const { sent, check } = prepareSchema({
    $defs: { request: { type: 'object', properties: { x: { $ref: '#/$defs/item' } } }, item: { type: ['string', 'null'] } },
    $ref: '#/$defs/request',
  });
  assert.deepEqual(sent.properties?.x, { type: ['string', 'null'] });
  assert.deepEqual(check({ x: null }), []);
  assert.equal(check({ x: 1 }).length, 1);
});

test('a sibling cannot overwrite a constraint', () => {
  assert.throws(() => prepareSchema({ ...tool({ $ref: '#/$defs/n', minimum: 0 }), $defs: { n: { type: 'integer', minimum: 1 } } }),
    /#\/properties\/x:.*minimum/);
});

test('a reference cannot read another file or address', () => {
  for (const $ref of ['other.json#/$defs/n', 'https://example.invalid/schema', '#/properties/x']) {
    assert.throws(() => sentX({ $ref }), /#\/properties\/x:.*\$ref.*local/);
  }
});

test('a missing definition names the reference site, even for an inherited name', () => {
  for (const name of ['absent', 'constructor']) {
    assert.throws(() => sentX({ $ref: '#/$defs/' + name }), /#\/properties\/x:.*missing.*(absent|constructor)/);
  }
});

test('a direct or indirect cycle names the reference that closes it', () => {
  const a = { $ref: '#/$defs/a' };
  assert.throws(() => prepareSchema({ ...tool(a), $defs: { a } }), /#\/\$defs\/a:.*cyclic.*a/);
  assert.throws(() => prepareSchema({ ...tool(a), $defs: { a: { $ref: '#/$defs/b' }, b: tool(a) } }),
    /#\/\$defs\/b\/properties\/x:.*cyclic.*a/);
});

test('unused definitions cannot hide a missing reference', () => {
  assert.throws(() => prepareSchema({ ...tool({ type: 'string' }), $defs: { bad: { $ref: '#/$defs/gone' } } }),
    /#\/\$defs\/bad:.*missing/);
});

test('small schemas cannot expand without bound', () => {
  const $defs: Record<string, Schema> = { n0: { type: 'string' } };
  for (let i = 1; i <= 129; i++) $defs['n' + i] = { $ref: '#/$defs/n' + (i - 1) };
  assert.throws(() => prepareSchema({ ...tool({ $ref: '#/$defs/n129' }), $defs }), /too many nested references/);
  for (let i = 1; i <= 14; i++) {
    const previous = { $ref: '#/$defs/n' + (i - 1) };
    $defs['n' + i] = { anyOf: [previous, previous] };
  }
  assert.throws(() => prepareSchema({ ...tool({ $ref: '#/$defs/n14' }), $defs }), /too many expanded schema nodes/);
});
