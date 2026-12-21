# Worked example • Element Capture

The [public workflow](https://kimgranlund.github.io/element-capture/support.html) moves a web component into an editor. These are project decisions and regression cases. Choose new limits and browser support for each product.

For the receiving side, `dev-tools:figma-plugin` covers native layer construction, Desktop measurements and Undo in `references/element-capture.md`.

## Follow one card

Start on a synthetic dashboard in Chrome. Invoke the picker, click the revenue total, move to the parent card and choose Copy for Figma. Paste the captured JSON into the importer. Create the layers, edit the total, remove the chart and undo. A reviewer without the editor can inspect the JSON in a text editor and compare a PNG independently.

| Requested result | Data path | Acceptance check |
| --- | --- | --- |
| Edit the total | Selected element → versioned JSON → importer | Text editable, raster chart identified, old files open |
| Share a picture | Visible area → frozen PNG → clipboard or download | Preview a red target, change it to blue, both outputs stay red |
| Reuse artwork | Supported vector geometry → SVG | Paths survive and embedded raster parts remain labeled |
| Reuse static appearance | Inline HTML or HTML with scoped CSS → fragment or single offline file | Neighbor styles unchanged, no page scripts, handlers or form values |

## Decisions worth carrying forward

- The installed picker initially offered fewer formats than the playground. Share the producer and prove each promise from the shipped action. The project used WXT, TypeScript and React with a worker, an injected picker, a session reducer and shared encoding packages.
- Invocation used `activeTab` and `scripting`. Storage remembered a format. Optional HTTP and HTTPS patterns allowed a request for the specific embedded site. The worker cropped the viewport before returning a Blob. [Structured clone messaging](https://developer.chrome.com/blog/structured-clone-messaging) with `"message_serialization": "structured_clone"` explained this build's Chrome 148 floor.
- A blank 800 × 655 frame already had no children or artwork in the file. The visible content lived in another document. Check extraction before changing importer drawing. Test two siblings with identical URLs and a navigation during consent.
- A 38 px button grew to 40 px when the destination counted the border twice. Compare border-box dimensions and stroke placement once. Verify real fonts, layout after resizing and child removal in the destination.
- Bound v1 input separately by size, layers and nesting. This project used 8 MiB, 500 layers and 32 levels. Do not inherit those limits without measuring the new use case.
- A long identifier widened the panel. A shrinking label column and stable feedback row kept Copy stationary. Compact controls used 14 px glyphs, 20 px slots and 32 px buttons. The public demo used a 48 px context with the same token roles.
- A 36 px management card needed 72 device pixels on a tested Retina display. Chrome enlarged a 48 px asset. The team adjusted the general icon map to select 128 px artwork and retained 48 px toolbar artwork separately. Verify actual selection before applying that workaround.
- The manifest summary gained HTML export while the long listing still described older formats. Compare manifest, listing, examples and signed-out pages independently. A dashboard authentication failure leaves that edit pending.
