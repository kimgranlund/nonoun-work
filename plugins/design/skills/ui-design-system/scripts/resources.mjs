// Project the existing inventory into context:agent-contracts resource-catalog v1.
// Refer to the full sheets by digest. A depicted control is never a callable tool.
import { createHash } from 'node:crypto';

// Enforce the reader's limits before the generator creates the destination.
function checkText(value, field) {
  if (value !== undefined && Array.from(value).length > 512) throw Error(field + ' exceeds 512 characters');
}
function checkId(id) {
  if (id.length > 80 || !/^[a-z][a-z0-9]*(?:[.-][a-z0-9]+)*$/.test(id))
    throw Error('Invalid resource ID (80 characters maximum): ' + id);
}
export function resources(manifest, pages, taxonomy, files) {
  const reference = (file) => ({ file, sha256: createHash('sha256').update(files[file]).digest('hex') });
  const categories = [];
  for (const [family, group] of Object.entries(taxonomy.families)) {
    const parent = 'family.' + family;
    categories.push({ id: parent, label: group.intent });
    for (const [type, definition] of Object.entries(group.types)) {
      categories.push({ id: 'type.' + type, label: definition.intent, parent });
    }
  }
  checkText(manifest.revision, 'revision');
  for (const { id, label } of categories) {
    checkId(id);
    checkText(label, id);
  }
  const terms = [],
    records = [];
  for (const page of pages) {
    const { id, name, aliases, type, owner, purpose, status, design, surface, delivery, children, usedBy } =
      page;
    checkId(id);
    for (const key of ['name', 'owner', 'purpose', 'design', 'delivery', 'surface'])
      checkText(page[key], id + '.' + key);
    for (const alias of aliases) checkText(alias, id + '.aliases');
    terms.push({ id, label: name, aliases, retired: [] });
    records.push({
      format: 1,
      id,
      kind: 'resource',
      category: 'type.' + type,
      owner,
      purpose,
      status: status === 'deprecated' ? 'deprecated' : 'active',
      reference: { ...reference(manifest.registry[id].record), stage: status, design, surface, delivery },
      links: [
        ...children.map((to) => ({ rel: 'composes', to })),
        ...usedBy.map((to) => ({ rel: 'used-by', to })),
      ],
    });
  }
  return {
    format: 1,
    profile: 'resource-catalog',
    model: {
      format: 1,
      revision: manifest.revision,
      categories,
      relations: [
        {
          id: 'composes',
          from: 'resource',
          to: 'resource',
          meaning: 'Includes this child in the declared UI composition.',
        },
        {
          id: 'used-by',
          from: 'resource',
          to: 'resource',
          meaning: 'A parent in the guide includes this component.',
        },
      ],
    },
    lexicon: { format: 1, locale: 'en', terms },
    records,
    evidence: ['manifest.json', manifest.coverage, manifest.sources].map(reference),
  };
}
