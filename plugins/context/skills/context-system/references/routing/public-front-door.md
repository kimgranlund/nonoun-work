# Public front door

Load when writing or reviewing what a published repository shows people and agents who arrive from outside: its `README.md`, `llms.txt`, the agent entry it points at, its GitHub page, and the release wording around them. The shape of any entry file is in [entry files](entry-files.md); this reference adds what is particular to a public front door and the checks that keep it true.

Contents: [Audiences](#audiences) · [README](#readme) · [llms.txt](#llmstxt) · [Agent entry](#agent-entry) · [Repository page](#repository-page) · [Release wording](#release-wording) · [Checks](#checks) · [Failures seen](#failures-seen)

## Audiences

Two readers, two files, nothing in both:

| Reader | Arrives to | Reads |
|---|---|---|
| A person or agent **using** the packages | install, choose, write markup or code, check it | `README.md`, then `llms.txt` (agents without a clone) |
| A person or agent **changing** the repository | build, test, add an item, follow the rules | `AGENTS.md` or `CLAUDE.md` and the folder entries under it |

The README links the agent entry once ("To work on X itself, read …"); the agent entry links the README once. Neither restates the other.

## README

In this order, the first three above the fold:

1. **Name and one sentence**: what it is, in plain words. Badges, if any, on one line after it (version, licence, CI); never above the sentence.
2. **A numbered route** of at most six steps for an agent: install; where to choose an item; where an item's contract is; how to write markup or code; the command that checks the result and what its exit codes mean. Agents follow numbered steps literally: each step runs as written, from where the previous one leaves the reader.
3. **Install**: the registry route first, the clone route second ("to work on X itself").
4. **Use it, by use case**: one complete example per real way in (plain HTML from a CDN, a bundler, a framework, theming, an agent generating output). Each matches a file in `examples/` byte for byte and ends with what the reader should see.
5. **Packages**: a table of each package, what it holds, its install line.
6. **Links** into the docs, each with one clause on what it holds; then the licence.

The README is a router. A rule, a component's props or an API's shape lives in one file and is linked, never copied.

## llms.txt

- One file at the root, in the [llmstxt.org](https://llmstxt.org) shape: `# Name`, a `>` summary, then sections of links, each `- [Title](absolute URL): what it holds`.
- Repeat the README's numbered route there: an agent that reads only `llms.txt` must reach the same contract.
- **Absolute URLs**: `raw.githubusercontent.com/<owner>/<repo>/<branch>/<path>` for committed files; a CDN (jsDelivr, unpkg) at a pinned version for built ones. Say which files are generated and not in git: a raw URL to a build output is a 404.
- `llms-full.txt` only when no per-item contract exists. Where each item has a manifest and a generated catalog ships in the package, link those instead; a second full copy drifts.
- Written by hand, kept true by [the checks](#checks).

## Agent entry

- Keep one text. Serving several agent hosts: `AGENTS.md` holds it and `CLAUDE.md` is one line, `@AGENTS.md`. Serving Claude Code only: `CLAUDE.md` alone.
- It holds what changing the repository needs: the commands, what "done" means (build, check, state updated), a table of folders each with its own entry, the rules that always apply (each naming the check that enforces it), where state and decisions live. Shape and budgets: [entry files](entry-files.md).
- Folder entries split **Consume** (using what is here) from **Author** (adding to it).

## Repository page

- Description: the README's first sentence, shortened to fit.
- Topics: the domain, the technology, the item kinds (5 to 10).
- Homepage: only a public URL. A page behind sign-in is no homepage.
- Social preview (1280 × 640): the real thing in use, not a logo on a gradient.
- Licence file at the root, named the way the package manifests name it.

## Release wording

- Before the first release, mark each pre-release route the same way ("after the first release …") so all of them can be found and removed at once; after it, remove every one in the same change.
- Pin CDN addresses to the version in the package manifest, and have the check hold them to it.
- Before a first publish: the scope or name is free (`npm view <name>`), `npm pack --dry-run` lists what you expect, and the tarballs install into an empty project and run the README's route there.

## Checks

A front door is true only while a check holds it. In rising cost:

| Holds | How |
|---|---|
| Every named path exists | Read each backticked path and relative link; fail on one that names no file |
| Each example block is its file | Mark a block with the file it shows; fail when the two differ |
| Versions agree | Every CDN or install version equals the package manifest's |
| No stale release wording | Fail on the marker phrase once the package is published |
| Each shown command runs as written | Run the exact command text from where the page leaves the reader (an empty project with the packed tarballs installed, the network off) and compare its output with the block the page prints |
| Each "you should see" is seen | Load the example in a browser and measure the thing the sentence names |

Give each line a negative control: a mutated copy that must fail ([enforcement ladder](entry-files.md#enforcement-ladder)).

## Failures seen

From a public repository's first release; each cost a failed review:

- The page told readers to run `npx <bin> …`; the check ran the bin by its path. From a clone, npx asked the registry for a name nobody owned. Run the page's own command text.
- An example said "you should see a styled field and button"; it loaded no stylesheet and drew unstyled in every engine. The check only searched the bundle for a tag name. Load and measure.
- "Not published yet" stayed on the page after the publish, on three routes at once.
- A theme attribute sat on `<body>` in one example and on `<html>` in the prose and the theme file; nothing held them together.
- The planned npm scope was another project's. Check the name before writing it into forty files.
- A rule copied from a folder entry into an agent file went stale at its first change. Name the file; do not copy it.
