// A component is described in two files: <id>.manifest.json, its contract and paint, and the parts record it names,
// <id>.parts.json, its structure in the format of ui-anatomy. This puts the two together for the scripts that need both.
// It imports nothing, so a page can load it too.

const names = (/** @type {string | null | undefined} */ list) => (list ?? '').split(' ').filter(Boolean);
const drop = (/** @type {Record<string, any>} */ object) => Object.fromEntries(Object.entries(object).filter(([, value]) => value !== undefined));

/** Whether a manifest is written to schema 1, which held the structure itself. @param {any} manifest */
export const holdsStructure = (manifest) => manifest.schema === 1;

/** A part as the manifest names it, with what its record says. @param {any} painted @param {any} part @param {string} name */
function partOf(painted, part, name) {
  const { roleBy, ...rest } = painted, drawn = part.element.startsWith('::');
  if (name === 'root') return { kind: 'root', ...rest };
  if (drawn) return { kind: 'pseudo', pseudo: part.element, ...rest };
  if (part.owner === 'page') return { kind: 'author', ...rest };
  // The attributes the component creates the part with. A role that roleBy tells apart is not among them.
  const attrs = { ...(part.role && !roleBy ? { role: part.role } : {}), ...Object.fromEntries(Object.entries(part.attrs ?? {}).map(([key, { value }]) => [key, value ?? ''])) };
  return { kind: 'element', ...drop({ tag: part.element, at: part.at, lazy: part.lazy || undefined, attrs: Object.keys(attrs).length ? attrs : undefined, when: part.when }), ...rest };
}

/**
 * The manifest with the structure of its record: role, focus, tabindex, formAssociated, states, the native element of a
 * style-only recipe, and per part its kind, tag, place and attributes. A manifest of schema 1 is that already.
 * @param {any} manifest @param {any} record @returns {any}
 */
export function whole(manifest, record) {
  if (holdsStructure(manifest)) return manifest;
  const { record: _file, interaction, parts, ...rest } = manifest, root = record.parts.root, tabindex = root.attrs?.tabindex?.value;
  return {
    ...rest,
    role: parts.root.roleBy ? null : root.role,
    // A root that takes focus has a tabindex of its own, or is native; else a list gives it one.
    focus: !names(record.focus).includes('root') ? 'none' : tabindex !== undefined || manifest.kind === 'recipe' ? 'own' : 'roving',
    tabindex: tabindex === undefined ? null : Number(tabindex),
    formAssociated: names(record.form).includes('root'),
    states: [...interaction, ...Object.keys(record.states ?? {})],
    ...(manifest.kind === 'recipe' ? { element: root.element } : {}),
    parts: Object.fromEntries(Object.entries(parts).map(([name, painted]) => [name, partOf(painted, record.parts[name], name)])),
  };
}
