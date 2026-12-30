// One tool, two schemas: the project writes the full one, the provider gets a reduced one that strict mode accepts everywhere,
// and the arguments are checked here against the full one. This is a small part of JSON Schema, and everything else is refused.

export type Schema = {
  $defs?: Record<string, Schema>;
  $ref?: string;
  $schema?: string;
  title?: string;
  description?: string;
  type?: string | string[];
  properties?: Record<string, Schema>;
  required?: string[];
  additionalProperties?: false;
  items?: Schema;
  anyOf?: Schema[];
  enum?: (string | number | null)[];
  minimum?: number;
  maximum?: number;
  exclusiveMinimum?: number;
  exclusiveMaximum?: number;
  minLength?: number;
  maxLength?: number;
  pattern?: string;
  minItems?: number;
  maxItems?: number;
};

export type Removed = { path: string; keyword: string; value: unknown };
export type Problem = { path: string; message: string };

type Limit = { holds: (value: any, limit: any) => boolean; says: (limit: unknown) => string };

const characters = (text: string) => [...text].length; // not UTF-16 units
const NUMBER_LIMITS: Record<string, Limit> = {
  minimum: { holds: (value, limit) => value >= limit, says: (limit) => `must be at least ${limit}` },
  maximum: { holds: (value, limit) => value <= limit, says: (limit) => `must be at most ${limit}` },
  exclusiveMinimum: { holds: (value, limit) => value > limit, says: (limit) => `must be more than ${limit}` },
  exclusiveMaximum: { holds: (value, limit) => value < limit, says: (limit) => `must be less than ${limit}` },
};
/** All types, each with the limits it can have. Strict mode refuses or ignores them, so they are checked here. */
const LIMITS: Record<string, Record<string, Limit>> = {
  string: {
    minLength: { holds: (value, limit) => characters(value) >= limit, says: (limit) => `must have at least ${limit} characters` },
    maxLength: { holds: (value, limit) => characters(value) <= limit, says: (limit) => `must have at most ${limit} characters` },
    pattern: { holds: (value, limit) => new RegExp(limit, 'u').test(value), says: (limit) => `must match ${limit}` },
  },
  number: NUMBER_LIMITS,
  integer: NUMBER_LIMITS,
  boolean: {},
  null: {},
  array: {
    minItems: { holds: (value, limit) => value.length >= limit, says: (limit) => `must have at least ${limit} items` },
    maxItems: { holds: (value, limit) => value.length <= limit, says: (limit) => `must have at most ${limit} items` },
  },
  object: {},
};
const STRUCTURE: Record<string, string[]> = {
  object: ['properties', 'required', 'additionalProperties'],
  array: ['items'],
  string: ['enum'],
  number: ['enum'],
  integer: ['enum'],
};
/** Say nothing about the value. Taken out and reported like a limit. */
const LABELS = ['$schema', 'title'];

/** Resolve before both reduction and checking so they see exactly the same constraints. */
function expand({ $defs = {}, ...root }: Schema): Schema {
  if (!$defs || typeof $defs !== 'object' || Array.isArray($defs)) throw new Error('#: $defs must be an object');
  const active = new Set<string>();
  const used = new Set<string>();
  let copies = 0;

  function visit(schema: Schema, path: string): Schema {
    if (!schema || typeof schema !== 'object' || Array.isArray(schema)) throw new Error(`${path}: expected a schema object`);
    // A short chain with two uses at each level can otherwise fill memory.
    if (active.size && ++copies > 10_000) throw new Error(`${path}: too many expanded schema nodes`);
    const { $ref, ...local } = schema;
    if (local.properties) {
      local.properties = Object.fromEntries(Object.entries(local.properties).map(([name, part]) =>
        [name, visit(part, `${path}/properties/${name}`)]));
    }
    if (local.items) local.items = visit(local.items, `${path}/items`);
    if (local.anyOf) local.anyOf = local.anyOf.map((form, i) => visit(form, `${path}/anyOf/${i}`));
    if (!Object.hasOwn(schema, '$ref')) return local;
    if (typeof $ref !== 'string' || !/^#\/\$defs\/[A-Za-z0-9_.-]+$/.test($ref)) {
      throw new Error(`${path}: $ref must be local, of the form #/$defs/name`);
    }
    const name = $ref.slice('#/$defs/'.length);
    if (!Object.hasOwn($defs, name)) throw new Error(`${path}: missing definition ${$ref}`);
    if (active.has(name)) throw new Error(`${path}: cyclic reference to ${$ref}`);
    if (active.size >= 128) throw new Error(`${path}: too many nested references`);
    active.add(name);
    used.add(name);
    const part = visit($defs[name], $ref);
    active.delete(name);
    for (const key of Object.keys(local)) {
      if (Object.hasOwn(part, key) && key !== 'description' && !LABELS.includes(key)) {
        throw new Error(`${path}: ${key} also occurs in ${$ref}, cannot overwrite it`);
      }
    }
    return { ...part, ...local };
  }

  const full = visit(root, '#');
  // Refuse broken references even in unused definitions.
  for (const name of Object.keys($defs)) {
    if (!used.has(name)) visit($defs[name], `#/$defs/${name}`);
  }
  return full;
}

/** Fails at once when the schema has a part this file does not know. `check` returns no problems when the arguments are fine. */
export function prepareSchema(schema: Schema): { sent: Schema; removed: Removed[]; check: (args: unknown) => Problem[] } {
  const full = expand(schema);
  if (full.type !== 'object') throw new Error('#: the root must be of type object');
  const removed: Removed[] = [];
  const sent = reduce(full, '#', removed);
  return { sent, removed, check: (args) => check(full, args, 'arguments') };
}

function reduce(schema: Schema, path: string, removed: Removed[]): Schema {
  const { type, nullable } = readType(schema, path);
  const limits = Object.keys(LIMITS[type] ?? {});
  const kept = ['description', ...(type === 'anyOf' ? ['anyOf'] : ['type', ...(STRUCTURE[type] ?? [])])];
  const lost: string[] = [];
  for (const [keyword, value] of Object.entries(schema)) {
    if (kept.includes(keyword)) continue;
    if (!limits.includes(keyword) && !LABELS.includes(keyword)) throw new Error(`${path}: ${keyword} is not known here`);
    removed.push({ path, keyword, value });
    if (!limits.includes(keyword)) continue;
    // An old way of writing, `exclusiveMinimum: true`, would otherwise count as 1.
    const wanted = keyword === 'pattern' ? 'string' : 'number';
    if (typeof value !== wanted) throw new Error(`${path}: ${keyword} must be a ${wanted}`);
    lost.push(`${keyword} ${value}`);
  }
  const words = [schema.description, lost.length > 0 && `Limits: ${lost.join(', ')}.`].filter(Boolean).join(' ');
  const sent: Schema = { ...(words && { description: words }), ...reduceType(type, schema, path, removed) };
  return nullable ? orNull(sent) : sent;
}

function readType(schema: Schema, path: string): { type: string; nullable: boolean } {
  if (schema.anyOf) {
    if (schema.type) throw new Error(`${path}: anyOf and type cannot stand side by side`);
    return { type: 'anyOf', nullable: false };
  }
  const all = [schema.type ?? []].flat();
  const types = all.length > 1 ? all.filter((type) => type !== 'null') : all;
  if (types.length !== 1 || !Object.hasOwn(LIMITS, types[0])) {
    throw new Error(`${path}: type must be one of ${Object.keys(LIMITS).join(', ')}, alone or with null`);
  }
  return { type: types[0], nullable: types.length < all.length };
}

function reduceType(type: string, schema: Schema, path: string, removed: Removed[]): Schema {
  if (type === 'anyOf') return { anyOf: schema.anyOf?.map((form, i) => reduce(form, `${path}/anyOf/${i}`, removed)) };
  if (type === 'object') return reduceObject(schema, path, removed);
  if (type === 'array') {
    if (!schema.items) throw new Error(`${path}: an array needs items`);
    return { type, items: reduce(schema.items, `${path}/items`, removed) };
  }
  if (!schema.enum) return { type };
  if (schema.enum.includes(null) !== acceptsNull(schema)) throw new Error(`${path}: null must stand in both type and enum`);
  return { type, enum: schema.enum.filter((value) => value !== null) };
}

function reduceObject(schema: Schema, path: string, removed: Removed[]): Schema {
  const { properties, required = [] } = schema;
  if (!properties) throw new Error(`${path}: an object needs properties, {} when it has none`);
  if ((schema.additionalProperties ?? false) !== false) {
    throw new Error(`${path}: free keys are not possible, use a list of {key, value}`);
  }
  const missing = required.find((name) => !Object.hasOwn(properties, name));
  if (missing !== undefined) throw new Error(`${path}: required names ${missing}, which is not in properties`);
  const reduced = Object.entries(properties).map(([name, property]) => {
    const sent = reduce(property, `${path}/properties/${name}`, removed);
    return [name, required.includes(name) || acceptsNull(property) ? sent : orNull(sent)];
  });
  return { type: 'object', properties: Object.fromEntries(reduced), required: Object.keys(properties), additionalProperties: false };
}

function acceptsNull(schema: Schema): boolean {
  return [schema.type].flat().includes('null') || (schema.anyOf ?? []).some(acceptsNull);
}

/** The type list is the form all providers document, but only for plain values. */
function orNull(sent: Schema): Schema {
  const plain = ['string', 'number', 'integer', 'boolean'].includes(String(sent.type)) && !sent.enum;
  return plain ? { ...sent, type: [String(sent.type), 'null'] } : { anyOf: [sent, { type: 'null' }] };
}

function check(schema: Schema, value: unknown, path: string): Problem[] {
  if (schema.anyOf) return checkForms(schema.anyOf, value, path);
  if (value === null && acceptsNull(schema)) return [];
  const type = [schema.type ?? []].flat().find((name) => name !== 'null') ?? 'null';
  if (!hasType(type, value)) return [{ path, message: wrongType(type, value) }];
  if (schema.enum && !schema.enum.includes(value as string | number)) {
    return [{ path, message: `must be one of ${JSON.stringify(schema.enum)}` }];
  }
  const problems = Object.entries(schema).flatMap(([keyword, limit]) => {
    const { holds, says } = LIMITS[type][keyword] ?? {};
    return holds && !holds(value, limit) ? [{ path, message: says(limit) }] : [];
  });
  if (type === 'array') {
    problems.push(...(value as unknown[]).flatMap((item, i) => check(schema.items ?? {}, item, `${path}[${i}]`)));
  }
  if (type === 'object') problems.push(...checkObject(schema, value as Record<string, unknown>, path));
  return problems;
}

function checkForms(forms: Schema[], value: unknown, path: string): Problem[] {
  const tried = forms.map((form) => check(form, value, path));
  if (tried.some((problems) => problems.length === 0)) return [];
  const reasons = tried.map((problems) => problems.map((problem) => `${problem.path} ${problem.message}`).join(', '));
  return [{ path, message: `fits none of the allowed forms: ${reasons.join('; or ')}` }];
}

function checkObject(schema: Schema, value: Record<string, unknown>, path: string): Problem[] {
  const { properties = {}, required = [] } = schema;
  const extra = Object.keys(value).filter((name) => !Object.hasOwn(properties, name));
  const problems = extra.map((name) => ({ path: `${path}.${name}`, message: 'is not a known property' }));
  for (const [name, property] of Object.entries(properties)) {
    const given = Object.hasOwn(value, name) ? value[name] : undefined;
    // The sent schema makes every property required, so a model says "left out" with null.
    if (!required.includes(name) && (given === undefined || given === null)) continue;
    if (given === undefined) problems.push({ path: `${path}.${name}`, message: 'is missing' });
    else problems.push(...check(property, given, `${path}.${name}`));
  }
  return problems;
}

function hasType(type: string, value: unknown): boolean {
  if (type === 'array') return Array.isArray(value);
  if (type === 'object') return typeof value === 'object' && value !== null && !Array.isArray(value);
  if (type === 'integer') return Number.isInteger(value);
  return typeof value === type; // null never gets here, see `check`
}

function wrongType(type: string, value: unknown): string {
  if ((type === 'object' || type === 'array') && typeof value === 'string' && holdsJson(type, value)) {
    return `must be of type ${type}, but came as a JSON string. Send the ${type} itself, without quotes around it`;
  }
  return `must be of type ${type}`;
}

function holdsJson(type: string, text: string): boolean {
  try {
    return hasType(type, JSON.parse(text));
  } catch {
    return false;
  }
}
