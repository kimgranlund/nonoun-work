// Shared feedback helpers, declared inside the page module's function so they stay private to it.
// kitCopy(out, details, status): copies the preview textarea's JSON; where the clipboard is refused, it opens the
// preview, selects the JSON for copying by hand and says so in the status line.
function kitCopy(out, details, status) {
  const done = () => { status.textContent = 'Copied. Paste it in the chat.'; };
  const fallback = () => { details.open = true; out.focus(); out.select(); status.textContent = 'Copy was refused here. The JSON is selected: copy it by hand.'; };
  try { navigator.clipboard.writeText(out.value).then(done, fallback); } catch (e) { fallback(); }
}
// kitClear(button, wipe): Clear in two presses. The first asks "Clear everything?" for 3 s; the second runs wipe().
function kitClear(button, wipe) {
  let armed = false;
  button.addEventListener('click', () => {
    if (!armed) { armed = true; button.textContent = 'Clear everything?'; setTimeout(() => { armed = false; button.textContent = 'Clear'; }, 3000); return; }
    armed = false; button.textContent = 'Clear'; wipe();
  });
}
