# Input and report, version 1

This is about the audit. For favicons, icons, cards and posters see [pictures for each destination](destinations.md), and for what a channel really shows see [channels](channels.md).

The input is a throwaway view of sources that the project already has. [The schema](input.schema.json) has every field and type. [The example](../examples/site/input.json) is a complete, invented input.

## The descriptor

| Key | What to write |
|---|---|
| `version` | `1` |
| `authority` | For `identity`, `content`, `assets` and `releases`: the `source` that owns these facts, and the `revision` you read. A missing one is reported as unknown |
| `identity` | A file with the product's `name` and the `origin`: https and the host, without a path |
| `content` | A file with the `routes`, exported from the source that owns them |
| `evidence` | A file with `assets`, `videos` and `listings`. An empty object where there are none |
| `sitemap` | A list of sitemap files. Name the children of a sitemap index too, because it is not followed. Without a sitemap, membership stays unknown |
| `robots` | The project's `robots.txt` |
| `origin_robots` | A copy of the `robots.txt` at the root of the origin, if somebody supplied one |
| `deployment_path` | The path below the origin, such as `/field/`. The paths of the routes start with it |
| `llms` | An `llms.txt`, if there is one. It is optional |

`identity`, `content` and `evidence` lie beside the descriptor. All other files are read below `--root`, or beside the descriptor without it. Names are relative. A link, a way out of the folder, a remote address or a file over 16 MB is refused.

An address that cannot be read, such as `http://[`, is refused in the input too. In a page, a sitemap, a robots file or `llms.txt` it is a finding or an unknown. A `base` like that is a finding, and the links count from the address of the page, as in a browser.

## Routes

`visibility` says what the owner intends:

| Visibility | What the audit expects |
|---|---|
| `indexable` | One title, description and canonical from the source, no `noindex`, a place in the sitemap |
| `unlisted` | `noindex`, no place in the sitemap or `llms.txt`. Description and canonical may be missing, and must be right if they are there. `"unlisted_metadata": "required"` asks for both |
| `private` | No link to it from any page. Its HTML is never read, and only the owner's report counts it |

`noindex` works only on a page that a crawler may read, so a robots rule that blocks an unlisted route is a finding. Neither of them is access control: test the access separately.

- `alternates` maps a language to a path, the page itself included. Each version has to link back. Only links in the HTML are read, not those in a sitemap or a header.
- `image` is the complete address of the preview picture, and a key of `assets`. `social_title` and `social_description` are for a preview that says something else than the title on purpose.
- `jsonld` lists the type of each entity at the top of the JSON-LD or in its `@graph`. Leave out the nested ones.
- `video` is a key of `videos`, and `store` a key of `listings`. A page that links a listing makes the claim too, whether or not the source says so. So does a link to one of the known stores without a record.

## Evidence

- **assets**, by complete address: the local `file`, its `mime`, `width`, `height`, `bytes`, `sha256` and `alt`, and the `audience`. `source`, `rights` and `approval` name where the owner recorded them. A name is not proof of a right.
- **videos**: the `duration` as ISO 8601, and the `source` where it was measured. `PT0M42S` equals `PT42S`.
- **listings**: a claim counts only if `evidence` is `public-page`, `public` and `verified` are true, `source` says where it was seen, `observedVersion` equals `version`, and the day of the audit lies between `checked` and `validThrough`. A dashboard, a receipt, a manifest or a note never makes a listing public.

## Robots files and subpaths

A crawler reads `robots.txt` only at the root of the origin. For a site below a subpath there are three different things:

1. The project's own file is not in force there. It never causes a finding, and a missing one is no failure.
2. A supplied copy of the origin's file is in force, and its rules count.
3. Without that copy the rules are unknown. The page's own `noindex` is still checked.

Only the group for every crawler (`*`) is read. The longest pattern wins, `*` and `$` work, and of two equally long patterns the one that allows wins.

## Structured data

A `VideoObject` belongs to the page if it is the `video` of a `WebPage` (or of one of its subtypes), nested, in a list or as an `@id` that the same page defines, if it names the page as `mainEntityOfPage`, or if the page has no `WebPage` entity at all. The address of the video file may be on any host. The context must be schema.org, and it is never loaded. Other nesting, such as a video in an article, is not read.

## States in the report

| State | Meaning |
|---|---|
| `observed` | It was read in a file that you named |
| `inferred` | It follows from something else, such as crawl rules from the project's file instead of the origin's |
| `approved` | The record names source, rights and approval. The audit did not look at them |
| `implemented` | The page says what the source says |
| `verified` | A check ran on the thing itself: the picture was decoded, with its size and SHA-256 |
| `public` | The record holds a valid, dated look at the public page. The audit did not look at it again |
| `unknown` | Evidence is missing. The list of unknowns says which |
| `blocked` | A finding contradicts it |
| `none` | The source and the page claim nothing |

`authority` is separate: `named` if you gave source and revision, else `unknown`.

`BLOCKED` lines are rules: the page and its source disagree, or a claim has no evidence. `ADVICE` lines are recommendations and do not change the exit code. Routes have numbers, in the order of the source and without the private ones. A value that the public sources do not hold is replaced by a note, except a size, a language or a duration.

PNG pictures are decoded completely, except interlaced ones and those over 64 MB of pixels. JPEG, GIF, WebP and AVIF are recognized, and compared by size and SHA-256, but the audit cannot decode them with Python alone: their state stays `unknown`.

## Writing special characters

Escape a value for the place where it goes: `&`, `<`, `>` and quotes in HTML, `&`, `<` and `>` in XML. In JSON-LD use a JSON serializer and write each `<` as `\u003c`, because `</script>` in a text ends the script. The example holds quotes, ampersands, umlauts and an embedded `</script>`.

## Guidance behind the checks

Read on 2026-12-30. The page wins over this list.

| Page | What the audit takes from it |
|---|---|
| [Title links](https://developers.google.com/search/docs/appearance/title-link) | A title on every page, distinct and descriptive. No vague ones such as "Home". The last part is advice |
| [Snippets](https://developers.google.com/search/docs/appearance/snippet) | A description of its own for each page, where possible |
| [robots.txt](https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt) | Only at the root. Which rule wins |
| [Block indexing](https://developers.google.com/search/docs/crawling-indexing/block-indexing) | `noindex` needs a page that a crawler can read |
| [Localized versions](https://developers.google.com/search/docs/specialty/international/localized-versions) | Each version lists itself and all others |
| [Structured data policies](https://developers.google.com/search/docs/appearance/structured-data/sd-policies) | Correct markup does not guarantee a result |
| [Open Graph](https://ogp.me/) | Title, type, picture and address are required, and a picture should have alt text |
| [llms.txt](https://llmstxt.org/) | A proposal, so the file stays optional |

X's page on cards showed no text to a plain request that day. That X falls back to the Open Graph values is therefore advice here and not a rule. That title, preview and record must agree word for word is a rule of this audit, not of Google or X.

## Tests

`python3 -B -m unittest discover -s tests` from the skill's folder. Every run in them is guarded: a socket, a new process, or a file opened for writing ends the test. The pictures have [a contract](destinations.md) and tests of their own.
