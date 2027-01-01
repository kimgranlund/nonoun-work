# Square tiles

A square changes the relationship between the subject and its surroundings. Imagine the tile on its own in a feed, then beside its neighbors. What should a viewer recognize before reading a single word? Keep that gesture big enough to survive a thumbnail.

Recompose from source. A landscape split might become a stack, a tight detail or a single uninterrupted field. Preserve circles, mark proportions, text size and control geometry. When a whole UI shrinks beyond recognition, choose the decisive state and give it the space. Look for collisions at the edges of the frame, including the extremes of a bounce.

Let the still be the strongest moment of the loop. Let the motion reveal something about the subject. A quiet loop can carry more information than a fast one. See [Thinking in motion](motion.md#thinking-in-motion). Check the sequence as a grid so neighboring tiles can breathe.

Optional studies: compare the [Element Capture square pairs](element-capture/index.md#square-tiles) with their wide counterparts. Watch how Reflow keeps one piece selected as the grid changes shape.

Compare [Element Capture portfolio 10](element-capture/index.md#portfolio-sequence) across ratios. The square turns the reading direction down so the same four rows remain visible. See [Maison 04](maison/index.md) for a wide sequence that turns into a series of cuts in a square. Compare [NOISE 09](noise/index.md) for a dense interface where a moving cable guides the eye.

## Delivering the pair

For each requested pair, deliver a square PNG and a matching silent looping MP4 with a shared numbered stem. Default to 1080 × 1080 pixels and 30 fps. Adapt size, duration, frame rate and format to the brief. Preserve a separate wide composition when delivering both ratios. Never stretch a widescreen export to make a square.

In a web overview, use the PNG as the poster, let the viewer start and pause playback, and show the still first for reduced motion. Keep controls outside the art. Verify decoded sizes, subject visibility, the poster match and the last-to-first transition. A player or a motion note alone does not fulfill a request for a rendered animation.

## Optional canvas exporter

Use the project's renderer if available. For stills alone, export the chosen pose as a PNG. For a pair, [export-tile.mjs](../scripts/export-tile.mjs) needs Node.js, Playwright or @playwright/test in the working project, Chromium able to open local files, and FFmpeg with libx264 on PATH or set via FFMPEG.

Save a trusted, self-contained scene as `scene.html` in that project. This small test draws a rising block. Replace it with your artwork. Set equal, positive, even canvas dimensions in pixels.

```html
<canvas id="tile" width="360" height="360"></canvas>
<script>
const ctx = document.querySelector('#tile').getContext('2d')
window.drawTile = phase => {
  ctx.fillStyle = '#fff0ce'
  ctx.fillRect(0, 0, 360, 360)
  ctx.fillStyle = '#7d2025'
  ctx.fillRect(80, 160 - 60 * Math.cos(2 * Math.PI * phase), 200, 120)
}
</script>
```

Redraw the whole opaque frame for each phase from 0 up to but excluding 1. Await fonts and images. Return smoothly to the start without duplicating it. At least two sampled frames must differ.

Run from that project. Replace `./ui-style-frames` with the path to the skill folder. Choose a fresh stem for each pair. Existing PNG or MP4 files block the export.

```sh
node "./ui-style-frames/scripts/export-tile.mjs" scene.html output/01-focus 3 30 0
```

This writes `output/01-focus.png` and `output/01-focus.mp4`. The last arguments are seconds, whole fps and poster index. Round seconds times fps to the nearest frame (at least two frames). Here the poster can be frame 0 through 89.
