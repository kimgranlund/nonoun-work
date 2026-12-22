# Verification

## Setup

Use an existing trusted Playwright project, or make a scratch one outside the repository (this needs the network):

```bash
PW_PROJECT="$(mktemp -d)"
(cd "$PW_PROJECT" && npm init -y && npm i playwright && npx playwright install chromium)
```

Remove only the scratch folder you made. Without Playwright or its Chromium the scripts print `skip:` and the outstanding command.

## Installed extension

1. Load the unmodified production build in a fresh profile with Playwright's full Chromium (`launchPersistentContext`, `channel: 'chromium'`, `--disable-extensions-except=<build>`, `--load-extension=<build>`). Record the path, the extension id and a hash of the files. Keep test-only keys and host permissions out of the manifest.
2. Wait for the service worker and then for its listener; a running worker may not have registered it yet. A popup may have no worker: wait for its surface.
3. Open a decoy tab, bring the intended tab to front and invoke the action there (CDP `Extensions.triggerAction`). Check that the UI appears on the intended tab only. This is a simulated click.
4. Use real pointer and keyboard input on the controls. Find controls in a closed shadow root through CDP (`DOM.getDocument` with `pierce: true`), never by calling a handler.
5. Compare the effect with a target you know by another route. For a capture, derive the scale on each axis from the decoded bitmap and the viewport, not from `devicePixelRatio`, and compare pixels to all four edges. For an export, read the file's bytes. For anything else, check the state or network effect, and that cancelling leaves none.
6. Keep three permission results apart: access granted by the test, denial set by the test (the UI reports it and the clipboard keeps its earlier value), and the native prompt, which only a person can observe.
7. Repeat the action, and run one broken case that must fail for a named reason. A crash or a timeout is inconclusive.
8. Close the browser and server and remove the profile and downloads, after a failure too. `verify.mjs --inject-failure` shows this.
