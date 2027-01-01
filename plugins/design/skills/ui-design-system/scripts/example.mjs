import './node-version.mjs';
// Prints the bundled inventory. --shared-label adds a second product area where two controls both say Undo.
// Project adapter. The fixture owns its actual names, action, eligibility and token IDs.
import { readFileSync } from 'node:fs';
const data = JSON.parse(readFileSync(new URL('../assets/example/system.json', import.meta.url)));
const byId = new Map(data.records.map((r) => [r.id, r]));
const button = byId.get('component.repair');
const action = byId.get(button.links.find((l) => l.rel === 'invokes').to);
const tokens = button.links.filter((l) => l.rel === 'uses').map((l) => l.to);
const shared = {
  owner: button.owner,
  surface: button.surface,
  delivery: button.delivery,
  status: button.design === 'approved' ? 'documented' : button.design,
  design: button.design,
  example: button.example,
};
const components = [
  {
    ...shared,
    id: 'repair',
    type: 'button',
    name: button.name,
    labels: [byId.get('term.repair').name],
    purpose: action.outcome,
    sources: [button.source, action.source, data.tokens, 'system.json'],
    tokens,
    states: button.states,
    anatomy: ['Text label', 'Button face', 'Keyboard focus outline'],
    keyboard: 'Tab to the enabled button. Activate with Enter or Space.',
    interaction: 'Show an underline on supported hover. Keep a visible outline on keyboard focus.',
    accessibility: 'Use a native button and announce the result in the status region.',
    recovery: action.recovery,
  },
  {
    ...shared,
    id: 'selection',
    name: 'Editable item',
    labels: ['Select editable item'],
    type: 'checkbox',
    purpose: 'Provide a valid selection for Repair.',
    sources: [button.example],
    states: ['unchecked', 'checked'],
    keyboard: 'Press Space to toggle.',
  },
  {
    ...shared,
    id: 'result',
    name: 'Repair result',
    type: 'status',
    purpose: 'Report eligibility or completion.',
    sources: [button.example],
    updates: 'Use a status region and keep keyboard focus on the triggering control.',
  },
  {
    ...shared,
    id: 'repair-selection',
    name: action.name,
    type: 'form',
    aliases: byId.get('term.repair').aliases,
    labels: ['Restore item', 'Try again'],
    purpose: action.outcome,
    sources: [button.example, 'system.json'],
    children: ['selection', 'repair', 'result'],
    preconditions: action.requires,
    recovery: action.recovery,
    composition: 'Selection enables the command. The result describes the latest change.',
  },
];
if (process.argv.includes('--shared-label')) {
  const local = { ...shared, surface: 'editor', example: 'undo.html', sources: ['undo.html'] };
  const undo = { ...local, type: 'button', labels: ['Undo'] };
  components.push(
    {
      ...local,
      id: 'editor-toolbar',
      name: 'Editor toolbar',
      type: 'toolbar',
      purpose: 'Group the commands that act on the whole document.',
      example: 'undo.html#toolbar',
      children: ['undo-edit'],
    },
    {
      ...local,
      id: 'result-card',
      name: 'Result card',
      type: 'card',
      purpose: 'Report one repair and offer its recovery.',
      example: 'undo.html#result-card',
      children: ['undo-repair'],
    },
    { ...undo, id: 'undo-edit', name: 'Undo last edit', purpose: 'Reverse the latest document edit.' },
    { ...undo, id: 'undo-repair', name: 'Undo one repair', purpose: 'Reverse the repair on this card.' },
  );
}
console.log(
  JSON.stringify({ schemaVersion: 1, project: data.product, revision: data.revision, components }, null, 2),
);
