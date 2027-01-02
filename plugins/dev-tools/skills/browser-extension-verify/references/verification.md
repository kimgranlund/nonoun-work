# Verification

## Setup

Use an existing trusted Playwright project, or make a scratch one outside the repository (this needs the network):

```bash
PW_PROJECT="$(mktemp -d)"
(cd "$PW_PROJECT" && npm init -y && npm i playwright && npx playwright install chromium)
```

Remove only the scratch folder you made. Without Playwright or its Chromium the scripts print `skip:` and the outstanding command.

## Installed extension

1. Load the production build output, unmodified and not the source tree, in a fresh temporary profile with Playwright's full Chromium (`launchPersistentContext`, `channel: 'chromium'`, `--disable-extensions-except=<build>`, `--load-extension=<build>`). The headless shell and branded Chrome are untested here, and branded Chrome may ignore `--load-extension`. Record the path, the extension id, the name and version, and a hash of the files. Keep the profile, downloads folder and fixture server private to the run (`127.0.0.1`, port 0).
2. Keep test access out of the shipping manifest: no pinned `key`, no `localhost`, `127.0.0.1` or `<all_urls>` host permission and no `externally_connectable` added for the test. Grant it from outside the build.
3. For a workerless Word Count popup, skip the worker, shadow and clipboard checks. Run `node scripts/inspect-build.mjs "$BUILD"` here with the absolute unpacked folder. Check only `activeTab` and `scripting` are present, with no optional grants, hosts or content script matches. Use step 4 on a local HTTP page with `<p>one two</p><iframe srcdoc="extra"></iframe>` and a one-word decoy. Find the enabled extension by path via CDP `Extensions.getExtensions`. Read the exact `chrome-extension://<id>/<default_popup>` target via CDP if absent from Playwright pages. Wait for the result to replace the pending text. Expect two words, zero on empty content and recovery on `chrome://extensions/`. Close each popup before repeating. The bundled export driver cannot check this popup.

   For a worker action, wait for the service worker, then poll it for the action's listener (`chrome.action.onClicked.hasListeners()`): a running worker may not have registered it yet. For other popups wait for their own readiness.
4. Open a decoy tab, bring the intended tab to front and invoke the action there with CDP `Extensions.triggerAction`, the extension id and that tab's target id (this needs `--enable-unsafe-extension-debugging`). Check injected UI appears only on the intended tab. For a popup check its result against the intended tab. This is a dispatch, so report it as simulated; only a person who clicks the button observes the toolbar.
5. Check that page scripts and Playwright locators cannot see into a closed shadow root, then find its controls through CDP (`DOM.getDocument` with `pierce: true`, `DOM.getBoxModel`) and press them with real pointer and keyboard input. Never call a handler or `element.click()`: that skips focus, hit testing and user activation.
6. Compare the effect with a target you know by another route.
   - Capture: derive the scale on each axis from the decoded bitmap and the viewport (`bitmap.width / innerWidth`, `bitmap.height / innerHeight`), never from `devicePixelRatio`. Record both.
   - Export: decode the saved file and compare its size and every pixel out to all four edges. A target shifted by one pixel must fail. Open an editable export in the target app and make the promised edit.
   - Clipboard: read it back and compare every measured field, not one.
   - Anything else: check the state, persistence or network effect, and that cancelling leaves none.
7. Report three permission results on separate lines: access granted by the test; denial set by the test, where the UI reports the failure and the clipboard keeps a value written just before; and the native prompt, unverified until a person answers it both ways in a normal profile with nothing granted beforehand. Confirm that the run left the system clipboard alone.
8. Repeat the action, restart the worker if there is one, change the tab or document, and do a clean second run. Run one deliberately broken case that must fail for a named reason. A crash or a timeout is inconclusive.
9. Close the browser and the server and remove the profile and downloads in `finally`, with an exit handler and a watchdog for a hung run. `verify.mjs --inject-failure` shows the cleanup after a failure.
