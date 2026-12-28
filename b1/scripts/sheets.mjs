const escape = (value) =>
  String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
const link = (href, caption) => `<a href="${escape(href)}">${escape(caption)}</a>`;
const list = (items) => '<ul>' + items.map((item) => `<li>${item}</li>`).join('') + '</ul>';
const show = (value) => (Array.isArray(value) ? list(value.map(escape)) : escape(value));
const row = (label, body) => `<div><dt>${escape(label)}</dt><dd>${body}</dd></div>`;
const section = (title, body) => (body ? `<h2>${title}</h2><dl>${body}</dl>` : '');
// The text of every [data-term] is what search.js matches. Keep each one visible.
const term = (value) => `<span data-term>${escape(value)}</span>`;
export function render(manifest, pages, coverage, asset, exampleUrl, sourceUrl) {
  const { registry, project, revision } = manifest;
  const template = asset('templates/page.html');
  function frame(title, body) {
    const values = {
      title: escape(title + ' · ' + project),
      project: escape(project),
      revision: escape(revision),
      body,
    };
    return template.replace(/\{\{(\w+)\}\}/g, (_, key) => values[key]);
  }
  const files = {
    'sheet.css': asset('templates/sheet.css'),
    'search.js': asset('templates/search.js'),
  };
  const families = [...new Set(pages.map((p) => p.family))].sort();
  const comparison = coverage.comparison;
  const summary = comparison
    ? `${comparison.onlyDiscovered.length} only in discovery · ${comparison.onlyDeclared.length} only declared`
    : 'No independent inventory supplied';
  // Where a control appears. Two controls with one visible label are told apart by this line.
  function place(p) {
    const inside = p.usedBy.map((id) => registry[id].name).join(', ');
    return [inside && 'In ' + inside, p.surface && 'Host ' + p.surface].filter(Boolean).join(' · ');
  }
  function entry(p) {
    const context = place(p);
    const id = escape('place-' + p.id);
    const words = [
      'ID ' + term(p.id),
      p.labels.length && 'Shown as ' + p.labels.map(term).join(', '),
      p.aliases.length && 'Also called ' + p.aliases.map(term).join(', '),
    ].filter(Boolean);
    return `<div class="row"><a href="${escape(registry[p.id].sheet)}" data-term${context ? ` aria-describedby="${id}"` : ''}>${escape(p.name)}</a><small>${escape(p.type)}</small><small>${escape(p.status)}</small>${
      context ? `<p id="${id}">${escape(context)}</p>` : ''
    }<p>${words.join(' · ')}</p></div>`;
  }
  const index = `<h1>Component sheets</h1><p class="lead">${pages.length} components across ${families.length} families</p>
 <p>${summary}. ${link('coverage.json', 'Review gaps')} · ${link('manifest.json', 'Manifest')} · ${link(manifest.contracts, 'Agent contracts')}</p>
 <form id="search" role="search" hidden><label for="query">Find by name, ID, alias or visible label</label><input id="query" type="search"><button type="button" hidden>Clear search</button></form>
 <p id="search-status" role="status"></p>
 <nav aria-label="Families">${families.map((f) => link('#' + f, f)).join('')}</nav>`;
  files['index.html'] = frame(
    'Component sheets',
    index +
      families
        .map(
          (f) =>
            `<section><h2 id="${escape(f)}">${escape(f)}</h2>${pages
              .filter((p) => p.family === f)
              .map(entry)
              .join('')}</section>`,
        )
        .join('') +
      '<script src="search.js"></script>',
  );
  const related = (ids) => ids.map((id) => link(registry[id].sheet, registry[id].name)).join(' · ');
  for (const p of pages) {
    const file = registry[p.id];
    const lead = `<p class="meta">${escape([p.family, p.type, p.status, p.design && p.design !== p.status ? 'design ' + p.design : '', p.delivery, p.surface].filter(Boolean).join(' / '))}</p>
   <h1>${escape(p.name)}</h1><p class="lead">${escape(p.purpose)}</p>`;
    const demo = p.example
      ? `<p>Example · ${exampleUrl ? link(exampleUrl(p.example), p.example) : `<code>${escape(p.example)}</code>`}</p>`
      : '';
    const details = Object.entries(p.details)
      .map(([key, value]) => row(key, show(value)))
      .join('');
    const prompts = Object.values(p.questions);
    const gaps = prompts.length
      ? `<details open><summary>Open questions (${prompts.length})</summary>${list(prompts.map(escape))}</details>`
      : '';
    const trace =
      row('Owner', escape(p.owner)) +
      row('Sources', sourceUrl ? list(p.sources.map((path) => link(sourceUrl(path), path))) : show(p.sources)) +
      (p.children.length ? row('Includes', related(p.children)) : '') +
      (p.usedBy.length ? row('Used by', related(p.usedBy)) : '') +
      (p.labels.length ? row('Shown as', show(p.labels)) : '') +
      (p.aliases.length ? row('Also called', show(p.aliases)) : '') +
      (p.apg ? row('Guidance', link(p.apg, 'Review the APG pattern')) : '') +
      row('Record', link(file.record, p.id));
    files[file.sheet] = frame(
      p.name,
      lead + demo + section('Specification', details) + section('References', trace) + gaps,
    );
  }
  return files;
}
