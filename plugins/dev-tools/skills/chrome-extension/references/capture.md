# Capture and export

## Select the data deliberately

Ask what the recipient needs to do. A region identifies visible pixels. A DOM selection can also yield text, structure or vectors. A screenshot can include overlaid messages, form values and unrelated pixels. DOM traversal can include content outside the viewport. Tell users which data is included. Provide an explicit choice when a fallback would read different data. Clear consent when the target changes. A refusal must leave the clipboard and saved files untouched.

Keep selection, measurement, encoding and delivery separate. A useful model for pixels is picking → selected → capturing → frozen preview → copy or save. Capture failure keeps a retryable selection. Delivery failure keeps the preview. Repeated delivery uses the frozen bytes.

## Get the intended pixels

1. Bind a job to session revision, tab, window, frame, document, viewport, scroll and target bounds. [captureVisibleTab](https://developer.chrome.com/docs/extensions/reference/api/tabs#method-captureVisibleTab) captures the active tab in the given window. Recheck before and after. Observe intervening switches, detachments, navigation and geometry changes so a switch away and back invalidates the job.
2. Hide overlays without reflow. Wait for paint with a deadline, measure again and cancel on mismatch. Restore the UI in cleanup even if decoding fails. Handle visual viewport offsets and scale explicitly or reject unsupported pinch zoom.
3. Coordinate starts across requests. Enforce [Chrome's capture rate](https://developer.chrome.com/docs/extensions/reference/api/tabs#property-MAX_CAPTURE_VISIBLE_TAB_CALLS_PER_SECOND) of two calls per second at dispatch. Treat a browser rate error as retryable. Bound memory, dimensions and output bytes before expensive work. Reuse an authorized capture for multiple eligible crops of the same snapshot.
4. Use a viewport-relative rectangle in **top-level CSS pixels**. Project nested frame coordinates through each frame's viewport, borders, transforms and clips first. Reject unsupported transforms. Clip to the visible viewport. For a normal unzoomed visual viewport use the decoded bitmap and layout viewport as follows.

```js
const sx = bitmap.width / innerWidth
const sy = bitmap.height / innerHeight
const left = Math.floor(Math.max(0, rect.left) * sx)
const top = Math.floor(Math.max(0, rect.top) * sy)
const right = Math.ceil(Math.min(innerWidth, rect.right) * sx)
const bottom = Math.ceil(Math.min(innerHeight, rect.bottom) * sy)
```

Validate finite inputs and positive viewport dimensions first. Clamp final bounds to the bitmap and reject zero or negative intersections. Do not add page scroll to a viewport-relative rectangle. Measure both axes even if the page reports DPR 2. A 200 × 100 CSS box aligned to integer edges at measured scale 2 produces 400 × 200 pixels.

5. Keep the full viewport inside the privileged capture path. Send only the authorized crop. Release bitmap resources, temporary URLs and stale buffers. Confirm actual clipboard completion before saying “Copied”. A browser accepting a download proves it started. Offer Save if copying fails.

## Preserve meaning across formats

- Identify an embedded target by parent, actual origin and window slot, then bind to one current document ID. Matching a URL can confuse identical siblings. Reject ambiguity, changed documents, inaccessible inner data and empty output. For a host messaging protocol see [embedded frames](embedded-frames.md).
- Give serialized data a version and stable diagnostic codes. Validate at both boundaries. Bound bytes, depth, node count, text length and decoded pixels independently. Carry optional fields through collection, conversion, preview and creation. Retest old files and new captures.
- Preserve painted wrappers, names, clipping, separate corners, backgrounds, text runs and border geometry. Flatten a wrapper only after a resize and removal test. Label rasterized content and omissions. Treat asset URLs as untrusted. For offline extraction, prefer embedded data and verified local resources, with no surprise network retries.
- For static HTML or SVG, reconstruct from allowlisted data. Escape text and attributes and validate CSS and URL values. Omit active content, handlers, form values, remote references and original page selectors. Scope rules to a unique root or inline supported styles. Save a self-contained UTF-8 document with a restrictive policy. Open offline and paste the fragment beside unrelated styles. Check network silence and unchanged neighbors.
- Test the final consumer. Edit a label and resize a container in the actual editor. Decode downloaded bytes and read clipboard data independently. Use out-of-bounds colors to expose clipping errors. Change the page after preview and check frozen output. For cache tests use a local server with cacheable and no-store responses, since interception can change cache behavior.
