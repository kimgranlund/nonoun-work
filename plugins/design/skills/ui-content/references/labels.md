# Write labels and headings

Names for controls, sections and states. The W3C pages linked here explain accessibility requirements; the examples and
thresholds are editorial choices, and use an invented music tool.

Contents: [Labels](#labels) · [Choose the words for the decision](#choose-the-words-for-the-decision) · [Copy and save](#copy-and-save) · [Empty and loading states](#empty-and-loading-states) · [Translation](#translation) · [Check the control too](#check-the-control-too)

## Labels

**Labels.** A label is the fewest words that name the thing or the action: a noun for a setting ("Volume"), a verb
first for an action ("Save", "Add track"). No article, no trailing colon or full stop, no "Click" or "Please".
Labels, buttons, menu items, headings and column headers are in sentence case: a capital for the first word and for
proper nouns only. Capitals or small caps for display are a style (`text-transform`, `font-variant-caps`) over
sentence-case text, so one style change undoes them. A format keeps its own capitals ("Copy PNG", never "Copy png").
One function has one label wherever it appears (WCAG 3.2.4).

| Instead of | Write | Fault |
|---|---|---|
| Submit | Send invoice | vague |
| Learn more | Compare plans | vague |
| Please add a track | Add track | please |
| Add a track | Add track | article |
| Click to export | Export audio | click |
| Save patch. | Save patch | full stop |
| Volume: | Volume | colon |
| Export Audio | Export audio | case |

`node scripts/words.mjs label "Export audio"` finds these faults. Pass a product's own names with `--term`, so their
capitals stay. It is for controls, columns and menu items: a heading written as a phrase may
hold an article. It cannot tell whether a label is true: that takes a person and the control.

## Choose the words for the decision

**A heading tells people where they are going. A label tells them what they can do or enter.** Before someone acts, they should be able to predict the result and identify what the action affects. Give the reader enough information to choose between similar actions.

[W3C’s guidance on headings and labels](https://www.w3.org/WAI/WCAG22/Understanding/headings-and-labels.html) explains WCAG 2.2 success criterion 2.4.6, Level AA. When a heading or label is present, it needs to describe the subject or purpose accurately. A single word can work in context. The editorial test for a headline that travels alone is deliberately stricter.

| Surface | Writing principle | Music software example |
|---|---|---|
| Heading | Name the subject and the distinction that matters here. Read the page as a list of headings. | Replace “Keep the patch in reach” with “How to edit the patch behind a mix”. |
| Setting or field | Name the quantity or expected input. Keep the label visible after entry. Show the unit beside the value. | Label the field “Cutoff”. Show “800 Hz”. In a bank of filters, identify the filter too. |
| Action | Start with a verb. Name the object when more than one action or output is possible. | “Save patch” preserves an editable patch. “Export audio” produces a recording. “Save” alone hides the difference when both are offered. |
| Toggle | Keep the setting name stable. Expose its state separately. | “Bypass” names the setting. A switch shows whether it is on or off. |
| Repeated icon | Name its purpose and identify the affected item. Explain an unfamiliar symbol in visible text. | Give the three-dot button in the short echo row the accessible name “Actions for short echo”. |
| Confirmation | State the object and the consequence before the reader commits. Make the safe exit clear. | “Replace the saved sound ‘bass’? You can’t undo this.” Offer “Replace sound” and “Cancel”. |
| Recovery | Explain the problem, the state that remains and the next valid action. | “0 Hz is outside the filter range. Cutoff stayed at 2000 Hz. Enter a value from 20 to 20000 Hz.” |

## Copy and save

**Copy and save.** Two actions that give the recipient different things need different labels. Look at what lands on the
clipboard or in the file, then name the recipient when only one can read it, and the format when that settles what the
user gets. "Copy image" for both bitmap rows below would hide where each can be pasted. Put a paste or open step
the user must know in visible supporting text, not in a tooltip. Example names, not prescribed ones:

| Result | Label | Recipient | Editable as | Supporting text |
|---|---|---|---|---|
| Structured clipboard text | Copy for importer | The importer | Layers | Paste into the import field. |
| Structured clipboard text holding one bitmap | Copy image for importer | The importer | One image | Paste into the import field. Imports as one image. |
| Clipboard bitmap | Copy PNG | Any canvas that takes images | One image | Paste directly onto the canvas. |
| Saved interchange file | Save JSON | The importer | Layers | Open in the importer. |

- Toolbar: Copy for importer, Copy PNG, Save JSON
- Menu: Save JSON, Copy for importer, Copy PNG

When a selection cannot be exported as layers and falls back to one bitmap, the first row becomes the second: label,
supporting text and any claim of editable layers change together, on every surface, before the user acts.

## Empty and loading states

**Empty states.** Say what belongs here and how to add the first one. Tell apart nothing yet, nothing found and
something that failed to load, because the next step differs for each. Never print a 0 or a blank for a failure.

**Loading states.** Name what is loading once the wait is long enough to notice, and show progress only when it is
measured. Keep the control's name while it works, and let the state change beside it. Report the result only when it is known.

| State | Text |
|---|---|
| Nothing yet | No patches yet. Save a sound to keep it here. |
| Nothing found | No patches match “bass”. Clear the search to see all 12. |
| Failed to load | Patches didn’t load. Your saved sounds are safe. Try again. |
| Loading | Loading patches… |
| Measured progress | Exporting audio, 40% |

Say a thing is safe only when that has been verified.

## Translation

**Translation.** Text grows when it is translated, and short labels grow most
([W3C on text size](https://www.w3.org/International/articles/article-text-size)). Let a control grow with its text or
wrap; never size it to the English word. Keep a whole sentence as one string with named places for its values, because
word order differs. Test with the longest language you ship, or with text about twice as long.

| English | German | Characters |
|---|---|---|
| Settings | Einstellungen | 8 to 13 |
| Undo | Rückgängig machen | 4 to 17 |

## Check the control too

**Check words and implementation separately.** Inspect the visible heading outline and the controls in their groups. Then check the programmatic structure, the accessible names, roles and states, and any instructions a field needs. A helpful hidden name cannot rescue a misleading visible label. Where a control has visible text, keep that text in its accessible name. Our default is to put it first.

Use the corresponding W3C checks for [structure and relationships](https://www.w3.org/WAI/WCAG22/Understanding/info-and-relationships.html), [input labels and instructions](https://www.w3.org/WAI/WCAG22/Understanding/labels-or-instructions.html), [name, role and value](https://www.w3.org/WAI/WCAG22/Understanding/name-role-value.html) and [visible text in the accessible name](https://www.w3.org/WAI/WCAG22/Understanding/label-in-name.html). These address separate accessibility requirements. An editorial pass alone cannot establish WCAG conformance.
