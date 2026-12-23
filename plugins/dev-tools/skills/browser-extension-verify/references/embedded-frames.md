# Embedded app

1. From the host's documentation and its real frame tree, write down which window sends each reply, each frame's origin and sandbox flags, the messages and their fields, and the id that ties a reply to a request. A host may put a frame between itself and the app, so the sender may not be `window.parent`.
2. Take the expected sender from configuration, one declared window per host layout, written by whoever ships the app. Never find it at run time by walking up the ancestors until one matches, and never read it from the embedder's query string. Trusting any ancestor or any window lets another frame answer for the host.
3. Post each request with the exact target origin of the window it addresses, never `*`. The one exception is a sandboxed frame without `allow-same-origin`: its origin is opaque, so a message to it needs `*`.
4. Check that the app accepts a reply only when all of these hold, in this order, and logs each decision with its reason:
   - Sender: `event.source` is the declared window. A sibling frame on the host's own origin fails here.
   - Origin: `event.origin` equals the host's origin exactly, never by `startsWith`, `includes` or a loose pattern. An opaque-origin frame reports the string `"null"`, which proves nothing, so sender and id carry the whole check there; say so in the report.
   - Shape: every field of the contract has its type, including the result field of a success and the error field of a failure. A malformed reply leaves the request pending and the display unchanged, and a later valid reply still completes it.
   - Id: it names a request this app sent.
   - Pending: the request was not dismissed or answered already. A valid reply is consumed once.
5. Try a sibling frame, a lookalike origin, a malformed reply, a wrong id, a replay and a reply after dismissal. Each must be rejected.
6. Check that the host clamps a requested size at both limits; that focus returns to the opener after dismissal; that a shortcut the app owns does not also reach the host (natively too, if the host forwards keys); that a theme applies only from the declared sender; that a missing capability is reported as missing; that teardown clears the frame, its listener and pending requests; and that the entry point loads the intended resources and nothing else.
7. Report the fixture run and the installed host apart. In the host, record its version and the app build, open the app from its own entry point, record the frame tree and the loaded resources with their status, complete one request and see its reply applied once, resize, use the shortcuts, dismiss by keyboard, switch the theme, then close the app and check that nothing of it remains. Name each step not done as unverified.

On a loaded machine raise the wait of `verify-frames.mjs` with `VERIFY_FRAMES_TIMEOUT_MS=30000`. A reply that never comes still fails and names its step.
