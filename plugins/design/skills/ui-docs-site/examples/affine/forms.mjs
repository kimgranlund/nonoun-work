// Renders each way to write the button with the repo's own React, Vue, Svelte, kit JSX and A2UI, and compares it with the HTML form.
//   node forms.mjs <affine-ui repo, built> record.json
// Every form makes one custom element, so equal tags, attributes and text are enough: no browser is needed.
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
const repo = resolve(process.argv[2]), from = createRequire(join(repo, 'package.json')), need = (n) => import(pathToFileURL(from.resolve(n)).href);
const { build } = await need('esbuild'), sv5 = await need('svelte/compiler'), compile = sv5.compile ?? sv5.default.compile;
const list = Object.entries(JSON.parse(readFileSync(process.argv[3], 'utf8')).renderings).map(([key, x]) => ({ key, ...x.code }));
// Tag, attributes in any order, and children, with white space at the ends of a text left out.
const norm = (s) => [...s.replace(/<!--[\s\S]*?-->/g, '').matchAll(/<\/?([\w-]+)([^>]*?)\/?>|([^<]+)/g)].map((m) => (m[3] !== undefined ? m[3].trim() : m[0][1] === '/' ? `/${m[1]}` : `${m[1]} ${[...m[2].matchAll(/([\w:-]+)(?:="([^"]*)")?/g)].map((a) => `${a[1]}=${a[2] === 'true' && a[1] === 'disabled' ? '' : a[2] ?? ''}`).sort().join(' ')}`)).filter(Boolean).join('|');
const run = async (contents, loader, opts = {}) => { const out = await build({ stdin: { contents, loader, resolveDir: repo }, bundle: true, write: false, format: 'esm', platform: 'node', logLevel: 'silent', banner: { js: `import { createRequire as __cr } from 'node:module'; const require = __cr(${JSON.stringify(join(repo, 'package.json'))});` }, ...opts }); return import('data:text/javascript;base64,' + Buffer.from(out.outputFiles[0].text).toString('base64')); };
const got = {};
got.react = (await run(`import { renderToStaticMarkup as r } from 'react-dom/server'; const run = () => {}; export default [${list.map((x) => `r(${x.react})`).join(',\n')}];`, 'jsx', { jsx: 'automatic', jsxImportSource: 'react' })).default;
const { createSSRApp } = await need('vue'), { renderToString } = await need('vue/server-renderer');
got.vue = []; for (const x of list) { const app = createSSRApp({ template: x.vue, methods: { run() {} } }); app.config.compilerOptions.isCustomElement = (t) => t.startsWith('ui-'); got.vue.push(await renderToString(app)); }
const sv = list.map((x, i) => compile(`<!-- svelte-ignore a11y_no_static_element_interactions, a11y_click_events_have_key_events --><script>const run = () => {};</script>${x.svelte}`, { generate: 'server', name: `W${i}` }).js.code);
got.svelte = []; for (const c of sv) got.svelte.push((await run(`import { render } from 'svelte/server'; import C from 'virtual'; export default render(C).body;`, 'js', { plugins: [{ name: 'v', setup(b) { b.onResolve({ filter: /^virtual$/ }, () => ({ path: 'v', namespace: 'v' })); b.onLoad({ filter: /.*/, namespace: 'v' }, () => ({ contents: c, loader: 'js', resolveDir: repo })); } }] })).default);
// The kit's JSX makes a description; it is read here as { type, props } with no browser.
const tree = (d) => (d == null || d === false ? '' : Array.isArray(d) ? d.map(tree).join('') : typeof d !== 'object' ? String(d) : (() => { const { children, ...p } = d.props ?? {}; const a = Object.entries(p).filter(([k, v]) => !k.startsWith('on:') && v !== false).map(([k, v]) => ` ${k}="${v === true ? '' : v}"`).join(''); return `<${d.type}${a}>${tree(d.children ?? children)}</${d.type}>`; })());
got.jsx = (await run(`import { jsx as j, jsxs as js } from ${JSON.stringify(join(repo, 'dist/packages/kit/jsx-runtime.js'))}; const run = () => {}; const E = (t, p, ...c) => ({ type: t, props: p ?? {}, children: c }); export default [${list.map((x) => x.jsx).join(',\n')}];`, 'jsx', { jsx: 'transform', jsxFactory: 'E', jsxFragment: 'null' })).default.map(tree);
const { createA2ui } = await import(pathToFileURL(join(repo, 'dist/packages/kit/core/a2ui.js')).href), a2 = createA2ui(JSON.parse(readFileSync(join(repo, 'dist/packages/catalog/a2ui.json'), 'utf8')));
got.a2ui = list.map((x) => { if (!x.a2ui) return null; const nodes = JSON.parse(x.a2ui); return a2.toMarkup(nodes[0], nodes).markup; });
const count = {}, bad = [];
for (const [way, out] of Object.entries(got)) out.forEach((o, i) => { if (o === null) return; count[way] = (count[way] ?? 0) + 1; if (norm(o) !== norm(list[i].html)) bad.push(`${way} ${list[i].key}: ${norm(o)}  is not  ${norm(list[i].html)}`); });
console.log(Object.entries(count).map(([way, n]) => `${way}: ${n} compared with the HTML`).join('\n')); console.log(bad.length ? bad.map((x) => `differs  ${x}`).join('\n') : 'no difference'); process.exit(bad.length ? 1 : 0);
