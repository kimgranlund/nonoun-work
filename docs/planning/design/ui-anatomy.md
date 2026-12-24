---
status: accepted
owner: maintainer
---
# ui-anatomy: scope from the first round of comments

Scope note of 2026-12-24 for T-1323 ([#696](https://github.com/kimgranlund/nonoun-work/issues/696)). Four project agents answered. The maintainer decided the same day: [Decisions](#decisions).

Contents: [Who answered](#who-answered) · [Answers](#answers) · [Decisions](#decisions) · [Scope](#scope) · [Left out](#left-out) · [Tickets](#tickets) · [Not known](#not-known)

## Who answered

| | Project | "Seen" means |
|---|---|---|
| A | design system, about 50 light-DOM custom elements, one manifest per component | read in code, checks and reviews |
| B | browser instrument and design system, native HTML and custom elements | observed |
| C | drawing editor, plain JavaScript, two custom elements, Solid 2 side panels, no manifests | read in code, checks and fixes |
| D | web app with dense control panels, 12 light-DOM custom elements | read in code and manifest, ran nothing |

All four build in the light DOM without a shadow root. None ships an app in React, Svelte or Vue, and none has evidence on server rendering. The comments therefore say little about frameworks. We did not check their findings in their code.

## Answers

| Question | Answer | Rests on |
|---|---|---|
| Q1 need | Four kinds of real mistake: a relation that is written but points nowhere or is not proven (A, C); a pattern built halfway, such as a text area with `aria-activedescendant` but no combobox role (D); focus lost because an element was replaced (C, in four places); the same rule or part order kept in two copies that drift (B, C, D) | 4 of 4 |
| Q2 form | A record per component and a checker on the rendered page. A, B and D put the record first; C puts the checker first, because a project without manifests gets nothing from a record | 4 of 4 want the checker |
| Q3 boundary | Which element holds focus, and how many tab stops there are, is anatomy. Which key moves focus is interaction | A, B, D; C draws the same line at identity: what must stay the same element is anatomy, the focus call is interaction |
| Q4 vocabulary | "Slot" means a length in A and C, and supplied content elsewhere. "Host" means the element itself in A, B and D, and the element a module draws into in C. "Anatomy" already names a labelled drawing in D | 4 of 4 have a mix-up |
| Q5 targets | In the light DOM the page, the framework and the component all write children, so each part needs an owner. Framework differences were seen in A's examples (React 19, Vue 3, Svelte 5) and in C (Solid 2) | 3 of 4 |
| Q6 components | Combobox (A, C, D), grid (A, C, D), nested or mixed menu (A, C), tree (A). B and D add the two-axis pad: a group of two sliders | order is assumed |
| Q7 state | One source, and ARIA written from it. Ownership differs per attribute: an author's `aria-controls` stays, a stale `aria-expanded` is overwritten. A draft and an accepted value are two things | 4 of 4, with exceptions in C and D |
| Q8 checks | By machine: ids resolve, roles sit in the parent they need, controls have a name, one tab stop per group, part order, nothing interactive inside another. C and D found no such general check in their project; A has one. By a person: whether the name is good and whether it is the right pattern | 4 of 4 |

## Decisions

| Question | Decision |
|---|---|
| What comes first | All four parts, one after another: guide, checker, parts record, the kit |
| The kit's component descriptions | Their structure moves over. `ui-anatomy` owns the format, `ui-frameworks` uses it |
| Frameworks | A React or Svelte project is asked first (#696 stays open for it). The guide starts with plain HTML and custom elements |
| Start | After release 1.0.88 |

## Scope

1. **A guide.** When to use a native element, a role or a new element. Who owns each part and each attribute. Which element holds focus. What must stay the same element across a redraw. Where the state lives.
2. **A checker for a rendered page that needs no setup.** It reports broken id references, half-built patterns, more than one tab stop in a group, and interactive elements inside each other, each with a broken example that must fail. Before a rule is written, it is compared with axe-core, which covers several of the general ones. The checker adds what axe-core does not report and does not copy the rest.
3. **A parts record per component.** Parts, who creates each, when it exists, order, roles, relations, focus holder, states. The checker compares a page, or two versions of a component, with it. A project maps its own part names to the record.
4. **The kit as first user.** The structure of its 60 components moves into parts records. Paint, tokens, keys, events and targets stay in the manifests. The format and the words for structure (root, part, author and managed attribute) have their home in `ui-anatomy`, and `ui-frameworks` ships a generated copy.

The data file is called a **parts record**, not an anatomy, because of the mix-up in D. "Slot" is not used without a qualifier.

First components: combobox (also on a text area), grid, tree, menu with mixed rows, two-axis pad.

## Left out

- A converter between frameworks: A puts it last, B leaves it out of the first pass, D has no use for it.
- A copy of the WAI-ARIA Authoring Practices; lengths, colors and key maps.
- Where focus goes after a part is removed, and which key moves it: `ui-interaction-dev` holds these rules (`focus.*`).
- Shadow DOM and server rendering beyond what a primary source states.

## Tickets

| Order | Ticket | Level |
|---|---|---|
| 1 | T-1325: the skill with its guide | L2 |
| 2 | T-1326: the checker for a rendered page | L2 |
| 3 | T-1327: the parts record, the comparison and the five components | L2 |
| 4 | T-1328: the kit's structure moves to parts records | L3 |

The framework part gets its own ticket when a project that uses React or Svelte has answered.

## Not known

- What React, Svelte or Solid projects need. No project that builds in one of them answered, apart from C's side panels.
- Which rules axe-core already covers well enough. T-1326 starts with that comparison.
