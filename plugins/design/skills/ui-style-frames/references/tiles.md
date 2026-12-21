# Square tiles

A square changes the relationship between the subject and its surroundings. Imagine the tile on its own in a feed, then beside its neighbors. What should a viewer recognize before reading a single word? Keep that gesture big enough to survive a thumbnail.

Recompose from source. A landscape split might become a stack, a tight detail or a single uninterrupted field. Preserve circles, mark proportions, text size and control geometry. When a whole UI shrinks beyond recognition, choose the decisive state and give it the space. Look for collisions at the edges of the frame, including the extremes of a bounce.

Let the still be the strongest moment of the loop. Let the motion reveal something about the subject. A quiet loop can carry more information than a fast one. See [Thinking in motion](motion.md#thinking-in-motion). Check the sequence as a grid so neighboring tiles can breathe.

Compare the [Element Capture square pairs](element-capture/index.md#square-tiles) with their wide counterparts. Watch how Reflow keeps one piece selected as the grid changes shape.

Compare [Element Capture portfolio 10](element-capture/index.md#portfolio-sequence) across ratios. The square turns the reading direction down so the same four rows remain visible. See [Maison 04](maison/index.md) for a wide sequence that turns into a series of cuts in a square. Compare [NOISE 09](noise/index.md) for a dense interface where a moving cable guides the eye.

## Delivering the pair

For each requested pair, deliver a square PNG and a matching silent looping MP4 with a shared numbered stem. Default to 1080 × 1080 pixels and 30 fps. Adapt size, duration, frame rate and format to the brief. Preserve a separate wide composition when delivering both ratios. Never stretch a widescreen export to make a square.

In a web overview, use the PNG as the poster, let the viewer start and pause playback, and show the still first for reduced motion. Keep controls outside the art. Verify decoded sizes, subject visibility, the poster match and the last-to-first transition. A player or a motion note alone does not fulfill a request for a rendered animation.

## Optional canvas exporter

Use the project's renderer when available. For original canvas artwork, [export-tile.mjs](../scripts/export-tile.mjs) renders a pair from a trusted local HTML file. It needs Node, Playwright with Chromium in the working project, and FFmpeg with libx264 on PATH or named by the FFMPEG environment variable. The helper also accepts @playwright/test. Run from the project containing those dependencies.

Create a self-contained page with a square canvas identified by id="tile". Set its intrinsic width and height to the output dimensions. Paint an opaque background. Define window.drawTile(phase) to draw a complete frame deterministically, awaiting images and fonts as needed. Phase runs from zero up to but excluding one. Use a cycle that returns to the opening pose without duplicating the endpoint. Choose a resolved first frame or pass a poster frame index.

```sh
node /path/to/ui-style-frames/scripts/export-tile.mjs scene.html output/01-focus 3 30 0
```

The arguments after the output stem are seconds, fps and a zero-based poster frame. Use a fresh stem. Each run keeps the source untouched. Use a dedicated still renderer for still-only requests.
