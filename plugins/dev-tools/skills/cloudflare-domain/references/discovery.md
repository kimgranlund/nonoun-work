# Verify the published site

Derive the intended site root, title, route inventory, exclusions and old links from the project. Use the production build and its deployed revision. Keep public URLs separate from local preview paths. Check metadata in the HTML response before scripts run.

## Read-only checks

Run from the skill directory. Supply only trusted public HTTPS origins. The checker requests public HTML and a single XML URL set. Use a trailing slash on each base and relative paths without a leading slash. Start with a few paths.

```sh
python3 -B scripts/verify.py "$ROOT" --title "$EXPECTED_TITLE" --page "$DEEP_PATH" --sitemap sitemap.xml
```

- `--cname TARGET` checks an unflattened DNS-only CNAME with `dig`. Omit for other DNS modes and inspect the provider and public answers separately.
- `--http` checks a direct permanent HTTPS redirect. `--old OLD_BASE` checks direct permanent redirects from the old base and each `--page`, including a test query on the first example. Inspect intentional multi-hop or temporary redirects manually. Test a real fragment in the browser because HTTP omits fragments.
- `--noindex PATH` checks excluded pages for a robots directive and, with a sitemap, omission from its entries. Use only on pages intended for exclusion. `--tag` checks presence of a Google verification tag. Confirm the exact tag with the property owner in Search Console.
- `--sitemap PATH` checks unique HTTPS URLs under the selected root including the sample pages. `--expected N` compares a known inventory count. Check actual set equality against the published inventory too, since counts alone can hide substitutions. Use `--all` only for a trusted site where crawl volume is appropriate. It reads every listed page sequentially, up to `--limit` (default 200). Use the project’s crawler for a large site.
- Exit 0 covers selected checks only. Nonzero means a mismatch or an incomplete check. Diagnose the reported URL or signal. The checker expects explicit HTML heads, page titles and self-canonicals on public pages. It supports UTF-8, standard ports, simple paths and responses up to 4 MiB. For sitemap indexes, query-based routes, unusual robots policies or rendered-only pages, inspect the affected documents manually. Never turn an unsupported check into a pass.

Check robots.txt rules affecting the routes, then compare the public inventory with the deploy artifact. Open representative pages on the new domain. Follow navigation, test nested assets and downloads, compare the social preview, and exercise a non-mutating interaction. Inspect CORS or callback failures separately. For metadata corrections use `product-metadata` if installed. Otherwise compare source titles, descriptions, canonicals, image URLs, alt text and robots rules with the approved copy and flag any editorial choices for review.

## Search Console

1. Use the account and property the owner intends. Reuse a verified property that covers the new hostname and protocol. A URL-prefix property for the exact HTTPS root limits scope. An old GitHub project prefix is a different property. A domain property covers subdomains and protocols and requires DNS verification. Confirm this broader scope before adding it.
2. For an authorized URL-prefix verification select HTML tag and use its exact value in the public homepage head. Keep other owners' tags. Publish through the project workflow, compare the raw public response with the supplied tag, then click Verify under that method. Keep the tag in place. For a DNS challenge add just the supplied TXT at the indicated name, preserve other TXT rows, and confirm the record before verification. Never replace a zone's entire TXT set.
3. Record Google's ownership result. If verification fails, compare the property with the final URL, account, method, public markup or authoritative DNS and observed cache state. Stop for an unavailable owner login. A tag, response code or access to DNS alone proves no Google ownership result.
4. When submission is authorized, open Sitemaps under that verified property. Match the exact sitemap URL against existing entries. Reuse a successful or pending submission. For a new submission enter only the suffix if the prefix is already shown. Check the assembled URL before submitting once.
5. Record submission, last read, status, discovered pages and any error. If pending, leave a next check. On a fetch failure inspect the report, public status, robots, redirect target and XML before any retry. Compare discovered counts with the approved inventory. Use the Pages report or URL Inspection for indexing evidence. Discovery alone does not establish indexing.

[Google ownership verification](https://support.google.com/webmasters/answer/9008080?hl=en) · [Sitemaps report](https://support.google.com/webmasters/answer/7451001?hl=en)

## Nowind regression

Run `python3 -B -m unittest discover -s tests` offline. The synthetic sample uses two public pages and one exclusion. Its DNS fixture omits wildcard contents. No Google account or DNS write is involved.

The opt-in launch baseline below checks 167 public pages, six exclusions and the original GitHub prefix. Confirm the expected inventory before using it on a later release. For a quick smoke test remove `--all`. The check makes no submission.

```sh
python3 -B scripts/verify.py https://nowind.nonoun.io/ \
  --cname kimgranlund.github.io \
  --old https://kimgranlund.github.io/nowind/ \
  --http \
  --page site/docs/c-button.html \
  --title 'NOWIND · Runtime CSS for Agents and Generative UI' \
  --tag \
  --sitemap sitemap.xml \
  --expected 167 \
  --all \
  --noindex site/playground/studio/canvas.html \
  --noindex packages/nowind-ui/examples/app-frame.html \
  --noindex packages/nowind-ui/examples/dashboard.html \
  --noindex packages/nowind-ui/examples/form.html \
  --noindex packages/nowind-ui/examples/report.html \
  --noindex packages/nowind-ui/examples/settings.html
```

Keep project-specific values in this example and the tests. For another project derive all of them afresh.
