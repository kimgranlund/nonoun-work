# A value in its places

A value can be right by itself and wrong in its place, such as a heading cut off in a card. Give a field `places` when
the project has a place with limited room for it: each has a `label`, its `width` in px and the `lines` the text has
there. All of them change while the reader types, chooses or approves. Under each the page says `Fits`, or names the part
that is cut off.

```
"templates": { "card": { "html": "<article><h3 data-value></h3></article>",
                         "css": "h3 { margin: 12px; font: 600 16px/20px sans-serif; height: 40px; overflow: hidden }" } },
"places": [ { "label": "Page title", "width": 320, "lines": 1 },
            { "label": "Card in the list", "width": 160, "lines": 2, "template": "card" } ]
```

- `templates` stands at the root of the spec, `places` in the field. A template is a piece of the project's own markup
  and styles, with `data-value` on the one element that takes the text. Copy it from the project; do not redraw it.
  Inside an element such as `template` or `textarea` it is no element: the build refuses that, and where it cannot see
  it the place says that the template has no element for the text.
- Without a template the text stands in a plain frame in the worksheet's own type, so its `Fits` is a rough answer.
- A template is plain HTML and CSS. The build checks for script elements and event handlers, links to resources
  in `src`, `srcset`, `poster`, `background`, `ping` and SVG `image` or `use` references, and CSS `@import`,
  `url()` and quoted images in `image-set()`. Use `href="#part"` for a local SVG fragment. An ordinary link is
  allowed but cannot be followed. The build checks the source text and can miss other spellings. The closed
  frame blocks scripts and outside loads independently. Put the project's font in as a
  `data:` URL in the template's `css`: without it the text is measured in another type.
- The frame is white in both themes; for a dark look add a second template. It shows at most 600 px of height.
- Some hosts let a page see no frame of its own. A template place then says that it cannot be shown there, and the
  reader opens the file in a browser window. A plain frame works everywhere. Not tried inside a published Artifact.
- Where the project has its own check of lengths, run that too and say what it found.
- `constraints.enum` values appear beside the candidates; one that a candidate or seed already holds is not offered
  twice. A spec that had an `enum` before gets these choices too.

The page does not look at the project's real page, at other widths than the ones you name, or at text that is there but
hard to see. Say so in the reply, and name the templates that came without their font.
