---
status: accepted
owner: maintainer
---
# ui-anatomy: scope from the comments of ten projects

Scope note of 2026-12-24 for T-1323 ([#696](https://github.com/kimgranlund/nonoun-work/issues/696)). Ten project agents answered, four of them before the decisions and six after. The maintainer decided the same day: [Decisions](#decisions).

Contents: [Who answered](#who-answered) · [Answers](#answers) · [Decisions](#decisions) · [Scope](#scope) · [Left out](#left-out) · [Tickets](#tickets) · [Not known](#not-known)

## Who answered

| | Project |
|---|---|
| A | design system, about 50 light-DOM custom elements, one manifest per component |
| B | browser instrument and design system, native HTML and custom elements |
| C | drawing editor, plain JavaScript, two custom elements, Solid 2 side panels, no manifests |
| D | web app with dense control panels, 12 light-DOM custom elements |
| E | design system, about 75 component families, each as native HTML, custom element, React 19, Svelte 5 and Solid 1.9 |
| F | dense browser editor in plain JavaScript, factory functions that return native elements |
| G | component library in TypeScript, about 90 light-DOM custom elements with ElementInternals |
| H | design system, light-DOM custom elements with 145 manifests and its own template engine |
| I | design system, about 120 custom elements in shadow DOM with ElementInternals |
| J | design system in React 19, 125 component entries, used by server-rendered apps; a hand-written manifest and a record generated from code |

Agents read code, checks and fix records; most ran nothing. We did not check their findings in their code. Later agents could read the earlier answers, so agreement among them counts for less than ten separate votes. No app written in React or Svelte answered; E and J are libraries.

## Answers

| Question | Answer | Rests on |
|---|---|---|
| Q1 need | A pattern built halfway or twice: active descendant without a combobox role, a radio group without its keys, two combobox roles in one widget | D, F, H |
| | A relation or name that is missing or points nowhere: a menu without a name, a label tied to an element that cannot be labelled, a label click that ends at the outer element | A, C, E, F, G, H, I, J |
| | Children owned by two sides: swapped options wiped the component's own parts, wrapped children were not found, a nested copy answered for the outer one | G, H |
| | Focus lost or out of reach: an element was replaced, or a parent's `tabindex="-1"` took its slotted children out of the Tab order | C, F, G, I |
| | Something interactive inside something interactive, or a part inside a role that does not allow it | F, H |
| | A part whose allowed content nobody stated: blocks inside a `<p>` closed it early and broke hydration | J |
| | One rule or attribute with two writers or two copies that drift | B, C, D, J |
| Q2 form | A record and a checker. The record goes first for A, B, D, E, G and I; the checker for C, F and H. J wants the record derived from the rendered page, state by state, and only the rest written by hand | 10 of 10 want a record or a checker, none a converter first |
| | Fields that no program reads stay empty or turn into prose: 8 of 187 part records state a role (E), 2 of 223 slot records have more than a description (H), sentences only (D, G). A record generated from source files is wrong where code is shared: roles are missing or belong to another component (J) | D, E, G, H, J |
| Q3 boundary | Which element holds focus, role, name and label target is anatomy. Which key moves focus, and when, is interaction. Who owns a child that arrives late is anatomy | most; B and J say the first half |
| Q4 vocabulary | "Slot" is a length, a place for content or a naming habit. "Part" is any piece, only a created piece, or a painted region. "Variant" is a look in A, C, F and mostly H, and a structure in E. "Anatomy" already means a drawing (D), a table of lengths (F), a documentation page (H) or layout components (J) | all |
| Q5 targets | Roles and nesting are shared across frameworks. What differs: rendering one row per record, keys, id prefixes on server and client, reading children, and when focus may be restored | E, with C for Solid 2 |
| | With server rendering in React 19: relation ids come from `useId` and cannot be selected by value, and what depends on the time is read after hydration. A native popover keeps its place in the DOM | J |
| | In shadow DOM, role and name sit on the host through ElementInternals, and relations are element references instead of ids | I, G in part |
| Q6 components | Select and combobox lead, then grid or table, menu, tree and the labelled form field. B and D add the two-axis pad | order assumed |
| Q7 state | One source, and ARIA written from it. A flag "we set this" is not enough where page and component both write: remember the value or the ids that were written | all; two writers in A, E, H, J |
| Q8 checks | General checks are missing in C, D, E, F, H, I and J. Relations set through ElementInternals do not show in the HTML, so a checker that reads only markup reports them as missing | G, I for ElementInternals |
| | A check that finds no element must fail. One in J fell back and passed without measuring. Checks on the loaded page see mostly closed popups, so states have to be opened | J |

## Decisions

| Question | Decision |
|---|---|
| What comes first | All four parts, one after another: guide, checker, parts record, the kit |
| The kit's component descriptions | Their structure moves over. `ui-anatomy` owns the format, `ui-frameworks` uses it |
| Frameworks | A project that uses React or Svelte is asked first. E (React 19, Svelte 5, Solid 1.9) and J (React 19 with server rendering) have answered, so the guide covers what they and C saw, each point with a primary source |
| Start | After release 1.0.88 |

## Scope

1. **A guide.** When to use a native element, a role or a new element. Who owns each part, child and attribute, also when a child arrives late or a component sits inside its own kind. Which element carries role, name, label target, form value and focus. What must stay the same element across a redraw. Where the state lives. What changes in shadow DOM and in each framework.
2. **A checker for a rendered page that needs no setup.** It reports broken id references, half-built patterns, more than one tab stop in a group, interactive elements inside each other, popups without a name and labels that point to an element that cannot be labelled, each with a broken example that must fail. Before a rule is written, it is compared with axe-core, which covers several of the general ones. The checker adds what axe-core does not report and does not copy the rest. It runs in a real browser and also reads relations set through ElementInternals.
3. **A parts record per component.** Few required fields: element, owner, role, name source, focus and label target, form owner. Order, count and states are optional. Also what a part may contain. A field that no check reads is left out, because such fields stayed empty or became prose in four projects. A command writes a first record from the rendered page, one state at a time, and leaves open what the page cannot say: owner, allowed content, required or not. The checker compares a page, or two versions of a component, with it. A project maps its own part names to the record.
4. **The kit as first user.** The structure of its 60 components moves into parts records. Paint, tokens, keys, events and targets stay in the manifests. The format and the words for structure (root, part, author and managed attribute) have their home in `ui-anatomy`, and `ui-frameworks` ships a generated copy.

The data file is called a **parts record**, not an anatomy, because that word is taken in D, F, H and J. "Slot", "part", "host" and "variant" are used only with a stated meaning.

First components: combobox (also on a text area), grid, tree, menu with mixed rows, labelled form field, two-axis pad.

## Left out

- A converter between frameworks: nobody asked for one, and most ask to leave it out.
- A copy of the WAI-ARIA Authoring Practices; lengths, colors and key maps.
- Where focus goes after a part is removed, and which key moves it: `ui-interaction-dev` holds these rules (`focus.*`).

## Tickets

| Order | Ticket | Level |
|---|---|---|
| 1 | T-1325: the skill with its guide | L2 |
| 2 | T-1326: the checker for a rendered page | L2 |
| 3 | T-1327: the parts record, the comparison and the six components | L2 |
| 4 | T-1328: the kit's structure moves to parts records | L3 |

## Not known

- Which structural mistakes happen in an app written in React or Svelte. E and J are libraries.
- Which rules axe-core already covers well enough. T-1326 starts with that comparison.
