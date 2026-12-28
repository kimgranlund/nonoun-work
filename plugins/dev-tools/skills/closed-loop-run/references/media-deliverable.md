# Worked example: a deliverable with media

A list of files that exist says nothing about what the reader sees. The path can be right while the image is an error page, the poster is missing, or the viewer refuses every file beside the page. This example adds media to [the offline deliverable](verification-ladder.md#worked-example-a-deliverable-meant-to-run-offline-after-it-is-moved): list each source with its preview, then open every preview the way the reader will.

## List sources and previews (V0)

One row per item, written from the build's inputs and never from the finished page. The bundle here is synthetic: a review page, `overview.html`, with everything embedded in it.

| Kind | Source | Preview | Class | Preview works |
|---|---|---|---|---|
| Image | `photo.png` | embedded thumbnail | public | anywhere |
| Gallery proof | `proof-01.png` | embedded thumbnail, link to full size | private proof | thumbnail anywhere, full size in the checkout |
| Slide deck | `deck.html` | link | public | in the checkout |
| Storyboard | `board.html` | link | private proof | in the checkout |
| Captions | `film.en.vtt` | embedded track | public | anywhere |
| Poster | `poster.png` | embedded | public | anywhere |
| Film | `film.mp4`, 6 s | embedded player | approved original | anywhere |

Record a SHA-256 for every file, the length of every film, and the number of slides, storyboard frames and caption cues. Those numbers are the expected results below.

Keep the three classes apart:

- **Public:** may be published. Check that the public folder holds these and nothing else.
- **Private proof:** made for review. A page that embeds one is private as a whole, also when its other files are public.
- **Approved original:** the exact bytes someone approved. A proof rendered again is not that file, even when it looks the same. Compare the hash with the approved one.

## Open it under the reader's conditions (V3)

| Condition | How | Proves |
|---|---|---|
| Offline | network off, page opened from disk | nothing comes from a server |
| Alone | copy only the page to an empty folder | everything it shows is inside it |
| Neighbours refused | the files stay where they are and the browser refuses each request for one | what a restricted viewer shows |
| In the checkout | the page in its normal place | the full-size previews and links |

Refusing only media, while scripts and styles load, is a condition of its own: the page looks alive and its pictures are broken. Always run a control, a page with linked files that must fail when they are refused. With Playwright's `page.route` on pages from disk, Chromium refused all of them, WebKit still played the film, and Firefox refused nothing and stayed green. When the control does not fail, use the Alone condition.

Run this in the page, for example with Playwright's `page.evaluate`. On a page that shows one film at a time, select each film and run it again.

```js
async () => {
  const wait = (ms) => new Promise((done) => setTimeout(done, ms))
  const name = (src) => (src.startsWith('data:') ? 'embedded' : src.split('/').pop())
  const decodes = async (src) => {
    const image = new Image()
    image.src = src
    try { await image.decode(); return image.naturalWidth > 0 } catch { return false }
  }
  const frames = (film) => film.getVideoPlaybackQuality().totalVideoFrames
  const until = async (test) => {
    for (let i = 0; i < 50 && !test(); i++) await wait(100)
    return test()
  }
  const plays = async (film, from) => {
    try {
      if (from) film.currentTime = from
      if (!(await until(() => !film.seeking))) return false
      const before = frames(film)
      await Promise.race([film.play(), wait(5000)])
      return await until(() => film.currentTime > from + 0.5 && frames(film) > before + 5)
    } catch { return false } finally { film.pause() }
  }
  const badImages = []
  for (const image of document.images) {
    const src = image.currentSrc || image.src
    if (!(await decodes(src))) badImages.push(name(src))
  }
  const films = []
  for (const film of document.querySelectorAll('video')) {
    film.muted = true
    const poster = film.poster ? await decodes(film.poster) : 'none'
    const start = await plays(film, 0)
    const end = start && (await plays(film, Math.max(0, film.duration - 1.5)))
    for (const track of film.textTracks) track.mode = 'hidden'
    await wait(500)
    const cues = Array.from(film.textTracks, (track) => track.cues?.length ?? 0)
    const seconds = Math.round(film.duration * 10) / 10
    films.push({ film: name(film.currentSrc || film.src), poster, start, end, seconds, cues })
  }
  return { images: document.images.length, badImages, films }
}
```

| Kind | Passes when |
|---|---|
| Image, gallery proof | `badImages` is empty, the count matches the list, and the file's hash matches |
| Poster | `poster` is `true`. A broken poster raises no error on the film, so load it as an image |
| Film | `start` and `end` are `true` and `seconds` matches the list. The clock must move and new frames must be decoded; a `play` event proves neither |
| Captions | `cues` matches the list. Chromium does not load a caption file from beside a page opened from disk, so embed it as a `data:` URL |
| Slide deck | step through every slide, decode its image, and count the different slides |
| Storyboard | every frame decodes, the count matches, and its play control moves the position |

Decoding has a limit: an image cut off halfway still decodes. Only the hash finds it. A cut film can also pass: a recording in fragments just gets shorter, so compare `seconds`, or the hash.

One exception to the ladder's rule that a failed request fails: Chromium may log a cancelled request (`net::ERR_ABORTED`) for a film that plays. Judge a film by `start` and `end`, and still count any other failure.

## Say which links need the checkout

Collect every link from the page, after selecting each item, and resolve it twice: in the checkout and in the copy that stands alone. A link that resolves only in the checkout is marked so on the page and in the handoff, for example "Full size: needs the checkout". Then open the targets in the checkout with the checks above. That the target exists is not enough there either.

## Faults to inject

Each on its own copy, then the good build again. Observed with the check above (Chromium 153, Firefox 155 and WebKit 26.6 from Playwright 1.63, macOS):

| Build | File exists | Hash matches | What the check says |
|---|---|---|---|
| Good, linked files (also after the faults) | yes | yes | all pass; captions 0 of 2 cues in Chromium |
| Good, everything embedded, neighbours refused or absent | yes | yes | all pass, 2 cues in all three |
| Linked files, neighbours refused | yes | yes | Chromium: all fail. WebKit: only the film passes. Firefox: nothing was refused, all pass |
| Linked files, page alone in a folder | no | no | all fail in all three |
| Image is random bytes, empty, or an error page saved as `.png` | yes | no | image fails |
| Image cut off halfway | yes | no | **image passes** |
| Poster is an error page, or absent | yes, or no | no | `poster` is `false`, the film still plays |
| Clip absent | no | no | `start` and `end` are `false`, the poster still shows |
| Clip cut to 40 percent, recorded in fragments | yes | no | **film passes**; `seconds` is 2.8 or 3 instead of 6. Firefox reads about 1 for the whole clip too, so only the hash helps there |

Not covered: a deck or storyboard in PDF or an office format, which has to be opened in its own viewer; sound; a real mail, chat or document viewer. A browser that refuses requests only stands in for one. Name the real viewer and list it as unverified until someone has opened the page there.
