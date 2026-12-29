---
name: explore-variants
description: Explore one open question as answers that differ in kind ("what are our options for..."); NOT code variants of a settled design (component-variants). A small question gets one picture, a large one a live page with trade-offs and a feedback form; pasted feedback JSON runs the next round. NOT for unmade designs (grill) or wireframes (wireframe-review).
---

# Explore variants

One open question, several answers that differ in kind, shown so the user can judge and answer: a small question in one
picture, a large one on a page they can operate. Either is a thinking tool: it is finished when the user can say which
way to go, not when it is pretty.

## Short way or page

Decide before drawing anything. Write each answer you would defend as one sentence: the ones the user named, and another
only when it is as good and differs in kind. Then ask three things:

| | Short way | Page |
|---|---|---|
| How many answers differ in kind? | Two or three | Four or more |
| Must they be operated to be judged? | No: a still picture shows them, two sizes or states side by side included | Yes: something moves, runs out, is dragged or typed, or is tried at many sizes |
| What does a wrong choice cost? | One small change puts it back, and nothing outside follows it | Saved data, a public name or address, other people's work, or many places to change back |

- Take the short way only when all three point to it. One in the page column is enough for the page, also with two
  answers.
- A cost you do not know: look where the choice reaches (`references/limits.md`). Still unknown, it counts as high.
- The user's own wish wins: "show me five", "let me try them" or "a page" is the page; "just a quick look" is
  the short way, and if a wrong choice is costly there, the first line says that too.
- Several questions to answer in one sitting are a page, however small each one is.
- Say which way you took and why, in the first line of the reply: "Short way: two answers, nothing to operate, one
  label to change back." or "A page: only two answers, but you have to drag them to judge."

The short way: read `references/short.md` and follow it instead of the rest of this file, whose procedure and rules are for
the page. When its answer opens more answers, or the user wants to operate one, say so and make the page.

## Route

| You have | Do |
|---|---|
| An open question, nothing shown yet | [Short way or page](#short-way-or-page) |
| The page chosen | The recipe for its subject (next table), then the procedure from step 1 |
| A letter as the answer to the short way | `references/short.md`, The record |
| A page and pasted feedback JSON | The recipe for its subject, then [Reading the feedback](#reading-the-feedback) and the next round |
| The answer `build`, or a finished build of the choice | `references/handover.md` |
| A request for a different number of variants, or a named axis | The recipe, then step 3 with that number or axis fixed |

| The question is about | Read first |
|---|---|
| A UI layout or interaction | `references/ui.md` |
| A system's structure | `references/architecture.md` |
| A plan, or a choice among courses | `references/strategy.md` |
| Words, a name, a voice or a visual direction | `references/creative.md` |
| Work already done (keep or go back) | `references/review.md` |

Read the recipe before choosing variants and again before each later round: it holds rules for later rounds
too. A question that fits none takes the three questions every recipe answers: what is the specimen, what is the
fixture, what is the stress.

Files, relative to this folder: `assets/template.html` (page skeleton), `assets/feedback.css` and
`assets/feedback.js` (the feedback module), `scripts/inline.mjs` (puts the module into a page),
`scripts/check.mjs` (the skill's own check: `node scripts/check.mjs <project-with-playwright>`; run it before and
after any change to the module).

## Procedure

1. **State the one question.** In the user's words, as a headline: "Five ways to show an event without wrapping its
   title", "Four places the session state could live". Say what is wrong today in one or two sentences, from what
   they sent. If the request holds two questions, explore the first and name the second.
2. **Look for existing work first.** Other branches, prototypes, a related skill, a decision record. If someone has
   already explored this, say so on the page or in the reply, and build on it. Then read the project's rules and
   parts, by `references/limits.md`, so that no variant looks possible that is not.
3. **Choose variants that differ in kind.** List the structural axes of the problem (the recipe names the usual
   ones for its subject). Each variant moves a different axis. Tests: each is described in one sentence without
   naming another; none is a restatement or a restyling of another. Include the user's own idea as one variant
   when they offered one. Default five; fewer when the question has fewer good answers, never padded. Every variant is
   one you would defend: leave out one you believe is wrong, the user's own included, and say so with the reason in the reply.
   Only work already done is shown whatever you believe: before and after, both (`references/review.md`).
4. **One fixture for all.** Real content, the same in every variant: the ordinary content people see most days, and
   the hard case. Both are in view when the page opens; with only the hard case the reader picks for the exception,
   with only the ordinary one nothing shows where a variant gives out. Never a placeholder, never a variant
   flattered by an easier case. The recipe says what a fixture is for its subject.
5. **One shared stress control.** A control (a slider, a toggle, a set of named scenarios) that changes what makes
   the problem hard, applied to every variant at once, so the reader sees where each gives out. Add a second
   control only when round 2 needs it. Mark each with `data-fb-control="<name>"`, or a group of buttons with
   `data-fb-control-group="<name>"` where the chosen button carries `aria-pressed="true"`, so the feedback records
   what was on screen. Every variant reads every shared control, a variant added in a later round included (its own
   builder reads the control's state, never a fixed value). A variant that cannot use a control says so on the page,
   with the reason, and names the control in `data-fb-ignores="<name>"` on itself or a wrapper.
   `node <skill>/scripts/check.mjs <project-with-playwright> --page <page.html>` steps every control through its
   values and lists each variant of the current round that looks the same throughout and does not say so.
6. **Show the thing, not a description of it.** Each variant is the answer itself at small scale, made from the
   fixture. A description of an answer hides its cost.
7. **Four facts per variant:** Keeps, Gives up, Breaks when, Needs. One sentence each. The cost is stated as plainly
   as the benefit. Needs marks what the project forbids or does not have, or says "Nothing new". A variant that
   cannot be operated carries a fifth, Depends on (see Rules).
8. **Say what the choice reaches.** The page lists every place the choice will change, each marked shown or not shown
   here, and says which rules you found, or that you found none (`references/limits.md`).
9. **Compare and take a position.** One table with the same criteria for every variant, then your reading as a
   sentence: which you would pick, and when. Keep it closed in the template's `<details>` until the reader, who marks
   first, opens it; nothing else on the page gives it away. A ladder (this one at this size, that one at that) is a
   valid answer. Mark every figure that is an estimate, not a measurement.
10. **Add feedback capture** (next section), publish as an Artifact, and say in the reply: what each variant is in
   one line, that your recommendation is on the page, closed (not what it is), the choices you made that the user may
   want different, and what you could not verify (for example that you could not render-check the page).

Build on the Artifact tool's page contract (theme tokens in both schemes, side gutters, a named title). Write every
visible word of the page (question, headings, facts, comparison, recommendation, aspect labels) in plain language a
person outside the project understands: say what an option does ("Make the button a bit darker, whatever colour it
is"), not its internal name. No amendment ids, token names or system shorthand in headings or the main text; when
the builder needs them, put them in one collapsed "Technical details" block per moment. Keep the page utilitarian:
no hero, no decoration; the variants are the content.

## Feedback capture

Start from `assets/template.html`. Each variant is a `section[data-variant="<slug>"]` inside one
`[data-explore]` container that carries `data-question`, `data-round` and `data-aspects` (the things a reader can
say work or do not; make them specific to the problem, such as "Shows duration", "Readable at a glance").
A page with several moments gives each its own aspects: `data-aspects` on a wrapper around that moment's variants,
or on a variant. The nearest one wins, then the container's.
From round 2 the page opens on the current round; "All rounds" shows the earlier ones. Mark an earlier round's own
table or reading with its `data-round`, so it hides with its variants.
Then run `node <skill>/scripts/inline.mjs <page.html>` and publish.

Put on the page: `data-exploration="<slug>"` on the container, unique to the exploration and kept across rounds and
republishes, because the reader's draft is kept under it; and `data-moment="<slug>"` on each variant, the one decision
it answers, kept across rounds. A variant kept from an earlier round also carries its own `data-round`.
**Compare** shows every variant of one moment side by side: it moves each live `.stage` into a dialog and back. So a
control's handler that redraws later (in a frame or a timeout) finds its stage by id, and a layer inside a variant that
takes Escape first cancels the keydown.

Read `references/form.md` when the page inlines a design system (its colours can reach the form), a stage holds an
`iframe` or is drawn differently on every load, or a variant changes after someone may have answered.

The module adds to each variant: a verdict (Pursue, Keep parts, Drop), "Works" and "Does not" choices from the
aspects, and a Notes field directly under its `.stage` (inside the form when the variant has no stage), stored as the
variant's `note`. At the end of the container it adds "Send feedback": what to do next (Refine the picks, Combine
the picks, Explore further, Build it), an overall note, **Copy feedback JSON**, and a preview. Answers are kept
as a draft in the reader's browser. Where the clipboard is refused, the JSON is selected for copying by hand.

A page that asks another kind of question names its own verdicts: `data-verdicts` on the container, as labels or
`key:Label` pairs with the positive one first and the one that rejects last, which cannot keep a placement (a review of what is already built: `data-verdicts="keep:Keep,revert:Go back"`).
The JSON then carries `verdicts`, the keys offered. Where a moment's variants are alternatives and only one can win
(a pair of before and after, three candidates for one slot), put `data-pick="one"` on the container, on a wrapper
around that moment or on its variants: giving one variant the first verdict moves the moment's other variants that
are not judged, or that held it, to the last verdict, so one click answers the moment. A middle verdict is left alone.

```json
{ "skill": "explore-variants", "schema": 1,
  "exploration": "Calendar Event Layouts", "explorationId": "calendar-event-layouts", "question": "…", "round": 2,
  "controls": { "width": "440", "now": "560", "view": "Week" },
  "variants": [ { "id": "dots", "name": "Dots, with the day spelled out below",
                  "offered": ["Layout", "Shows duration"],
                  "verdict": "pursue", "works": ["Layout"], "doesnt": [], "note": "…", "revision": "1gnybsm" } ],
  "overall": { "next": "combine", "note": "…" },
  "capturedAt": "2026-11-13T14:02:11.000Z" }
```

For ordered combinations across surfaces, opt into `data-destinations="Brand,Design"`. Read [placements and revisions](references/form.md) before building or interpreting these answers. Picking parts does not authorize implementation.

## Reading the feedback

The JSON is the user's answer; treat its notes as their words. A JSON whose `skill` is `ui-explore-variants` comes
from a page built before the rename; read it the same way. Save it beside the page as
`feedback.round-<n>.json` before acting on it, so what was decided can be checked later. Then:

1. Restate it in two lines: what is pursued, kept in part and dropped, and the next step they chose.
2. A `null` verdict is "not judged", not "dropped". A note outranks a choice when they disagree; quote it.
   An aspect in `offered` and in neither list was not ticked; one absent from `offered` was never asked.
   Apply a verdict only to the page it came from: `explorationId` and `round` name it. A variant whose `revision`
   differs from the offered page may have changed or migrated. Check before carrying an answer
   across that change.
   When every verdict is `null` and there is no note, run no round: `overall.next` is then only the form's remembered
   value. Say back any ticked aspects, never as a verdict, then ask for the missing pick. Your recommendation
   stays closed on the page: say it is there, not what it is.
   - `"verdict": null, "works": ["Layout"], "doesnt": ["Color"], "note": ""` is partial feedback, and so is either list
     alone: "Layout works, Color does not; not judged yet. Pursue, keep parts or drop?"
   - `"verdict": null, "works": [], "doesnt": [], "note": ""` on every variant is an untouched form, no answer, even
     with `"next": "refine"`: there is nothing to say back, only the pick to ask for.
3. Every question in a note gets an answer that is **built** on the page where it can be, not only described.
4. Act on `overall.next`:
   - `refine` or `combine`: a round 2 on the same artifact. Add a "Direction" section above the variants that
     joins the picks, increment `data-round`, keep the earlier variants on the page, hidden until asked for, and take what
     "Works" from dropped variants only where a note asks. Where the picks conflict, or a note asks for "more" or
     "stronger", the Direction holds judgeable sub-variants (each its own `section[data-variant]`): two honest
     combinations, or two or three strengths side by side with the computed figure for each. Never blur a conflict
     into one mock. A variant switched to the real implementation loses its prototype helpers and gets a fresh copy
     of the system's bundle (the UI recipe says how, and how the page checks it).
   - `combine`: map each pursued pick to the user task it serves, keep shared state (selection, warnings, primary
     action) once, and compare only what is still open; the worked example for a combine request is
     `references/combine.md` (five complementary studies, two navigation options, a conflicting pair).
   - Every variant the round adds reads every shared control, the earlier ones' and any new one, or the page says
     which control it ignores and why (step 5). Run the step 5 check before publishing.
   - A standing rule the user states in a note ("disabled never uses the primary colour") applies to every variant
     in every later round, and is listed on the page as a rule heard.
   - `more`: new variants on the axes the notes point at; retire the dropped ones to a short list.
   - `build`: stop exploring. By `references/handover.md`, hand a spec, a record and a list of cases to whatever
     builds it, then compare the finished work with the list. This skill does not implement the product.
5. In the reply, list the choices you made in the round that the user may want different.

## Rules

- Variants differ in kind, never only in wording or styling.
- One fixture with ordinary content and the hard case, one stress control, the same facts and criteria for every variant.
- Plain language on the page; internal names only under Technical details.
- Every variant names its moment, so Compare can gather it.
- State the cost of each variant, and your own recommendation, closed, even when the user has a favourite.
- An estimate is labelled an estimate. An unverified page is reported as unverified.
- Where a variant cannot be operated, it carries a fifth fact, Depends on: the assumption that sinks it if false.
- Every claim on such a page is marked measured, sourced, estimated or assumed.
- Republish to the same artifact across rounds; label each publish with what the round added. Keep the previous
  round's file beside the page, so a later round can be diffed against what the user judged.
- Stop exploring when the user picks. More variants after a decision is noise.

## Worked example

The UI recipe, on the calendar event problem this skill was written from: a week scheduler whose event titles
wrapped inside narrow day columns. Round 1: five variants on five axes (a rail with a floating label; dots with one day
listed below; an agenda list with no grid; a sideways timeline; one day wide with the rest as slivers), nine
shared events including an overlap and a quarter-hour meeting, a width slider, a ladder as the reading. The user
picked dots and agenda with a toggle and asked three questions (emphasise the current or next meeting, a
current-time line, past versus upcoming). Round 2 answered each on the page: the current event's dot grows to
a bar with its title, the next gets a halo and the time to go, a dashed now line, past events hollow and quiet,
and a "now" scrubber as the second control so every state could be seen.
