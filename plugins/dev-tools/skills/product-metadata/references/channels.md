# What each channel shows, version 1

The audit asks whether the pages agree with their source. This part asks the next question: does a visitor, a crawler or a customer of a store see that too? It compares each claim with dated records of what a channel showed. Somebody else makes the records: `scripts/reconcile.py` opens no page, store or search engine, and it changes nothing.

[The profiles](channels.json) list, for web, web app (`pwa`), Chrome extension and Figma plugin, the official pages with the day they were read, the fields that apply with their place, and what stays unknown. Read a page again before you rely on it: the page wins. Native apps for iOS, macOS and Android are not covered, and the input refuses them.

## The claims

[The example](../examples/site/claims.json) is complete and invented, and [the schema](reconcile.schema.json) has every field. A claim is one item in one channel.

| Key | What to write |
|---|---|
| `audit` | The input of the audit, beside the claims. Web and web app need it, because it owns the public pages |
| `channel` | `web`, `pwa`, `chrome` or `figma` |
| `audience` | `public` or `private`. A private claim leaves no trace in a shared report |
| `authority` | The `source` that owns the facts of a store item, and its `revision`. A page has its owner in the audit |
| `route` | The path of an indexable page of the audit. For `pwa`: the page that links the manifest |
| `package` | The built manifest, below `--root`. For Chrome the one in the build, not the configuration that makes it |
| `address` | The complete address of the manifest or of the listing |
| `sitemap` | The complete address of the sitemap that lists the page |
| `facts` | What the owner says: `item`, `name`, `description`, `languages`, `icons`, `version`, `support`, `privacy`, `legal`. The profile says which of them apply and how to write them |
| `pictures` | `record`: the `exports.json` of [the pictures](destinations.md). `used`: for each picture the file below `--root`, or its address in the audit |
| `records` | What somebody saw, see below |

Leave out what the owner does not say. It is then reported as unknown.

## The records

Each record names the address (`at`, not for `store`), the `evidence`, its `source`, the time of the check (`checked`) and the last day that it counts (`validThrough`). Without one of them it answers nothing. Write `"unavailable": true` if somebody looked and got no answer.

| Record | Question | Evidence that can answer it |
|---|---|---|
| `deployed` | Is the generated file online? Its `sha256` | `public-page` |
| `preview` | What does a chat or a network show? `title`, `description`, `sha256` of the picture | `preview` |
| `fetched` | Did the search engine read the sitemap? | `dashboard` |
| `processed` | Did it process the sitemap without an error? | `dashboard` |
| `indexed` | Is this address in the index? | `dashboard` |
| `canonical` | Which address did the search engine select? `selected` | `dashboard` |
| `listing` | What does the store show to somebody who is signed out? `public`, and the facts | `public-page` |
| `store` | What does the owner's side of the store say? `state`, `version`, `item` | `dashboard`, `receipt` |

You can write `markup`, `manifest` and `note` as evidence too. They answer none of these questions: correct markup does not show that a page is indexed, and a manifest does not show that a version is public. No record answers for another one either. An approval leaves the listing unknown, and a sitemap that was fetched may not be processed.

## The report

```
python3 -B scripts/reconcile.py <claims.json> --root <folder>
```

It ends with 0 if nothing contradicts a claim, 1 for findings and 2 when it cannot judge the claims. A 0 can hide many unknowns, so report the numbers of its second line. `--as-of YYYY-MM-DD` judges the records on another day, `--json` gives every field as data, and `--owner` quotes private values, so that report stays with the owner.

For each claim it shows the source, the generated file with its SHA-256, the address, and then one answer for each question with both values, the kind and source of the evidence and the time.

| State | Meaning |
|---|---|
| `matches` | The record or the file says what the claim says |
| `differs` | It says something else. This is a finding |
| `stale` | The record is older than it may be. Look again |
| `unavailable` | Somebody looked and got no answer |
| `unknown` | Nobody looked, or the record cannot answer this. The report says why |

The result is `matches` only if every answer matches, `differs` with a finding, and else `unverified`.

## One source for each fact

`SECOND_SOURCE` is a finding: a claim states a fact that the audit takes from its owner, has another version than the audit's record of the listing, or repeats an item that has a claim already.

A framework or a plugin that writes the head of a page keeps that job. Ask the owner for the built output, and give the audit that HTML. A template and a route that both write a title, a canonical or a preview tag show up as a duplicate there. Do not add a second list of titles for this skill.

## Limits

- A web app is identified by its `id`, counted from the origin and not from its folder. Below a folder, `"id": "./"` is the root of the host. Another app on that host with the same id counts as the same app, so the report advises an id inside the folder.
- Translated texts of an extension (`__MSG_name__`) are not looked up. Compare them with the listing.
- Versions are compared as text. `an older version` is added if both are plain numbers.
- This part compares product facts for each channel. Whether a release may go out, and which build is in it, is the question of `dev-tools:release-reconciliation`, and this skill works without it.

Tried on 2026-12-31 on private copies of two projects, from their files only. One has a site, an extension and a Figma plugin, and the other is a game below a folder of its host. The first had no built output: the report said `differs` for the page of its site, because the page was missing, and `unknown` for its extension. Only the Figma manifest could be compared, and it matched. The second had a page and a manifest, and no store: the audit found a missing canonical and a missing text for a picture, and the report advised an app id inside the folder. No channel had a record that could answer, so none counts as verified.
