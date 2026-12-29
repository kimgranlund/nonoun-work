# What each source proves, and how to read it

Read a page once, signed out, and note the day. The commands were run on 2026-12-29. Stores change their pages, so what you see on the page wins over this text.

| Source | Proves | Does not prove |
|---|---|---|
| Source revision | What the next build would hold | That anything was built, submitted or released, even with the same version |
| Build inputs | What went into one artifact | That this artifact was submitted |
| Kept archive and its hash | Which bytes you have | That these bytes were submitted |
| Receipt | That a version was handed in, on that day | Approval, or that it is public |
| Dashboard, from a dated note | What the store said on that day | What a signed-out person gets |
| Public page | What was offered on that day | Which archive or revision it came from |
| The project's own site | What the project says | Anything about the store |

## Chrome Web Store

Open the listing in a private window. Under Details it names the version and the day of the last update. The answer that browsers ask for when they look for updates has the version too:

```
curl "https://clients2.google.com/service/update2/crx?response=updatecheck&acceptformat=crx3&prodversion=148.0.0.0&x=id%3D<ITEM_ID>%26uc"
```

It names `version`, `size` and `hash_sha256`. That hash belongs to the file the store serves. The store adds a header and a `_metadata/` folder to the upload, so the hash never matches the hash of your ZIP. Leave it out of the record. To compare the two, unpack both and compare them file by file without `_metadata/`.

While an update waits for review, [the older version stays public](https://developer.chrome.com/docs/webstore/update).

## Figma Community

The listing's address is in its Share section: `https://www.figma.com/community/plugin/<ID>/<name>`. The search page refused a script on that day, so ask for the address, open it in a private window and note what it offers. A plugin handed in for the first time moves to the publisher's "Published" section with the badge ["In review"](https://help.figma.com/hc/en-us/articles/360042293394-Publish-plugins-to-the-Figma-Community), and gets a "Published" badge once it is approved. The section alone proves nothing: with the first badge, write `in review`.

An `id` in `manifest.json` proves nothing about a listing.

## GitHub release

```
curl https://api.github.com/repos/<owner>/<repo>/releases/latest
git rev-parse "<tag>^{commit}"
```

The release and the commit of its tag are the receipt, `published_at` its day. Each file of the release has a `digest`, a SHA-256: compare it with your archive. A release without files has no artifact to compare. A private repository answers 404, the same as one that does not exist.

## npm

```
curl https://registry.npmjs.org/<package>
curl -O https://registry.npmjs.org/<package>/-/<name>-<version>.tgz
openssl dgst -sha512 <name>-<version>.tgz
```

`dist-tags.latest` is the public version. `versions[<version>]` has the receipt: `gitHead` is the revision, and `dist.integrity` is the hash in base64. In the record write it in hex:

```
node -p '"sha512:" + Buffer.from(process.argv[1].slice(7), "base64").toString("hex")' "<integrity>"
```

Hash your archive with SHA-512 as well, because two kinds of hash cannot be compared. Then compare the build inputs at `gitHead` with today's source. The version can be the same while the files are not.

## A website

The deployment is the receipt. For GitHub Pages, `https://api.github.com/repos/<owner>/<repo>/deployments?environment=github-pages` names its revision and time. Compare the page itself with the build output when the repository keeps it.

## Links, pictures and support pages

Follow every address signed out: `curl -sS -L -o /dev/null -w "%{http_code}\n" <address>`. 404 and 410 mean broken. Any other answer than 200 means that you do not know. Then read the page, because an answer of 200 can come from a page about something else. Look also at old release texts and at what one store's listing says about another product.

## A timeline

Collect dated records: release notes, "updated" on a listing, the days of a registry, deployments, commits of a public support repository. Write one line for each, oldest first:

| Day | Channel | Event | Recorded by | Kind |
|---|---|---|---|---|
| 2026-06-01 | Extension store | 1.4.0 submitted | release notes on the project's site | the project says so |
| 2026-06-04 | Extension store | 1.4.0 updated | store listing | the store shows it |

Keep the two kinds apart. "Published" in the project's release notes is a claim until the store shows it. A listing shows only its latest version, so the days of older ones stay the project's word. A gap is a line of its own, with the step that would fill it.
