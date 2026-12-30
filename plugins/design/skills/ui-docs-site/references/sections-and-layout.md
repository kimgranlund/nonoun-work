# Sections and layout

## Order

People arrive to copy something, to choose something, or to look one thing up. The order serves them in that sequence. Leave out a section that has no facts.

| Section | Question it answers |
|---|---|
| Title, one sentence, status, version, links | Is this the right thing, and can I rely on it? |
| Example, with its code and setup | How do I get one on my page? |
| Variants | Which one do I want? |
| Geometry | How big is it, and why? |
| Usage | When should I use something else? |
| Props, or attributes, or classes | What can I set? |
| Parts and slots | What can I put in it, or restyle? |
| States and events | What can it do, and what does it tell me? |
| Keyboard and accessibility | What do I get, and what must I add? |
| Related components | What is close to this? |
| Common mistakes | What goes wrong? |
| Theme tokens, class list | What is it made of? Fold this when it is long |

Setup sits inside the example, folded. Reference tables come after the choices they serve. If the kit already has an order its readers know, keep it and move only what is in the way.

## Layout

| Width | Side list | Sections |
|---|---|---|
| 1200px and up | Component list with its own scroll, open at this page's sections | Title beside body, 3 to 9 |
| 768 to 1199px | "On this page" under the header, which opens | Title beside body |
| Under 768px | Same | One column; table-like rows stack |

- Keep the reading column under about 70 characters for prose, and let examples and tables use the full width.
- The list marks the current section. The mark must be visible, not only an attribute: a kit's own link styles can hide it.
- A link to a section lands below the sticky header.
- Never make the page scroll sideways. A wide table scrolls inside its own box, which takes keyboard focus.
- Group the component list by what things are for (Actions, Forms), not by package.

## Search and other extras

The scripts build pages, not a search box. For a small kit the grouped list and the browser's find are enough. When the list passes about 40 entries, add a search dialog over `components.json`: names, summaries and variant names. Give it a visible button as well as a shortcut, and check that the shortcut doesn't take a key the browser or a screen reader uses.

Add tabs across a page only when each tab serves a different reader. Content in a closed tab isn't found by the browser's search and is easy to leave out of Markdown.

## Addresses

One address per component, answered by the server with that component's content: `docs/button.html` and `docs/button.md`. Pages behind `#/button` in one file give every reader without scripts the same page, and search engines and agents are among them. If the kit has chosen hash addresses on purpose, that is an owner's decision: offer Markdown files beside the site as a first step that leaves the decision standing.
