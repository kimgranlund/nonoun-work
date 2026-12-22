# Embedded app

1. From the host's documentation and its real frame tree, write down which window sends each reply, the exact origins, the sandbox flags, the fields, and the id that ties a reply to a request. A host may put a frame between itself and the app, so the sender may not be `window.parent`.
2. Check that the app accepts a reply only when, in this order, the sender is the one declared window, the origin is equal and not merely similar, the shape is valid, and the id names a request still pending. A malformed reply leaves the request pending; a valid one is consumed once. A sandboxed frame has the origin `"null"`, so sender and id carry the check there.
3. Try a sibling frame, a lookalike origin, a malformed reply, a wrong id, a replay and a reply after dismissal. Each must be rejected.
4. Check the size limits, focus back on the opener after dismissal, shortcuts that do not reach both sides, the theme, a missing capability reported as missing, and teardown.
5. Report the fixture run and the installed host apart. In the host, open the app from its own entry point, record the frame tree and loaded resources, complete one request and reply, dismiss by keyboard and close it.

On a loaded machine raise the wait of `verify-frames.mjs` with `VERIFY_FRAMES_TIMEOUT_MS=30000`.
