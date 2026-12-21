# Installed verification

Install the production build in Chromium. Invoke its actual entry point, drive its UI with real input and compare the effect against a known target. The procedure below follows an injected picker through export. For a workerless popup, use the [popup example](architecture.md#start-a-small-extension).

The runnable example is synthetic: `examples/extension/` is a small MV3 extension, "Synthetic Crop
Export", whose toolbar action injects a panel in a closed shadow root. Its Export button captures the
visible tab, crops the page's marked region and downloads it; its Copy button writes a summary to the
clipboard. `scripts/verify.mjs` checks it end to end.

## Run the example

```bash
# From the skill directory, use an existing Playwright project or set one up separately.
PW_PROJECT="$(mktemp -d)"
(cd "$PW_PROJECT" && npm init -y && npm i playwright && npx playwright install chromium)
node scripts/verify.mjs "$PW_PROJECT"
# Only for a build that implements the same synthetic fixture contract
node scripts/verify.mjs "$PW_PROJECT" --extension "$BUILD"
```

Remove only the scratch directory you created after the runs. The scratch project lives outside the repository and only supplies Playwright and its full Chromium.
A missing prerequisite prints `skip:` and an outstanding command, then exits 0. Treat this as unverified. For an attempted run, require exit 0 and a final `result: pass` line.
`--inject-failure` throws once the worker is ready, to show the profile and downloads still go.
Its crop and clipboard verdicts live in `scripts/export-checks.mjs`; `node --test scripts/export-checks.test.mjs`
checks them offline on synthetic pixels and summaries, which is no evidence about the browser or its permissions.

## Adapt to the product

A fixture pass establishes only the harness. `--extension` swaps the unpacked folder. The selectors, worker listener, target colors, PNG and clipboard schema remain specific to Synthetic Crop Export. Prefer the project's installed test suite. Otherwise copy the driver and sibling modules into a disposable test project, supply the absolute build path, and replace those assumptions with product interactions and independently known results. Keep test accommodations out of the shipping build.

For popup, side-panel or command entry, wait for the actual surface or event and its readiness. A popup can have no worker. For a non-exporting product, assert the intended state change, persistence or network effect and its absence on cancellation. Exercise repeated invocation, a worker restart if applicable, a changed tab or document and a clean second run. Check one deliberately broken case. Require the specific expected rejection. A crash or timeout is inconclusive. For an editable export, open it in the target app and make the promised edit.

Only use a trusted Playwright project and load a trusted build in the private test profile. The synthetic harness checks macOS clipboard text via `pbpaste` before and after and compares digests without printing the text. Use a disposable clipboard or isolated environment when needed. This check cannot establish preservation of every clipboard format.

## Procedure

1. Install the production build, unmodified, in an isolated profile. Load the unpacked build
   output, not the source tree, with `--disable-extensions-except=<build>` and
   `--load-extension=<build>` in `launchPersistentContext` on a fresh temporary profile. Use
   Playwright's full Chromium (`channel: 'chromium'`), the build the example was run on; the headless
   shell and branded Chrome builds are untested here, and branded Chrome may ignore `--load-extension`. Record the installed path, the extension id
   and the build identity (name, version and a hash of the files). Keep the fixture server, profile,
   downloads folder and port private to the run (a `127.0.0.1` server on port 0).
2. Keep test overrides out of the shipping manifest. For this synthetic fixture, expect no pinned `key`, no `localhost`,
   `127.0.0.1` or `<all_urls>` host permission, no `externally_connectable` added for the test. Grant
   test access from outside the build (step 7) instead. The example fails when the manifest it loads
   carries one.
3. Wait for the worker and its listener. Wait for the `serviceworker` event, then poll the worker
   for `chrome.action.onClicked.hasListeners()` (or the listener your action uses). A worker that
   exists has not necessarily registered its listeners yet.
4. Invoke the action on the intended tab. Open a decoy tab as well, bring the intended tab to
   front, and run CDP `Extensions.triggerAction` with the extension id and that tab's target id (a
   browser CDP session, `Target.getTargets` filtered to `tab`; Chromium needs
   `--enable-unsafe-extension-debugging` and Playwright's pipe connection). Assert the UI appears on
   the intended tab and not on the decoy. This runs the action as the toolbar button would, with its
   `activeTab` grant, but it is a dispatch, not a click on the button: report it as simulated. Only a
   person clicking the button in a normal window (or pressing the `_execute_action` shortcut)
   observes the toolbar itself.
5. Observe the closed shadow tree and use real input. `mode: 'closed'` hides the panel from page
   scripts and from Playwright locators; assert both see nothing, then confirm the controls exist inside the closed root via CDP.
   Find the controls with CDP `DOM.getDocument({ depth: -1, pierce: true })`, take each centre from
   `DOM.getBoxModel`, and press them with `page.mouse` and `page.keyboard` (trusted input). Never call
   the handler or `element.click()` from a script: that skips focus, hit testing and user activation.
6. Measure the capture, never assume its scale. Record the browser version, the launch options,
   the CSS viewport, the reported `devicePixelRatio` and the decoded size of the bitmap
   `chrome.tabs.captureVisibleTab` returns. Derive the scale on each axis from measured sizes,
   `sx = bitmap.width / innerWidth` and `sy = bitmap.height / innerHeight`, and crop with those.
   Emulated `deviceScaleFactor` changes what the page reports, but not always the captured bitmap; the example's negative control crops the same capture
   with the DPR assumption and must find the wrong pixels. See
   [evidence-record.md](evidence-record.md) for the fields and a recorded run.
7. Read the exported bytes and keep the three permission lanes apart. Save the download and
   decode it; compare its size and pixels with the known target, not only its file name. Compare every
   pixel out to all four edges: a few interior samples also pass a crop that is shifted and shows the
   background. Shift the target by one pixel as a negative control. Read the clipboard back with `navigator.clipboard.readText()` and compare every measured
   field (bitmap width and height, scale on x and y) with your own measurement, never just one. Report permissions in three separate lines:
   - pre-granted fixture access (`context.grantPermissions` for the fixture origin), the normal path;
   - simulated denial (CDP `Browser.setPermission` set to `denied`), where the UI must report the
     failure and the clipboard must keep a sentinel written just before;
   - the native prompt, which the script cannot raise (it grants or denies through CDP, headless):
     unverified until a person loads the build in a normal Chrome profile with nothing pre-granted,
     triggers a clipboard read, answers the prompt both ways and records what it showed.
   Confirm the run left the system clipboard alone (the example compares a hash of it before and after
   on macOS for text).
8. Tear down after failure too. Close the context and remove the profile and downloads folder in
   `finally`, with an exit handler and a watchdog for a hung run. Close the fixture server, or Node
   stays alive after the browser is gone.

## Embedded apps

For an editor plugin, embedded widget or webview in a host's frames, see [embedded-frames.md](embedded-frames.md).
Check replies against the host's real frame relationships (sender, exact origin, shape, correlation
id, pending state), then resize, focus, shortcuts, theme, capabilities, teardown and the loaded
resources; `node scripts/verify-frames.mjs <scratch>` runs its direct and nested fixtures.

## Report

Give the command, then one record per launch configuration with the fields in
[evidence-record.md](evidence-record.md). Mark every simulated step as simulated
(the `triggerAction` dispatch, the denial) and the native prompt as unverified unless a person observed
it. A skipped run is unverified: state the missing prerequisite and the outstanding command. Claim
runtime coverage only from a recorded run.

## Related

- `sdlc:checking-rules` (`references/release-artifact.md`): check the packaged artifact through
  install, not the build tree.
- `sdlc:checks-that-bite` (`references/simulated-vs-native.md`): keep simulated and native evidence
  apart in the verdict.
- `dev-tools:flaky-gates`: when the browser run is red only under load.
