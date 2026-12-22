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
export function render(manifest, pages, coverage, asset, exampleUrl) {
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
  const files = { 'sheet.css': asset('templates/sheet.css') };
  const families = [...new Set(pages.map((p) => p.family))].sort();
  const comparison = coverage.comparison;
  const summary = comparison
    ? `${comparison.onlyDiscovered.length} only in discovery · ${comparison.onlyDeclared.length} only declared`
    : 'No independent inventory supplied';
  const index = `<h1>Component sheets</h1><p class="lead">${pages.length} components across ${families.length} families</p>
 <p>${summary}. ${link('coverage.json', 'Review gaps')} · ${link('manifest.json', 'Manifest')} · ${link(manifest.contracts, 'Agent contracts')}</p>
 <nav aria-label="Families">${families.map((f) => link('#' + f, f)).join('')}</nav>`;
  files['index.html'] = frame(
    'Component sheets',
    index +
      families
        .map(
          (f) =>
            `<section><h2 id="${escape(f)}">${escape(f)}</h2>${pages
              .filter((p) => p.family === f)
              .map(
                (p) =>
                  `<div class="row">${link(registry[p.id].sheet, p.name)}<small>${escape(p.type)}</small><small>${escape(p.status)}</small></div>`,
              )
              .join('')}</section>`,
        )
        .join(''),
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
      row('Sources', show(p.sources)) +
      (p.children.length ? row('Includes', related(p.children)) : '') +
      (p.usedBy.length ? row('Used by', related(p.usedBy)) : '') +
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
