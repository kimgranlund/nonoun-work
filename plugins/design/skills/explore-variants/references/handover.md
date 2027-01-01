# Handing over the choice

Read after confirming a complete choice for `build`, and again when the build is finished. The hand-over has three parts: a short
spec, a record of the decision and a list of cases. The list is used twice: the builder builds against it, and
afterwards the finished work is compared with it.

## Before you write

Save the answer and say it back first, as [Reading the feedback](../SKILL.md#reading-the-feedback) says.

Look for what the project already has: a list of cases, tests, a check script, a place for decisions. Use its form,
its names and its folder. With none, write one file beside the page, `handover.round-<n>.md`, with the round of the
answer. Say in the hand-over what you looked for and did not find, and what you did not look at.

## The spec

What was chosen, its states, the rules (every standing rule the person stated in any round), starting values marked
as unconfirmed, any accepted risk with its fallback, and what was not chosen. The fixture goes into the cases.

## The record

| Part | What it holds |
|---|---|
| Question | The question as it was asked on the page (`question`), and no wider one |
| Their words | Every note, copied unchanged, with the variant it was on. A verdict without a note is written as a verdict, never as a sentence they did not say |
| Chosen | The variants with the first verdict, and those kept in part, with the part, and the aspects ticked for each |
| Rejected | Only the variants they gave the last verdict |
| Not judged | Every variant whose `verdict` is `null`. It is open, not rejected |
| Decided alone | Each choice the builder or the page's author made without asking: starting values, wording, order, whatever the page did not show |
| Depends on | What must stay true for the choice to hold |
| Reopen when | What would make the question worth asking again, as something that can be seen |

- Credit the person only with what they were asked and answered. An aspect in `offered` that was not ticked says
  nothing, and one that is not in `offered` was never asked. A choice they did not object to is still "Decided alone".
- On a page with `data-pick="one"`, the last verdict on a variant with no note and no aspects may come from the
  page's own rule, because choosing one moves the others. Write "not chosen, moved by the page" and not "rejected".
- Read every saved paste, including copies from the same round. Keep earlier rules and check any conflict with the reader.

## The cases

Take the cases from the page the person judged. Each case has the expected result and how to see it, in words that
someone who never saw the page can follow. Four kinds are always there:

1. **Ordinary**: the usual content, at the control's starting value.
2. **Crowded**: the most and the longest content the fixture holds.
3. **The ending**: what is there after the last step, the last item or the finished action. A preview that loops, or
   stops before the end, hides this. An action that can end in two ways has a case for each.
4. **Each step of the shared control**: every button of a group or option of a list, both states of a toggle. For a
   slider: the lowest, the starting and the highest value, and each value where the chosen variant changes its form.
   Do this for every shared control. One case may serve two kinds; name both.

Add one case for each rule the person stated in a note.

Where the page does not show a case, or shows it wrongly, keep the row, write "not on the page" or what the page got
wrong, and give the result you propose, marked as unconfirmed. List it under "Decided alone" too, and ask the
person about it when you hand over.

Where the project has tests, write each case as one of them, in its runner and its folder, with the case number in
the name, and keep the table as the index. A case only a person can judge stays a row that says where to look.

## After the build

Go through the list with the finished work, not with the page and not with the code alone. Bring about each case as
its row says, look, and report one of three results:

- **fits**: you saw the expected result. Say what you saw.
- **differs**: you saw something else, at any size or value you tried, or the build has no way to do it. Say what and
  where. Do not change the expected result to match the build: the builder fixes it, or the person accepts it and
  the record says so in their words. Where the expected result is still unconfirmed, ask the person before anyone
  fixes it.
- **not tried**: you did not bring the case about. Say why. It never counts as fits.

Report every case, also when all of them fit, and give the three counts. An unconfirmed result the person has not
answered stays marked as unconfirmed, also when it fits. When something under "Reopen when" has happened, say so.
List a fault you met outside the list under the counts, as a case to add.

## Worked example

The page asked how three setup tips should be shown. Its shared control is a slider, "Number of tips", from 1 to 8.
The live preview of the first variant went from the last tip back to the first. The saved answer,
`feedback.round-1.json`:

```json
{ "skill": "explore-variants", "schema": 1,
  "exploration": "Setup Tips", "explorationId": "setup-tips",
  "question": "How should the setup tips be shown?", "round": 1,
  "controls": { "tips": "3" },
  "variants": [
    { "id": "one", "name": "One at a time, with Next", "offered": ["Easy to leave", "Clear what to do next"],
      "verdict": "pursue", "works": ["Easy to leave"], "doesnt": [], "note": "This one. Calm.", "revision": "k3v9xa" },
    { "id": "list", "name": "All of them in one list", "offered": ["Easy to leave", "Clear what to do next"],
      "verdict": "drop", "works": [], "doesnt": ["Easy to leave"], "note": "", "revision": "p07c2d" },
    { "id": "beside", "name": "Each tip beside its button", "offered": ["Easy to leave", "Clear what to do next"],
      "verdict": null, "works": [], "doesnt": [], "note": "", "revision": "1m4tqz" } ],
  "overall": { "next": "build", "note": "People must be able to leave at any point." },
  "capturedAt": "2026-12-01T10:20:00.000Z" }
```

Stop here. Ask, "You left the tips beside buttons unjudged. What should happen with that option?"
The reader replies, "Leave it open. Build one at a time with Next." Only now write `handover.round-1.md`:

> **Spec.** Setup tips, one at a time, in a small panel. States: a first tip, a middle tip, the last tip, closed.
> Rule: every tip can be left. Starting value, unconfirmed: the panel is 320 px wide. Accepted risk: none stated.
> Not chosen: the list and the tip beside its button.
>
> **Record**
>
> - Question: "How should the setup tips be shown?"
> - Their words: on "One at a time, with Next": "This one. Calm." Overall: "People must be able to leave at any point."
>   Follow-up on tips beside buttons: "Leave it open. Build one at a time with Next."
> - Chosen: One at a time, with Next. "Easy to leave" works.
> - Rejected: All of them in one list. "Easy to leave" does not. No note, so no reason is known beyond that.
> - Not judged: Each tip beside its button.
> - Decided alone: the width, the words "Skip", "Next" and "Done", the line "Tip 1 of 3", and what happens after the
>   last tip.
> - Depends on: a tip can be understood without seeing the button it is about.
> - Reopen when: a tip has to point at something on the screen, or there are more than 8 tips.
> - Looked for: tests (none found) and a list of decisions (none found). Not looked at: the phone app.

| # | Kind | Case | Expected | How to see it |
|---|---|---|---|---|
| 1 | Ordinary; control at 3 (start) | Three tips, the first one open | "Tip 1 of 3", the tip's text, Skip and Next | Open the app with a new account |
| 2 | Crowded; control at 8 (highest) | Eight tips, the longest text open | "Tip 6 of 8"; the whole text is readable and both buttons are in view | Load the eight tips of the page's fixture, press Next five times |
| 3 | Ending | The last of three tips, then its button | Not on the page (the preview looped). Unconfirmed: Done in place of Next; it closes the panel, which stays closed after a reload | From case 1 press Next twice, then Done, then reload |
| 4 | Control at 1 (lowest) | One tip only | "Tip 1 of 1"; the ending's button and no Next. The button's word is unconfirmed, as in case 3 | Load one tip |
| 5 | Their rule | Leave from each tip | Skip closes the panel from the first, a middle and the last tip | From case 1 press Skip; repeat on tips 2 and 3 |

The message that hands it over asks every open question. Here there is one: "The page never showed what happens after the last tip. I
propose a Done button that closes the panel for good. Is that right?"

After the build, the report on the list:

| # | Result | What was seen |
|---|---|---|
| 1 | fits | "Tip 1 of 3", the text, Skip and Next |
| 2 | fits | "Tip 6 of 8", four lines of text, both buttons in view at 320 px |
| 3 | differs | Done closes the panel, but it opens again after a reload. Still unconfirmed by the person |
| 4 | not tried | The test account always gets three tips |
| 5 | fits | Skip closed it from tips 1, 2 and 3 |

3 fit, 1 differs, 1 not tried. Case 3 goes to the person first, because its expected result is still unconfirmed.
