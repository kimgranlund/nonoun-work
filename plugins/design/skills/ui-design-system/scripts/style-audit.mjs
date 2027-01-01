import './node-version.mjs';
// Read-only inventory. The order is traversal order, never a claim about the winning rule.
import { readFileSync, realpathSync } from 'node:fs';
import { dirname, relative, resolve, sep } from 'node:path';
import { pathToFileURL } from 'node:url';
// Resolve npm packages only after the Node version check.
const { default: Ajv } = await import('ajv');
const { default: postcss } = await import('postcss');
const { default: nesting } = await import('postcss-nesting');
const { default: parse } = await import('postcss-selector-parser');
const { default: values } = await import('postcss-value-parser');
const { selectorSpecificity, compare } = await import('@csstools/selector-specificity');

const flag = { type: 'boolean' };
const name = { type: 'string', minLength: 1 };
const names = { type: 'array', items: name, uniqueItems: true };
const count = { type: 'integer', minimum: 0 };
const valid = new Ajv().compile({
  type: 'object',
  additionalProperties: false,
  properties: {
    layered: flag,
    noImportant: flag,
    noIds: flag,
    scope: flag,
    order: names,
    contexts: names,
    max: {
      type: 'object',
      required: ['a', 'b', 'c'],
      additionalProperties: false,
      properties: { a: count, b: count, c: count },
    },
    owners: {
      type: 'object',
      minProperties: 1,
      additionalProperties: {
        type: 'object',
        required: ['owner', 'layers'],
        additionalProperties: false,
        properties: { owner: name, layers: { ...names, items: { type: 'string' } } },
      },
    },
  },
});

// These at-rules may hold declarations directly inside @scope. They style the scope root.
const grouping = ['scope', 'layer', 'media', 'supports', 'container', 'starting-style'];
const scopeRoot = parse().astSync(':where(:scope)').nodes;

// An & outside any style rule stands for the scope root and adds no specificity. Nesting would write :scope, which does.
function unnest(sheet) {
  sheet.walkRules(/&/, (rule) => {
    for (let up = rule.parent; up; up = up.parent) if (up.type === 'rule') return;
    rule.selector = parse((root) => root.walkNesting((n) => void n.replaceWith(scopeRoot[0].first.clone()))).processSync(
      rule.selector,
    );
  });
}

function describe(nodes) {
  return nodes
    .filter((n) => n.type === 'decl')
    .map((n) => {
      const tokens = new Set();
      values(n.value).walk((v) => {
        if (v.type === 'function' && v.value.toLowerCase() === 'var')
          tokens.add(v.nodes.find((x) => x.type === 'word')?.value);
      });
      return {
        line: n.source.start.line,
        property: n.prop,
        value: n.value,
        important: !!n.important,
        tokens: [...tokens],
      };
    });
}

function imported(params) {
  const nodes = values(params).nodes.filter((n) => !['space', 'comment'].includes(n.type));
  const first = nodes.shift();
  const file =
    first?.type === 'string'
      ? first.value
      : first?.value?.toLowerCase() === 'url' && first.nodes?.length === 1
        ? first.nodes[0].value
        : null;
  if (!file || /[:?#\\%]|^\//.test(file)) throw Error('Expected local relative import: ' + params);
  const layer = nodes[0]?.value?.toLowerCase() === 'layer' ? nodes.shift() : null;
  return {
    file,
    layer: layer && (layer.nodes ? values.stringify(layer.nodes) : ''),
    condition: nodes.map((n) => values.stringify(n)).join(' '),
  };
}

export function audit(root, entry, policy = {}) {
  if (!valid(policy)) throw Error('Invalid CSS policy: ' + JSON.stringify(valid.errors));
  root = realpathSync(root);
  const layers = new Set(),
    imports = [],
    rules = [],
    findings = [];
  let anonymous = 0,
    files = 0;
  const problem = (code, at) => {
    findings.push({ code, ...at });
    return false;
  };
  function qualify(parent, name) {
    const parts = (name || '<anonymous-' + ++anonymous + '>').split('.');
    for (const part of parts) {
      parent = parent ? parent + '.' + part : part;
      layers.add(parent);
    }
    return parent;
  }
  function load(path, stack, layer, conditions) {
    const absolute = realpathSync(path);
    const file = relative(root, absolute);
    if (file === '..' || file.startsWith('..' + sep) || !file.endsWith('.css'))
      throw Error('Outside CSS root: ' + file);
    if (stack.includes(file)) throw Error('Import cycle: ' + [...stack, file].join(' -> '));
    if (++files > 2048) throw Error('Import expansion limit');
    const css = postcss([unnest, nesting()]).process(readFileSync(absolute, 'utf8'), { from: absolute, map: false }).root;
    function record(selectors, declarations, at, current, context) {
      for (const item of selectors) {
        const selector = item.toString().trim(),
          score = selectorSpecificity(item);
        const owner = Object.hasOwn(policy.owners ?? {}, file) ? policy.owners[file] : null;
        const where = { ...at, selector, layer: current, context, owner: owner?.owner ?? null };
        if (policy.owners && !owner?.layers.includes(current)) problem('ownership', where);
        // A descendant under an environment attribute is a candidate for a nested host test.
        if (policy.contexts)
          item.walkAttributes((attr) => {
            if (
              policy.contexts.includes(attr.attribute) &&
              item.nodes.some(
                (n) => n.type === 'combinator' && n.sourceIndex > attr.sourceIndex && [' ', '>'].includes(n.value),
              )
            )
              return problem('context-descendant', where);
          });
        rules.push({ ...where, specificity: [score.a, score.b, score.c], declarations });
        if (policy.layered && !current) problem('unlayered', where);
        if (policy.max && compare(score, policy.max) > 0) problem('specificity', where);
        if (policy.noImportant && declarations.some((d) => d.important)) problem('important', where);
        if (policy.noIds) item.walkIds(() => problem('id', where));
        if (policy.scope && !context.some((c) => c.startsWith('@scope '))) problem('unscoped', where);
      }
    }
    function visit(parent, current, context) {
      let mayImport = parent === css,
        hasImport = false,
        loose = [];
      const scoped =
        grouping.includes(parent.name?.toLowerCase()) && context.some((c) => c.startsWith('@scope '));
      const flush = () => {
        if (loose.length)
          record(scopeRoot, describe(loose), { file, line: loose[0].source.start.line }, current, context);
        loose = [];
      };
      for (const node of parent.nodes) {
        if (node.type === 'comment') continue;
        if (node.type === 'decl') {
          if (scoped) loose.push(node);
          continue;
        }
        flush();
        const at = { file, line: node.source.start.line };
        if (node.type === 'atrule') {
          const name = node.name.toLowerCase();
          if (name === 'charset') continue;
          if (name === 'import') {
            if (!mayImport) throw Error('Late or nested @import in ' + file);
            hasImport = true;
            const dep = imported(node.params);
            const inherited = dep.layer === null ? current : qualify(current, dep.layer);
            imports.push({ ...at, target: dep.file, layer: inherited, condition: dep.condition });
            load(
              resolve(dirname(absolute), dep.file),
              [...stack, file],
              inherited,
              dep.condition ? [...context, '@import ' + dep.condition] : context,
            );
            continue;
          }
          if (name === 'layer' && !node.nodes) {
            for (const n of postcss.list.comma(node.params)) qualify(current, n);
            // A layer statement may come before the first import. After one, it ends the imports.
            if (hasImport) mayImport = false;
            continue;
          }
          mayImport = false;
          if (!node.nodes || name.endsWith('keyframes')) continue;
          if (name === 'layer') visit(node, qualify(current, node.params), context);
          else visit(node, current, [...context, '@' + name + ' ' + node.params]);
          continue;
        }
        mayImport = false;
        if (node.nodes.some((n) => !['decl', 'comment'].includes(n.type)))
          throw Error('Flatten nested style rules before auditing ' + file + ':' + at.line);
        record(parse().astSync(node.selector).nodes, describe(node.nodes), at, current, context);
      }
      flush();
    }
    visit(css, layer, conditions);
  }
  load(resolve(root, entry), [], '', []);
  if (policy.order && JSON.stringify([...layers]) !== JSON.stringify(policy.order))
    problem('layer-order', { expected: policy.order, observed: [...layers] });
  return { entry, layers: [...layers], imports, rules, findings };
}

if (process.argv[1] && pathToFileURL(realpathSync(process.argv[1])).href === import.meta.url) {
  const [root, entry, config, ...extra] = process.argv.slice(2);
  try {
    if (!entry || extra.length)
      throw Error('Usage: node scripts/style-audit.mjs <root> <entry.css> [policy.json]');
    const result = audit(root, entry, config ? JSON.parse(readFileSync(config, 'utf8')) : {});
    console.log(JSON.stringify(result, null, 2));
    if (result.findings.length) process.exitCode = 1;
  } catch (error) {
    console.error('Incomplete inventory: ' + error.message);
    process.exitCode = 2;
  }
}
