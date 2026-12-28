// Strict starter profile. Extend the adapter for other token types or formats.
const Color = require('colorjs.io').default;
const postcss = require('postcss');
const parse = require('postcss-value-parser');
function rule(ok, code, path, message) {
  if (!ok) throw new Error(code + ' ' + path + ' — ' + message);
}
const cssName = (id) => '--' + id.replaceAll('.', '-');
const alias = (value) => typeof value === 'string' && /^\{([^{}]+)\}$/.exec(value)?.[1];
function compile(data, pairs, css) {
  const tokens = new Map(),
    names = new Map(),
    done = new Map(),
    active = new Set();
  const mapped = [],
    ratios = [];
  function visit(node, path) {
    rule(
      node && typeof node === 'object' && !Array.isArray(node),
      'TOK001',
      path,
      'expected a group or token',
    );
    if (Object.hasOwn(node, '$value')) {
      rule(
        ['color', 'dimension'].includes(node.$type),
        'TOK002',
        path,
        'declare a supported type on each leaf',
      );
      rule(
        Object.keys(node).every((k) => ['$type', '$value', '$description'].includes(k)),
        'TOK002',
        path,
        'unexpected leaf property',
      );
      rule(!names.has(cssName(path)), 'TOK003', path, 'CSS name collides with ' + names.get(cssName(path)));
      tokens.set(path, node);
      names.set(cssName(path), path);
      return;
    }
    for (const [key, val] of Object.entries(node)) {
      if (key === '$description') continue;
      rule(
        path
          ? /^(?:[a-z][a-z0-9]*(?:-[a-z0-9]+)*|[0-9]+)$/.test(key)
          : ['ref', 'semantic', 'component'].includes(key),
        'TOK004',
        path + '.' + key,
        'use a lowercase path segment, a numeric step or an allowed tier',
      );
      visit(val, path ? path + '.' + key : key);
    }
  }
  visit(data, '');
  function resolve(id) {
    if (done.has(id)) return done.get(id);
    rule(!active.has(id), 'TOK005', [...active, id].join(' -> '), 'alias cycle');
    const token = tokens.get(id);
    rule(token, 'TOK006', id, 'unknown token from ' + [...active].at(-1));
    active.add(id);
    const v = token.$value,
      ref = alias(v),
      tier = id.split('.')[0];
    let result;
    if (ref) {
      result = resolve(ref);
      rule(tokens.get(ref).$type === token.$type, 'TOK007', id, 'type mismatch with ' + ref);
      rule(
        { semantic: 'ref', component: 'semantic' }[tier] === ref.split('.')[0],
        'TOK008',
        id,
        'use the tier directly below this one',
      );
    } else {
      rule(tier === 'ref', 'TOK008', id, 'use an alias for this tier');
      if (token.$type === 'dimension') {
        rule(
          Number.isFinite(v?.value) && ['px', 'rem'].includes(v.unit),
          'TOK009',
          id,
          'expected a dimension in px or rem',
        );
        result = { css: v.value + v.unit };
      } else {
        const space = v?.colorSpace,
          c = v?.components,
          alpha = v?.alpha ?? 1;
        rule(
          ['srgb', 'oklch'].includes(space) &&
            Array.isArray(c) &&
            c.length === 3 &&
            c.every(Number.isFinite) &&
            Number.isFinite(alpha) &&
            alpha >= 0 &&
            alpha <= 1 &&
            v.alpha !== null &&
            !Object.hasOwn(v, 'hex'),
          'CLR001',
          id,
          'keep three numeric sRGB or OKLCH channels and optional numeric alpha in the source',
        );
        const unit = (n) => n >= 0 && n <= 1;
        rule(
          space === 'srgb' ? c.every(unit) : unit(c[0]) && c[1] >= 0 && c[2] >= 0 && c[2] < 360,
          'CLR002',
          id,
          'check channel ranges, chroma and hue in degrees',
        );
        const original = new Color(space, [...c], alpha);
        const target = original.to('srgb').toGamut({ method: 'css' });
        if (!original.inGamut('srgb', { epsilon: 0 }))
          mapped.push({ id, deltaEOK: original.deltaEOK(target) });
        // The last digits of a converted channel differ between Node versions, so only the written value is rounded.
        const channels = target.coords.map((n) => Number(n.toFixed(10)));
        result = { target, css: 'color(srgb ' + channels.join(' ') + ' / ' + alpha + ')' };
      }
    }
    active.delete(id);
    done.set(id, result);
    return result;
  }
  const ids = [...tokens.keys()].sort();
  for (const id of ids) resolve(id);
  for (const { fg, bg, minimum } of pairs) {
    const a = resolve(fg).target,
      b = resolve(bg).target;
    rule(
      a?.alpha === 1 && b?.alpha === 1,
      'CLR003',
      fg + ' / ' + bg,
      'contrast fixture needs two opaque colours, otherwise composite and test separately',
    );
    const ratio = a.contrastWCAG21(b);
    rule(ratio >= minimum, 'CLR004', fg + ' / ' + bg, 'ratio ' + ratio + ' below ' + minimum);
    ratios.push({ fg, bg, ratio });
  }
  for (const parent of ['ref.space', 'ref.color.neutral']) {
    const steps = ids
      .filter((k) => k.startsWith(parent + '.') && /^\d+$/.test(k.split('.').at(-1)))
      .sort((a, b) => Number(a.split('.').at(-1)) - Number(b.split('.').at(-1)));
    for (let i = 1; i < steps.length; i++) {
      const a = tokens.get(steps[i - 1]).$value,
        b = tokens.get(steps[i]).$value;
      const ok =
        parent === 'ref.space'
          ? a.unit === b.unit && a.value < b.value
          : resolve(steps[i - 1]).target.to('oklab').coords[0] >
            resolve(steps[i]).target.to('oklab').coords[0];
      rule(ok, 'TOK010', steps[i], 'check numeric step order against ' + steps[i - 1]);
    }
  }
  postcss.parse(css).walkDecls((decl) => {
    const loc = 'styles:' + decl.source.start.line;
    rule(!names.has(decl.prop), 'CSS001', loc, 'do not override a generated token');
    const ast = parse(decl.value);
    ast.walk((node) => {
      if (node.type === 'function' && node.value === 'var') {
        const key = node.nodes[0]?.value;
        const id = names.get(key);
        rule(
          id && !id.startsWith('ref.'),
          'CSS002',
          loc,
          'use a known role or component binding instead of ' + key,
        );
      }
      if (node.type === 'word') rule(!node.value.startsWith('#'), 'CSS003', loc, 'use a colour role');
      if (node.type === 'function')
        rule(
          !/^(?:rgba?|hsla?|hwb|oklch|oklab|lab|lch|color)$/i.test(node.value),
          'CSS003',
          loc,
          'use a colour role',
        );
    });
    if (/^(?:color|background|.+-color)$/.test(decl.prop)) {
      const value = decl.value;
      const name = /^var\((--[a-z0-9-]+)\)$/.exec(value)?.[1];
      rule(
        ['inherit', 'currentColor', 'transparent'].includes(value) ||
          tokens.get(names.get(name))?.$type === 'color',
        'CSS004',
        loc,
        'expected a single colour token',
      );
    }
  });
  const output = ids.map((id) => {
    const ref = alias(tokens.get(id).$value);
    return '  ' + cssName(id) + ': ' + (ref ? 'var(' + cssName(ref) + ')' : resolve(id).css) + ';';
  });
  function trace(id) {
    const chain = [];
    for (let next = id; next; next = alias(tokens.get(next).$value)) chain.push(next);
    const master = tokens.get(chain.at(-1));
    return {
      chain,
      type: master.$type,
      value: master.$value,
      cssName: cssName(id),
      resolvedCSS: resolve(id).css,
    };
  }
  return { ids, ratios, mapped, trace, output: ':root {\n' + output.join('\n') + '\n}\n' };
}
module.exports = { compile, rule };
