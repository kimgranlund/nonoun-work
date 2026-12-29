// The addresses of a ship digest page. Vanilla, no dependencies.
// Every release and learning has an id of letters, digits and hyphens. An address opened in the browser, or a link on the
// page to one, opens each closed part around the entry, brings it into view and moves the focus to it. A link followed
// twice does the same again, although the address does not change then, and so does one where a host keeps the address.
;(function () {
  function reveal(hash) {
    const entry = document.getElementById(hash.slice(1));
    if (!entry) return;
    for (let x = entry.closest('details'); x; x = x.parentElement.closest('details')) x.open = true;
    entry.focus({ preventScroll: true });
    entry.scrollIntoView({ block: 'start' });
  }
  window.addEventListener('hashchange', () => reveal(location.hash));
  document.addEventListener('click', (e) => { const link = e.target.closest('a[href^="#"]'); if (link) reveal(link.hash); });
  reveal(location.hash);
})();
