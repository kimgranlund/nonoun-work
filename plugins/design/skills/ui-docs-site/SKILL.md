---
name: ui-docs-site
description: Design, build or check a documentation site for a UI kit in any framework, with component pages people can scan and coding agents can read (variants, code forms, measured geometry, Markdown, llms.txt, registry). Use for "docs page template for our Button", "component docs site", "make our docs readable by agents", "audit these component docs". NOT for the design system itself (ui-design-system), a tuning panel (ui-kit-inspector), a specimen canvas (ui-showcase-bento) or product help articles.
---

# UI docs site

Generate HTML and Markdown from one page record per component. Answer questions in reading order.

The adapter reads kit sources. The skin draws the page with the kit.

```
kit sources -> adapter -> page record -> build -> <id>.html and <id>.md
records/ -> build-site -> pages, index, llms.txt, components.json
```

Write in American English unless the project's own docs use another language or spelling. Keep the kit's names, code and quoted text as they are.

## Steps

1. **Look first.** Read the project's guidance and decisions. Audit two or three existing pages and open them offline or at verified addresses. Preserve facts, links and capabilities. Skip the audit for a new site.
2. **Trace the facts.** Name one source per section for props, events, keyboard, use and avoid, tokens and lengths. Report gaps. Compare states in code with the docs. Name each undocumented state on the page and in your report. Never guess behavior.
3. **Finish one hard component first**, often Button with its variants, states, icons and code forms.
4. **Write the adapter** from the closest example. Check its record builds.
5. **Write skin.mjs** with the kit's tokens and controls. Put local assets beside the output, including in `site/`.
6. **Inspect** phone and desktop widths in both themes. Fix what you see.
7. **Check and challenge.** Run `check-page.mjs`, then repeat with `--self-test`. Compare forms you call equal.
8. **Ask the owner about conflicts** with decisions on addresses, spelling or agent access. Give two or three options and recommend one.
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

Node 22+. Replace `<skill>` with this folder. In a scratch copy, substitute your manifest's tag, content, options (include boolean states), kit and version. Repeat per tag before building the site. Without a manifest, supply your own adapter's JSON instead.

```sh
node <skill>/scripts/audit.mjs old-button.html old-badge.html  # if present
mkdir -p records
node <skill>/scripts/adapters/custom-elements.mjs custom-elements.json my-button --content Save --options loading --kit Demo --version 1 > records/my-button.json
node <skill>/scripts/build.mjs records/my-button.json --skin skin.mjs
node <skill>/scripts/check-page.mjs my-button.html --record records/my-button.json
node <skill>/scripts/compare-forms.mjs forms.json  # multiple forms only, see Variants and geometry
node <skill>/scripts/build-site.mjs records/ --out site/ --skin skin.mjs
node <skill>/scripts/test.mjs
```

Browser checks need Playwright and Chromium (see [Checks](references/checks.md)). Report `NOT RUN` as untested. Map requests locally with `--serve https://cdn.example/kit@1.0.0/=dist`. Review addresses before allowing network access.

Keep existing generators. Port the sections, checks and agent files. Compare against the built page.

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
