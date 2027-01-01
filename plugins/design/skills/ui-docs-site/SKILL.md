---
name: ui-docs-site
description: Design, build or check a documentation site for a UI kit in any framework, with component pages people can scan and coding agents can read (variants, code forms, measured geometry, Markdown, llms.txt, registry). Use for "docs page template for our Button", "component docs site", "make our docs readable by agents", "audit these component docs". NOT for the design system itself (ui-design-system), a tuning panel (ui-kit-inspector), a specimen canvas (ui-showcase-bento) or product help articles.
---

# UI docs site

Write one component page that answers a reader's questions in the order they come up, generated from the kit's own sources, then repeat it for the rest. A person gets HTML. An agent gets the same facts as Markdown. Neither is written by hand twice.

The method names no kit. A kit supplies three things: an **adapter** that reads its sources, a **skin** that draws the page in its own look, and its facts.

```
kit sources ──adapter──> page record ──build──> button.html   (with the kit's skin)
                         (one shape)            button.md
a folder of records ──build-site──> every page, index, llms.txt, components.json
```

Write in American English unless the project's own docs use another language or spelling. Keep the kit's names, code and quoted text as they are.

## Steps

1. **Look before designing.** Run `audit.mjs` on two or three live pages, and open them in a browser. Note what already works: the new page must not lose a fact, a section link or a capability. Read the repo's agent file and its recorded decisions.
2. **Find where each fact lives.** Props, states, events, keyboard, use and avoid, tokens, lengths. Name one source for each section. If a fact has no source, it is a gap to report, not a sentence to invent.
3. **Choose one hard component.** Button is usually right: it has variants, sizes, states, icons and several ways to write it. Finish it before starting a second.
4. **Write the adapter,** and check that its record builds. Start from the example closest to the kit.
5. **Write the skin** from the kit's own tokens and controls, so the page is also a proof that the kit works.
6. **Look at it** at desktop and phone widths, in light and dark. Fix what you see before running checks.
7. **Check it, then break it on purpose.** Run `check-page.mjs`, then the same command with `--self-test`. Compare every code form you call equal.
8. **Ask the owner about conflicts.** Where the design meets a recorded decision (addresses, spelling, what agents may read), give two or three options and recommend one. Don't settle it silently.
9. **Hand it over** as pull-request-sized steps with a "done when" for each.

For an audit, do steps 1 and 2, and report. For a design with no code, do steps 1 to 3 and give the section order with sources. Don't change the kit's repo, publish a page or open a pull request without a yes.

## Read selectively

| Need | Read |
|---|---|
| The record's fields, and adapters for each kind of kit | [Page record](references/page-record.md) |
| Section order, layout at each width, links and search | [Sections and layout](references/sections-and-layout.md) |
| Many variants, many code forms, and the dimensioned drawing | [Variants and geometry](references/variants-and-geometry.md) |
| Drawing the page with the kit's own tokens and controls | [Skin](references/skin.md) |
| Markdown, llms.txt, the registry, and an agent given only an address | [What agents need](references/agents.md) |
| What each check proves, and what none of them do | [Checks](references/checks.md) |
| Passing the result to the kit's repo | [Handoff](references/handoff.md) |
| Three finished pages to copy from | [Examples](examples/README.md) |

## Commands

Plain Node 22 or later, nothing to install. The browser commands use the project's own Playwright; without it they print `NOT RUN`, and you report them as not run. `<skill>` is this folder.

```sh
node <skill>/scripts/audit.mjs https://kit.example/docs/button.html      # what an agent with no browser gets
node <skill>/scripts/adapters/custom-elements.mjs custom-elements.json my-button --content "Save" > record.json
node <skill>/scripts/build.mjs record.json --skin skin.mjs               # <id>.html and <id>.md
node <skill>/scripts/check-page.mjs button.html --record record.json     # add --self-test to prove the checks
node <skill>/scripts/compare-forms.mjs forms.json                        # do two ways to write it draw the same thing?
node <skill>/scripts/build-site.mjs records/ --out site/ --skin skin.mjs
node <skill>/scripts/test.mjs                                            # this skill's own test
```

To test against a local build, answer the kit's CDN address from a folder: `--serve https://cdn.example/kit@1.0.0/=dist`. `PLAYWRIGHT_FROM` names a project that has Playwright; `CHROME_PATH` names a browser.

If the kit already has a docs generator, keep it. Take the record's sections, the checks and the agent files, and port them into it. The built page is then the target to compare with, not code to drop in.

## Rules

- **One source per fact.** A page that restates a contract by hand will disagree with it. Generate it, or link to it.
- **Measure, don't caption.** Read lengths from the live component and hold them to the kit's formulas. Turn transitions off before measuring.
- **Two forms are equal only after a comparison.** Say where a form stops: no icon, no pressed state, no small size.
- **Nothing hides from Markdown.** What sits behind a picker, a tab or a drawing on the page is written out there.
- **The page works before its script does.** The first example and its code are in the HTML.
- **Old links keep working.** List today's section ids in `page.previousIds`; the build stops when one is lost.
- **Internal references stay inside.** Decision numbers and ticket ids mean nothing to a reader. Put their pattern in `private`; the build stops on any that is left.
- **Doubt the first pass.** Zero problems on a first run usually means the check looked at nothing. Run the self-test.
- **Say what was not tested:** other browsers, screen readers, live addresses, an agent doing a real task with the files.
