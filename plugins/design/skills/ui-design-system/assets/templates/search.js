// Filters the rows already in the index. The searchable words are the visible [data-term] text, so a reader
// without scripts gets the same words, and no second copy of the data can go stale.
const form = document.querySelector('#search');
const input = form.querySelector('input');
const clear = form.querySelector('button');
const status = document.querySelector('#search-status');
const fold = (text) => text.normalize('NFC').trim().toLowerCase().replace(/\s+/g, ' ');
const rows = [...document.querySelectorAll('.row')].map((row) => ({
  row,
  terms: fold([...row.querySelectorAll('[data-term]')].map((term) => term.textContent).join(' ')),
}));
function search() {
  const query = fold(input.value);
  let count = 0;
  for (const { row, terms } of rows) {
    row.hidden = !query.split(' ').every((word) => terms.includes(word));
    if (!row.hidden) count++;
  }
  for (const section of document.querySelectorAll('section')) {
    section.hidden = !section.querySelector('.row:not([hidden])');
    document.querySelector(`nav a[href="#${section.querySelector('h2').id}"]`).hidden = section.hidden;
  }
  clear.hidden = !query;
  const shown = input.value.trim();
  if (query)
    status.textContent = count
      ? `${count} ${count === 1 ? 'result' : 'results'} for “${shown}”`
      : `No results for “${shown}”. Try another word or clear the search.`;
  else if (status.textContent) status.textContent = `Search cleared. ${rows.length} components shown.`;
}
form.hidden = false;
form.addEventListener('submit', (event) => event.preventDefault());
input.addEventListener('input', search);
clear.addEventListener('click', () => {
  input.value = '';
  search();
  input.focus();
});
// A browser may put the last query back after Back or a reload.
addEventListener('pageshow', search);
