# The builder as one file

For a project that builds worksheets without the plugin, such as in its own scripts or in CI. `fill-worksheet.mjs` holds
`scripts/build.mjs` and `scripts/reconcile.mjs` with everything they read. It needs only Node and loads nothing.

A GitHub release `v1.0.N` of `kimgranlund/nonoun-work` carries it beside its SHA-256. Older releases do not have it: take
one whose [page](https://github.com/kimgranlund/nonoun-work/releases) lists `fill-worksheet.mjs`.

## Take a fixed version

First look for a copy the project already has, and for its own way to pin a download. Use that where there is one.

Name the release, never "latest". The file runs only when its sum matches:

```sh
curl -fsSLO https://github.com/kimgranlund/nonoun-work/releases/download/v1.0.N/fill-worksheet.mjs &&
curl -fsSLO https://github.com/kimgranlund/nonoun-work/releases/download/v1.0.N/fill-worksheet.mjs.sha256 &&
shasum -a 256 -c fill-worksheet.mjs.sha256 &&
node fill-worksheet.mjs --version
```

Commit `fill-worksheet.mjs.sha256` with the release's name in the commit message. From then on the project's own sum
decides, also when the file is fetched again: do not fetch the sum again with it. Where `shasum` is missing,
`sha256sum -c` reads the same file.

## Use it

Check the sum before each run:

```sh
shasum -a 256 -c fill-worksheet.mjs.sha256 &&
node fill-worksheet.mjs build worksheet.json page.html &&
node fill-worksheet.mjs reconcile --table worksheet.json feedback.round-1.json
```

`build` and `reconcile` take the same arguments and print the same as the two scripts, `--record` too. The skill's other
steps hold unchanged: save the paste as it came, show the table, write after a yes.

For a newer version, fetch both files of that release, read what changed in the design plugin's changelog, and commit the new sum.

## What the sum does not say

The first fetch takes the file and the sum from the same place, so it finds a damaged download, not a release that
someone replaced. The committed sum finds a later replacement. Neither looks at what the file does. Say so when you
report that the sum matched.
