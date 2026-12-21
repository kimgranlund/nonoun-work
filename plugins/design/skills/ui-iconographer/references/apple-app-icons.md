# Drawing Apple app icons

An app icon identifies a product across the Home Screen, search results, notifications and the store. Start with the product’s approved identity and its most memorable shape. The [Apple Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/app-icons) are the authority for the platform requirements below. Check the current [production templates](https://developer.apple.com/design/resources/) and the target Xcode version before delivery.

## Pick the canvas and authoring path

| Target | Design canvas in pixels | System mask | Layered workflow and risk |
|---|---:|---|---|
| iOS, iPadOS, macOS | 1024 × 1024 | Rounded square | Icon Composer background and one or more foreground layers. Check glass highlights and appearance changes. |
| watchOS | 1088 × 1088 | Circle | Icon Composer. Protect diagonal tips and lighten very dark backgrounds so the edge reads on the display. |
| visionOS | 1024 × 1024 | Circle | Xcode asset catalogue with background and one or two foreground layers. Upper alpha affects relief. Check expansion, shadows and occlusion. |
| tvOS | 800 × 480 | Rounded landscape rectangle | Xcode image stack with two to five layers in total. Inspect motion at full focus. The foreground can crop more than the background. |

These are master canvases from [Apple’s specifications](https://developer.apple.com/design/human-interface-guidelines/app-icons#Specifications). Confirm required assets for the deployment targets in [Xcode](https://developer.apple.com/documentation/xcode/configuring-your-app-icon). Use the template for each platform. A rounded CSS rectangle cannot reproduce Apple’s exact corners. On TV, safe margins depend on depth, size and motion. Avoid prescribing a fixed percentage.

## Compose the drawing

1. **Reduce.** Sketch the identity in a single silhouette. Compare it at the smallest destination beside unrelated apps, with the label hidden. Prefer a few strong masses, distinctive contours and open channels. Avoid a screenshot, a detailed photograph, fine lettering, a replica of Apple hardware or a copied interface control. Keep text rare and essential, such as a recognisable initial. Check localisation.
2. **Fit.** Begin with the template centre and principal keylines. Compare apparent weight after masking, especially across diagonal corners. Rebalance the main mass if a small protrusion pushes the bounding box off centre. Record the change for each platform. Keep a common gesture across versions.
3. **Separate.** Give each layer a job. Fill the background to every edge with opaque colour. Keep unused foreground space transparent and outlines crisp. Build complete shapes behind overlaps so movement cannot expose a seam. Keep the source canvas unmasked. Leave exterior rounding, shadows, glints, blur and glass treatment to the renderer. A painted bevel or shadow can fight the moving light.
4. **Prepare.** Keep editable originals. Export scalable foreground shapes as SVG or PDF with strokes and type converted to filled paths. Use PNG for raster effects that need it. Check alpha, registration and the colour profile. Use sRGB across targets, Gray Gamma 2.2 for grayscale or Display P3 where supported. Apple excludes visionOS from the P3 list for app icons.
5. **Assemble for iPhone, iPad, Mac or Watch.** In [Icon Composer](https://developer.apple.com/icon-composer/), define the background and bring in the foreground artwork. Group parts that need to read as one surface. Test opacity, highlights and depth against plain shapes first. With a flat image, automatic separation can miss fine strokes and lettering. A layered file gives explicit control. Follow the [Xcode integration steps](https://developer.apple.com/documentation/xcode/creating-your-app-icon-using-icon-composer) for the resulting `.icon` file. Check the active target and the result on earlier systems before replacing existing assets.
6. **Assemble for TV or Vision Pro.** Build the [image stack in Xcode](https://developer.apple.com/documentation/xcode/configuring-your-app-icon#Configure-the-layers-of-an-image-stack). Supply each layer in its own image well. If using Parallax Previewer, import `.lsr` for tvOS or `.xlsr` for visionOS. For distribution, fill the separate tvOS **App Icon – App Store** stack in **App Icon & Top Shelf Image**. The visionOS store image comes from its app icon stack.

## Proof each platform

- **iPhone, iPad and Mac.** Inspect Default, Dark and Mono in Composer. Check the resulting default, dark, clear light, clear dark, tinted light and tinted dark appearances. The system can derive missing treatments. Keep the symbol recognisable when colour disappears, the background changes and highlights move. Treat alternate app identities as a separate product choice.
- **Watch.** Compare on a black display, including small views. If the tip collides with the mask, shorten it or move the main object inward. Check the resulting visual centre.
- **Vision Pro.** Inspect the system depth effect. Avoid a false hole in the back plane. Check that transparent foreground details produce intentional relief and that the layers separate cleanly when viewed.
- **Apple TV.** Recompose for the wide field. Check all focus extremes using the target preview. Keep essential text, if any, on the front plane, inside its moving safe area.
- **Handoff.** Record source revision, template and tool versions, target OS range, canvas, unmasked layer order, colour profile and appearance overrides. Supply editable sources, the appropriate platform asset, and labelled proofs. Report exactly which previews or devices ran. A static mask study cannot establish lighting, motion or release readiness.

## Worked study · portable radio

Open the [grid study](grid-and-size.md#inspect-the-examples) and jump to **App icons**. The following are design choices for this subject.

- Remove the skyline, grille holes, labels and feet. Preserve the sloping aerial and the large speaker beside a smaller dial. Compare the negative space above the case against the space below it.
- Inspect three planes. The red field reaches the edges. A single dark case includes the aerial. The pale speaker, dial and scale share a foreground plane. Switch off the face to test the silhouette. Switch off the mask to check for baked corners.
- Compare the circular crop and the wide composition. The drawing is centred again in the TV field. Watch and Vision Pro share a silhouette preview but use different master sizes and authoring paths. Grey behind an isolated layer indicates transparent space.

The HTML demonstrates composition only. It supplies neither production masks nor simulated system effects.

## Native exports from Icon Composer

For a layered `.icon` document on macOS, prefer real renditions over CSS simulations. Use the [Icon Composer](https://developer.apple.com/icon-composer/) export controls, or check the local renderer’s help first. The following example was tested with Icon Composer 27.3 bundled with Xcode. The available executables and options can vary. In that installation, `xcrun ictool` resolved to a different executable that rejected the export flag.

```sh
renderer="$(xcode-select -p)/../Applications/Icon Composer.app/Contents/Executables/ictool"
"$renderer" --help
# After confirming the flags, substitute the actual document path.
out=$(mktemp -d)
"$renderer" ./Example.icon --export-image --output-file "$out/default.png" \
  --platform iOS --rendition Default --width 64 --height 64 --scale 2
sips -g pixelWidth -g pixelHeight "$out/default.png"
```

- This command produces 128 × 128 pixels for a 64-point sample. Show it in a 64 CSS px square at 100% browser zoom as a comparison, then show a separate large export. Leave the exported alpha and mask intact. Confirm file dimensions and inspect visible content before labelling the preview.
- Compare `Default`, `Dark`, `ClearLight`, `ClearDark`, `TintedLight` and `TintedDark` at each size. For a repeatable tint, record the renderer parameters, for example `--tint-color 0.62 --tint-strength 0.65`. Use `--platform watchOS --rendition Default` to inspect circular framing for a supported document. Keep platform master dimensions separate from sample dimensions.
- If a dark foreground disappears in clear or tinted views, adjust Mono layer fills in Composer. Retain a light silhouette and separate secondary tones. Inspect the new renders, especially where one layer crosses another or a hole exposes the backing. Verify front-to-back order on the composite. Check circular crops independently.
- Keep the original artwork beside the renders and record the renderer version. Confirm the selected design on target hardware before release. Where native rendering is unavailable, state which crops or effects were approximated.
