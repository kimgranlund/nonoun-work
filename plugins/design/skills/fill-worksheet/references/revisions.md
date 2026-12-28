# Field revisions

A saved answer comes back only into the field it was given for. Each field has a revision: its `revision` when the
spec gives one, which always wins, else a hash of its kind, label and option ids and values, taken in a fixed order. `input`, `placeholder`,
`showKind`, `view`, `group`, `flags`, `places`, `templates` and `constraints` are never part of it, so
changing them keeps saved answers. For an assumption the options are its sentence and its
alternatives; `sure` and `source` are not part of it.
The page shows it as the fieldset's `data-revision` and saves it with each answer; an option choice is saved with the
option's text too. The copied JSON holds it as the entry's `revision` (a whole-record entry names no field and has
none), so a field that changed after the copy is found before any write.

- Before the page shows, counts or copies anything, an answer saved for another revision, one from a draft saved
  before revisions (no revision), and an option choice whose option now says something else (an id reused for new
  text), or an allowed value no longer offered, are held. A held answer is not shown in the
  controls, counted in the line above the form, previewed or copied; other answers, record flags and the overall block restore as before. It is kept through reloads and saves.
- The field shows what the held answer said, with **Recover it** and **Discard it**. Recover makes it the field's
  answer, checked against the field as it is now: an option comes back only while its text is the same, otherwise
  the old text waits under "Write my own" and the reader chooses again; an origin that changed is dropped; refs keep
  only entities the dictionaries still hold; the rules run on the text. Discard drops it. Clear, once confirmed,
  drops held and live answers of this worksheet and round only.
- Give a field an explicit `revision` when its label or options may be reworded without changing what it asks, and
  bump it whenever the field asks something else, even with the label unchanged. A reworded option under an
  unbumped revision is still held, by its saved text, and an Edit started from it keeps the reader's text but loses
  its origin. Without `revision`, any change to the kind, label or an option holds the old answer.
