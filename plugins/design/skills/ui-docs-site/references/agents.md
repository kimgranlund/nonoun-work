# What agents need

Coding agents read docs in three ways. Serve all three from the same records.

| The agent has | It needs |
|---|---|
| The package in its project | The contracts or manifest inside the package, and a line in the README that names the file |
| Only an address, such as a link pasted in chat | A page whose HTML has real text, and a link from it to the Markdown |
| A task across the whole kit | A small registry to choose from, then one page at a time |

## From an address to the facts

1. The page's head names its Markdown version: `<link rel="alternate" type="text/markdown" href="button.md">`.
2. The same link is visible on the page. Many fetch tools drop the head and keep the links.
3. The head names the file that covers the whole kit: `<link rel="describedby" type="text/markdown" href="…/llms.txt">`.
4. `llms.txt` lists every component's Markdown file, and the registry.

Some agents see only the first part of a long page, so put the example and the choices first and keep a Markdown page well under 100,000 characters. A page behind a `#/` address gives an agent the whole site's shell.

## llms.txt

It is a proposal, [llmstxt.org](https://llmstxt.org/), not a standard that every tool follows. It costs little and is a clear place to start. Its shape: a title, a one-sentence summary in a quote, a few lines of guidance, then headings with lists of links, each with a short description. Put the version in the guidance. Place it at the site's root, or at the root of the docs path, and link to it from each page.

Don't put the kit's whole documentation in it. An agent that wants one component shouldn't have to read fifty.

## The registry

`components.json` has one entry per component: id, title, group, status, summary, the values of every option, section ids, and the addresses of its HTML and Markdown. Read it to choose; open one page to build.

- Ids don't change when a name or a file does.
- It is generated from the records. If the kit already publishes a registry or a manifest, link to that one and don't make a second.
- Point to the full contract with `page.contract`. Don't copy it.

`context:agent-contracts`, if installed, covers registries and contracts in more depth.

## Write for both readers

- Say when to use something else, by name. An agent picks the nearest name otherwise.
- Say what is not possible: "No small size in plain HTML." Silence invites a guess.
- Give whole samples that run, with their imports and the pinned version.
- Leave internal decision numbers and ticket ids out.

## Test it

Reading the files proves little. Give a fresh agent one address and a small task, such as "add a destructive action beside Save, using this kit", and look at what it fetched and what it wrote. Try it with the old site and the new. If nobody has run this, say so.
