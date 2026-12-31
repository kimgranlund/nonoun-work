# Pictures for each destination, version 1

`scripts/assets.py` makes favicons, app and store icons, preview cards and video posters from masters that somebody approved. It works offline, and writes a record and a Presence Proof Sheet beside them. [The schema](pictures.schema.json) has every field and type. [The example](../examples/pictures/plan.json) is a complete, invented plan with 13 exports:

```
python3 -B scripts/assets.py examples/pictures/plan.json <new folder>
```

| In the new folder | What it is |
|---|---|
| `public/` | The pictures, with `icons.html` and `icons.webmanifest`, which name each icon with its type and size. Copy the lines you need into the site |
| `exports.json` | The record of each export. Private, because it names sources and people |
| `proof.html` | The proof sheet. Private, for the same reason |

## The plan

The masters lie in the folder of the plan or below it. Copy them there, outside the project.

### `profiles`: what a destination asks for

| Key | What to write |
|---|---|
| `surface` | The place that the sheet simulates: `tab`, `bookmark`, `search`, `touch`, `any`, `maskable`, `store`, `promo`, `social` or `poster` |
| `purpose` | In your words |
| `reference`, `checked` | The page of the destination's owner, and the day you read it |
| `format` | `png`, `ico` or `svg`. Pictures that are no icon are PNG |
| `logical`, `density`, `pixels` | The size in CSS pixels, the pixels for each of them, and the size of the bitmap |
| `safe_area` | The CSS pixels to keep free on each side. If the master of an icon has this margin already, write 0 and say so in `purpose`, or it is added twice |
| `opaque` | `true` where transparency is not wanted |
| `optical` | Icons only: the size in CSS pixels that the drawing must be made for |
| `cuts` | Pictures only: shapes that a surface cuts from the middle, such as `[1, 1]` for a chat |

`optical` is why two masters of 512 x 512 px are not the same. The drawing for a tab has fewer and heavier parts. A tab icon at 32 px for a dense screen still needs the drawing for 16. The wrong one is refused, whatever the size of its file.

### `sources`: the masters

Each has its `file`, `sha256`, `alt`, `audience`, and where its `source`, `rights` and `approval` are recorded. An icon has the `optical` size that it was drawn for. Another picture has its `subject`: left, top, right and bottom of what must stay visible.

- A master with `restricted` is never opened, and an export that uses it is refused.
- A file with another SHA-256 is refused. Ask for approval of the new one first.
- A missing record of rights is refused. A name is not proof of a right: the command cannot check it.
- PNG masters may not be interlaced, have 16 bits of gray or carry a color profile. Take PNGs in sRGB.
- An SVG is copied as it is, so it may hold shapes and gradients only: no script, style sheet, text, comment, or address of another file.

### `exports`: the files to make

The key is the file name. Each names a `profile` and a `source`, and may have:

- `background`, as `#rrggbb`. An opaque icon needs one if its master is transparent.
- `crop`, for a picture that is no icon: left, top, right and bottom in the master. It must have the shape of the export. Nothing is enlarged. The subject must fit in the safe area and in each cut.
- `label`, one line of text: `text`, `font`, `px`, `color`, and `at` for its left and top in the export. It must fit in the same areas as the subject, and is added to the alt text.

Write one export for each crop that you want to control. 1200 x 630 is a common starting point for a card, not a rule: the page of Open Graph gives no size.

### `fonts`

`default` is the font that comes with Pillow. It has the letters of English, but no `é`, `ü` or long dash. For others add a font with its `file`, `sha256`, `audience`, `source` and `rights`, where the license is recorded. A character that the font cannot draw is refused, not drawn as an empty box. So are scripts that join letters or run from right to left, because letters are set one by one.

### `reviews`: what people saw

Three things need a person, and stay `unverified` without a record:

| Key | What it says |
|---|---|
| `native` | Seen on the real surface: a browser tab, a phone, the store |
| `recognition` | Somebody who did not make it said what it shows, without a hint |
| `approval` | The owner approves this file for publishing |

Each has the `sha256` of the exported file, `by`, `on` and `how`. Export first, let the person look, copy the hash from `exports.json` into the plan, and export again into a new folder. A record counts only for the file with that hash, so it ends when the picture changes. One of them never stands for another.

## The record

For each export, `exports.json` has the profile, the master with its hash and rights, the crop and other parameters, the font with its hash and the bounds of the label, and the evidence. `asset` has the fields that `evidence.assets` of [the audit](contract.md) asks for. It has no `approval` until somebody approved the file, so the audit says that it is missing.

## The same bytes again

`--verify` makes everything again in memory and compares:

| Answer | Exit | Meaning |
|---|---|---|
| `SAME` | 0 | Every byte is equal |
| `STALE` | 1 | The files it names were changed, are missing or do not belong there, or the plan was changed |
| `ANOTHER VERSION` | 2 | The files are as they were written, but the tools differ, so nothing more can be said |

For the same bytes these must match: the version of `assets.py`, Pillow, FreeType, zlib, zlib-ng and the system. `made_with` in the record has them. The version of Python is not compared. On 2026-12-30, on one Mac, Pillow 11.3.0 with Python 3.9 and Pillow 12.3.0 with Python 3.10 gave the same pictures for the example. That is an observation, not a promise.

## The proof sheet

It shows each export in the size of its surface, on light and on dark: tabs, bookmarks, home screens, installed apps, a store, a search result, a link preview, the chat cuts and a poster. Every view says that it is a simulation. Large pictures are shown 440 px wide. It cannot show how a browser, a phone or a store draws the file.

## Guidance behind the example

Read on 2026-12-30. The page wins over this list, so read it again for your plan.

| Page | What the example takes from it |
|---|---|
| [Favicon in Google Search](https://developers.google.com/search/docs/appearance/favicon-in-search) | Square, better larger than 48 px, a stable address. SVG is not in its list of formats, so keep a PNG or ICO beside it |
| [Links in HTML](https://html.spec.whatwg.org/multipage/links.html) | `sizes` in pixels of the bitmap, `any` for SVG |
| [Web app manifest](https://www.w3.org/TR/appmanifest/) | `any` and `maskable`. The safe zone is a circle with a radius of 40 % of the width |
| [Install criteria](https://web.dev/articles/install-criteria) | Icons with 192 and 512 px |
| [Icons for web apps on iPhone](https://developer.apple.com/library/archive/documentation/AppleApplications/Reference/SafariWebContent/ConfiguringWebApplications/ConfiguringWebApplications.html) | 180 px. The page is old and says nothing about transparency: the opaque background is a choice of the example |
| [Chrome Web Store images](https://developer.chrome.com/docs/webstore/images) | 128 px with 16 px of margin, and a promotion of 440 x 280 |
| [Open Graph](https://ogp.me/) | A picture should have alt text. No size |
| [Video in HTML](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/video) | `poster` is a picture for the time before the video plays. Its size is a choice of the example |

## Tests

From the skill's folder, with a Python that has Pillow: `python3 -B -m unittest discover -s tests/pictures`. Without Pillow they say `NOT RUN` and count as skipped, never as passed. Tried with Pillow 11.3.0 and 12.3.0, and on 2026-12-31 with 10.1.0 on Python 3.9.6: all 55 tests passed, and an export checked with `--verify` was the `SAME`. 9 of the 13 pictures of the example had other bytes than with 11.3.0, so keep one version of Pillow for one set. 10.1 is the lower limit because the default font got a size there.
