# Embedded frames

Use this for an app that runs inside a host's frames: an editor plugin, an embedded widget, a webview.
The extension procedure's rule holds here too: check the app where the user meets it, in the host's
real frame relationships, and keep what a fixture showed apart from what the installed host showed.

For a bundled Figma UI, consult `dev-tools:figma-plugin`, `references/ui-and-messages.md`, for the host-specific envelope, sender and target origin. These generic fixtures exercise frame relationships independently of the Figma API.

## Start from the host's contract and its real frames

Before writing a check, write down two things from the host's documentation and from the installed
host itself (its frame tree in the browser's developer tools):

- The message contract: which messages the app sends, which replies the host sends, their fields,
  and how a reply names the request it answers (a correlation id).
- The frame relationships: who embeds whom, each frame's origin and `sandbox` flags, and which window
  actually posts each reply. A preview or a test harness often embeds the app as a direct child; the
  installed host may put another frame (a sandbox layer, a loader) between itself and the app.

## The defect the fixtures reproduce

A receiver that trusts `window.parent` works while the host is the parent. When the installed host
adds an intermediate frame and replies to the app directly, the reply comes from the app's
grandparent, the receiver drops it, and the app waits forever. Widening trust to fix it (any
ancestor, any window, `event.origin` unchecked) trades that defect for another: any frame in the page
can then answer for the host.

The fixtures in `examples/frames/` are synthetic: a host page, an intermediate frame, a sibling frame
and an app with two receivers. `scripts/verify-frames.mjs` serves them on separate local origins and
runs them in Chromium.

| Fixture | Frames | Who replies |
| --- | --- | --- |
| direct | host > app | the host, the app's parent |
| nested | host > intermediate (another origin) > app | the host, the app's grandparent; the intermediate relays requests up, never replies down |

| Receiver | Trusts | Direct | Nested |
| --- | --- | --- | --- |
| parent-only (the failing control) | `window.parent` | accepts the reply | loses the authorized reply (rejected as the wrong sender, request still pending) |
| explicit | the one window the fixture declares: `parent` (direct) or `parent.parent` (nested) | accepts exactly one reply | accepts exactly one reply |

The expected sender is configuration per host topology, written by whoever ships the app, never
chosen at run time by walking up the ancestors until one matches and never taken from the embedder's
query string (the fixture server writes it into the app page).

## What the receiver checks

Accept a reply only when every check holds, in this order, and log each decision with its reason:

1. Sender: `event.source` is the declared host window. A sibling frame on the host's own origin fails here.
2. Origin: `event.origin` equals the host origin exactly. A lookalike (`http://host.test.other.test`
   for `http://host.test`) fails here; never compare with `startsWith`, `includes` or a loose pattern.
3. Shape: the payload is an object with the contract's fields and types, including the result field
   of its branch: a reply with `ok: true` carries a string `value`, one with `ok: false` a string
   `error`. A reply missing it or with the wrong type fails here, before the id is consumed, so the
   request stays pending and the displayed result is unchanged; a later valid reply still completes it.
4. Correlation id: it names a request this app sent and still has pending.
5. Pending state: the request was not dismissed and its reply was not consumed already.

Consume a valid reply once: remove it from pending, so the same reply again is a replay and is
rejected. Post requests with the exact target origin of the window you address, not `*`.

A sandboxed frame without `allow-same-origin` has an opaque origin: `event.origin` is the string
`"null"` and a message to it needs target origin `*`. The origin check then proves nothing, so the
sender identity and the correlation id carry the whole check; say so in the report.

## Host behavior to exercise

| Behavior | What to check | In the fixtures |
| --- | --- | --- |
| Resize limits | The host clamps a requested size to its bounds | 5000 becomes 400 px, 10 becomes 80 px |
| Focus return | After the app is dismissed, focus is back on the control that opened it | Escape in the app, then the host's opener has focus |
| Shortcut ownership | A key the app owns while focused does not also reach the host | the host's Escape handler sees nothing from the app and one press once focus is back; the frame boundary gives this isolation in the fixture, while a host that forwards keys (most editors do for their own shortcuts) needs the native check |
| Inherited theme | The app applies the theme the host sends, only from the declared sender | dark background after the host's init |
| Unavailable capability | The app reports a capability the host lacks instead of assuming it | an `unavailable` reply shown as such |
| Teardown | Removing the app clears its frame, listener and pending requests | host state after teardown |
| Entry point | The installed entry point loads the intended resources and nothing else | the app origin served exactly the page, its stylesheet and its script, each 200 |

## Run the fixtures

Use the [Playwright setup](verification.md#run-the-example) from the skill directory.

```bash
node scripts/verify-frames.mjs "$PW_PROJECT"
```

It prints the command, the Chromium version, the launch options and the origins, then one line per
check. It exits 0 only when the parent-only receiver passes the direct fixture and loses the nested
reply, the explicit receiver accepts exactly one valid reply in both, and every rejection and host
check holds. Without the scratch project it prints `skip:` and exits 0: the frame behavior is then
unverified, as for the extension example.

Every wait in the script uses one timeout, 15000 ms by default. On a loaded host raise it with
`VERIFY_FRAMES_TIMEOUT_MS=30000 node scripts/verify-frames.mjs <scratch>`. A reply that never comes
still fails, after that timeout, with a line `FAIL: timed out after <ms> ms waiting for: <step>` that
names the step. To see the failure path, set the variable tiny (`VERIFY_FRAMES_TIMEOUT_MS=1`): a wait
fails and the output names it. A value that is not a positive number falls back to the default.

## Report simulated and native evidence apart

Use the fields of [evidence-record.md](evidence-record.md) that apply (command, browser, launch),
then two separate sections:

- Simulated: the fixture run, one line per check. Fixture-only by nature: the sibling and lookalike
  senders, malformed data (each result branch), the mismatched id, the replay and the post-dismissal reply. An installed
  host cannot be made to send them, so the fixture is the only evidence for them.
- Native: the installed-host walkthrough below, done by a person or a driver attached to the real
  host. Each step not done is named as unverified, with what would complete it.

Installed-host walkthrough:

1. Install the app the way a user does and record the host version and the app build.
2. Open the app from the host's own entry point. In the developer tools, record the frame tree (each
   frame's origin and sandbox flags) and the resources the app's frame loaded, with their status.
3. Run one visible interaction that needs a host reply (a pick, a save) and record that the reply
   arrived and was applied once.
4. Resize, press the app's shortcuts, dismiss with the keyboard, and switch the host theme; record
   where focus lands and what the app showed.
5. Close the app and record that nothing of it remains (frame, pending work, listeners the host exposes).

## A recorded run

Recorded on 2026-12-19 with Playwright 1.66.0 and Chromium 160.0.8195.19, headless, macOS arm64,
with `--host-resolver-rules=MAP *.test 127.0.0.1`: all 42 checks held. The parent-only receiver
accepted the direct reply once and rejected the nested one as the wrong sender with the request still
pending; the explicit receiver accepted exactly one valid reply in both fixtures and rejected the
sibling, malformed, mismatched, replayed, post-dismissal and lookalike-origin replies. The malformed
replies (a non-Boolean `ok`, and on each branch a missing or non-string `value` or `error`) left the
request pending and the status unchanged. Without the branch check in `receiver.js`, the same run
accepted the success reply missing its value, consumed the id, and then rejected the valid reply as
a replay, in both fixtures. No installed
host was walked through: native evidence for the frame behavior is unverified.
