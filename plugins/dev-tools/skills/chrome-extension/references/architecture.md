# Architecture and permissions

Write the smallest contract you can test. Fill one row per action, including any fallback.

| Gesture | Owner and target | Reads and writes | Access and lifetime | Success | Denial or stale result |
| --- | --- | --- | --- | --- | --- |
| Click action, select a heading, copy | Worker launches picker in the invoked tab, picker owns selected document | Read selected text, write clipboard only on Copy | Temporary page access, no history | Paste matches heading | Leave clipboard untouched and offer selectable text |

## Choose the surface before the framework

- Use a [popup](https://developer.chrome.com/docs/extensions/develop/ui/add-popup) for a short task. It disappears when focus moves away. With a popup configured for the current tab, [onClicked](https://developer.chrome.com/docs/extensions/reference/api/action#event-onClicked) won't fire. Start from the popup itself or remove the popup and use the action handler.
- Use a side panel for a companion that stays open across interactions. Make tab changes explicit and remeasure if opening it resizes the source. Use an injected overlay for direct manipulation with stable viewport geometry. Use an options page for settings. A command or context menu can call the same handler if the target and grant semantics match.
- For a page tool start with `action`, `background.service_worker`, `activeTab` and `scripting` only when each is needed. [The runnable manifest](../examples/extension/manifest.json) also binds `_execute_action`. Check shortcut conflicts and keep the toolbar usable. A popup that never touches a page can need none of these permissions.
- Keep the manifest generator authoritative. Inspect the emitted paths, bundled executable code, CSP, icons, web-accessible resources and declared Chrome floor. Require a concrete feature or compatibility result for that floor. Test upgrades with previous preferences and a fresh install.

## Start a small extension

For a new project, [Heading Count](../templates/heading-count/manifest.json) needs no bundler, worker, broad hosts or persistent state. From this skill folder set `BUILD="$(mktemp -d)"` and, on success, run `cp templates/heading-count/* "$BUILD/"`. For an existing extension keep its tooling and set `BUILD` to its absolute unpacked output path.

1. Run `node scripts/inspect-build.mjs "$BUILD"`. In an isolated Chrome profile, open `chrome://extensions`, enable Developer mode and load that folder unpacked.
2. Invoke the popup from the toolbar on a local HTTP page containing `<h1>A B</h1><h2>C</h2><h2>D</h2><iframe srcdoc="<h1>Excluded</h1>"></iframe>`. Expect three main-document headings. Try `<p></p>` for zero.
3. Invoke on `chrome://extensions/` where Chromium rejects injection. Expect a recovery message. Reopen on the original page and check freshness and unchanged layout. With [Playwright](verification.md#run-the-example), `node scripts/verify-popup.mjs "$PW_PROJECT"` tests the bundled Heading Count only. It dispatches a simulated action and reads the popup target through CDP, even if Playwright omits it from its page list. Check layout separately.

## Word Count

For a different operation, build a fresh copy from this skill folder in Bash. Count whitespace-separated runs in rendered main-document text, including headings. Hidden text and frame contents stay out. Only the number returns to the popup.

```bash
BUILD="$(mktemp -d "${TMPDIR:-/tmp}/words.XXXXXXXX")" && (
for file in manifest.json popup.html popup.js; do
  sed -e 's/Heading/Word/g; s/heading/word/g; s/HTML words/words/' \
      -e 's|func: .*|func: () => document.body.innerText.match(/\\S+/g)?.length ?? 0,|' \
      "templates/heading-count/$file" > "$BUILD/$file" || exit 1
done
echo "$BUILD"
)
```

Continue only if the folder printed. Inspection lists rights. Run this extra check in the same shell to reject any beyond temporary access after invocation (`activeTab`) and running the counter (`scripting`). Querying the active tab ID needs no `tabs` permission.

```bash
node --input-type=module - "$BUILD" <<'JS'
import assert from 'node:assert/strict'
import { inspectBuild } from './scripts/inspect-build.mjs'
const build = inspectBuild(process.argv[2])
assert.deepEqual(build.permissions.sort(), ['activeTab', 'scripting'])
for (const field of ['optional_permissions', 'host_permissions', 'optional_host_permissions', 'content_script_matches'])
  assert.deepEqual(build[field], [], field)
console.log('Word Count access OK', build.treeSha256)
JS
```

Repeat steps 1 to 3 with this folder. Expect four words, zero, recovery, then four. Change A B to A and reopen for three.

For automation copy `scripts/` outside the build, point `dir` in `verify-popup.mjs` at the printed folder, replace its pages with the two above (even “None” counts as one), and change both expected counts and units. Match the logged hash to the check above.

Without Chromium, `node --test scripts/inspect-build.test.mjs` exercises this recipe on a separate copy with simulated tab access and text. Installation, rendering and the toolbar remain unverified.

## Assign responsibilities

| Owner | Responsibility | Failure to exercise |
| --- | --- | --- |
| [MV3 service worker](https://developer.chrome.com/docs/extensions/develop/concepts/service-workers/events) | Register listeners synchronously at top level. Route privileged API calls, bind the caller to its target, reconstruct state after suspension. | Terminate between actions, invoke again with DevTools closed |
| Content script in isolated world | Own live nodes, focus, selection and page cleanup. Send a bounded serializable snapshot. | Navigate, replace the target or invoke a second time |
| Extension UI | Show pending, success, recovery and explicit access choices. Persist approved preferences separately from private job data. | Close and reopen mid-operation, change a preference before storage returns |
| Shared contract | Validate envelope, version, limits and diagnostic codes on both sides. Keep encoding independent of delivery. | Wrong branch type, oversized payload, old version or missing optional property |

An in-memory worker lock can disappear. Make retries idempotent or require a fresh gesture for a sensitive write whose result is unknown. A DOM task belongs in a document. For background-only DOM work, check whether a supported offscreen document and reason are justified.

## Prove authority for every effect

1. Prefer [activeTab](https://developer.chrome.com/docs/extensions/develop/concepts/activeTab) for temporary access after invocation. It can survive same-origin navigation. Treat a new document as a new target anyway. Continuous access needs a separate design. Justify each [declared permission](https://developer.chrome.com/docs/extensions/develop/concepts/declare-permissions) with a reachable feature. Distinguish API permissions, host permissions and content-script matches.
2. For optional origins, prepare the narrow pattern ahead of the click. Show the site and consequence, then invoke [permissions.request](https://developer.chrome.com/docs/extensions/reference/api/permissions#method-request) directly from an eligible extension context during the gesture. If the gesture occurs on a page, verify the handoff works or provide an extension-owned confirmation. Recheck actual access on use.
3. Track prior access separately from newly granted access. Serialize overlapping temporary requests per origin or track outstanding owners. Preserve pre-existing grants. If the product promises one-time access, release only newly acquired access after the last user finishes, including cancellation and error paths. Reconcile interrupted cleanup on restart. Surface removal failures and support revocation. Test allow, deny, revoke, retry and previously allowed.
4. Treat page data and [content-script messages](https://developer.chrome.com/docs/extensions/develop/security-privacy/stay-secure) as untrusted. Derive tab, window, document and frame from browser metadata where available. Compare with the initiating session, allowed sender, operation and current revision. Reject unknown message types, invalid ranges, stale or duplicate replies and arbitrary fetch or script requests. A field supplied in a message cannot prove authority.
5. Define terminal replies and timeouts. For callback-based asynchronous [messaging](https://developer.chrome.com/docs/extensions/develop/concepts/messaging), return literal `true` for requests being answered asynchronously and reply once on success or error. Leave unrelated requests for other listeners. Test serialization on the supported Chrome range. Keep raw page data, query strings, clipboard contents and screenshots out of logs.
6. Bind each job to its original target. Revalidate after waits and immediately before an irreversible effect. On loss of authority, discard results, restore controls and explain how to retry. Permission denial never authorizes a different data source.

The [synthetic worker](../examples/extension/sw.js) is a controlled browser test target. Implement the sender, lifetime and data checks above in production code.
