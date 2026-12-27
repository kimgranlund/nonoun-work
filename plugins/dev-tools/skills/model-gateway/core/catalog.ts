// Which model does which job, as data. The code asks for a role such as `main` and never names a model or a provider.

import { GatewayError } from './errors.ts';

export type Value = string | number | boolean;
export type Settings = Record<string, Value>;
/** The values a setting can have: a list, or a range of numbers. */
export type Allowed = readonly Value[] | { min: number; max: number };

export type ModelEntry = {
  /** Which wire format it speaks. */
  adapter: string;
  address: string;
  /** Name of the environment variable that holds the key, never the key. Leave it out for a server without one. */
  keyVar?: string;
  abilities: Record<string, Allowed>;
  /** Abilities that depend on each other: when all of `when` holds, all of `needs` must hold too. */
  rules?: readonly { when: Record<string, Allowed>; needs: Record<string, Allowed> }[];
};

export type Catalog = {
  models: Record<string, ModelEntry>;
  /** `models` in the order to try them. Each one must be able to do all of `settings`. */
  roles: Record<string, { models: readonly string[]; settings?: Settings }>;
};

export type Model = ModelEntry & { id: string };
export type Role = { models: Model[]; settings: Settings };

const FIELDS = ['adapter', 'address', 'keyVar', 'abilities', 'rules'];

/** Call it at start with every role the code uses. It fails with all problems at once. */
export function openCatalog<Name extends string>(catalog: Catalog, roleNames: readonly Name[]): Record<Name, Role> {
  const problems = Object.entries(catalog.models).flatMap(([id, entry]) => entryProblems(id, entry));
  const names = new Set([...Object.keys(catalog.roles), ...roleNames]);
  const roles = [...names].map((name) => {
    const { models: ids = [], settings = {} } = own(catalog.roles, name) ?? {};
    if (ids.length === 0) problems.push(`role ${name} has no model`);
    const models = ids.flatMap((id) => {
      const entry = own(catalog.models, id);
      if (!entry) problems.push(`role ${name} names the unknown model ${id}`);
      return entry ? [{ ...entry, id }] : [];
    });
    for (const model of models) problems.push(...settingProblems(model, settings).map((problem) => `role ${name}: ${problem}`));
    return [name, { models, settings }];
  });
  if (problems.length > 0) throw new Error(`model catalog:\n${problems.join('\n')}`);
  return Object.fromEntries(roles);
}

/** Also for settings that a single call adds to those of its role. */
export function checkSettings(model: Model, settings: Settings): void {
  const problems = settingProblems(model, settings);
  if (problems.length > 0) throw new GatewayError('unsupported_setting', problems.join('\n'));
}

/** Reads the key of this model and no other. `env` is `process.env` in Node. */
export function keyFor(model: Model, env: Record<string, string | undefined>): string | undefined {
  if (model.keyVar === undefined) return undefined;
  const key = env[model.keyVar];
  if (!key) throw new GatewayError('auth', `${model.id} needs a key in ${model.keyVar}`);
  return key;
}

function entryProblems(id: string, entry: ModelEntry): string[] {
  const problems = Object.keys(entry)
    .filter((field) => !FIELDS.includes(field))
    .map((field) => `model ${id} has the unknown field ${field}`);
  // The value stays out of the message: it may be a key.
  if (entry.keyVar !== undefined && !/^[A-Z][A-Z0-9_]*$/.test(entry.keyVar)) {
    problems.push(`model ${id}: keyVar must be the name of a variable, such as MY_PROVIDER_KEY, and never the key`);
  }
  const named = (entry.rules ?? []).flatMap((rule) => [...Object.keys(rule.when), ...Object.keys(rule.needs)]);
  const unknown = named.filter((name) => !own(entry.abilities, name));
  return [...problems, ...unknown.map((name) => `model ${id}: a rule names ${name}, which is not in abilities`)];
}

function settingProblems(model: Model, settings: Settings): string[] {
  const problems = Object.entries(settings).flatMap(([name, value]) => {
    const allowed = own(model.abilities, name);
    if (!allowed) return [`${model.id} has no setting ${name}`];
    return fits(allowed, value) ? [] : [`${model.id} does not take ${name} ${value}, only ${JSON.stringify(allowed)}`];
  });
  const holds = ([name, allowed]: [string, Allowed]) => fits(allowed, own(settings, name));
  for (const { when, needs } of model.rules ?? []) {
    if (!Object.entries(when).every(holds) || Object.entries(needs).every(holds)) continue;
    problems.push(`${model.id} takes ${JSON.stringify(when)} only together with ${JSON.stringify(needs)}`);
  }
  return problems;
}

function fits(allowed: Allowed, value: Value | undefined): boolean {
  if ('min' in allowed) return typeof value === 'number' && value >= allowed.min && value <= allowed.max;
  return value !== undefined && allowed.includes(value);
}

/** Without what every object inherits, so that a model called `constructor` stays unknown. */
function own<T>(table: Record<string, T>, name: string): T | undefined {
  return Object.hasOwn(table, name) ? table[name] : undefined;
}
