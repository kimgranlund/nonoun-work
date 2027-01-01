---
name: browser-extension-verify
description: "Compatibility shortcut for the verification workflow in chrome-extension."
disable-model-invocation: true
---

# Browser extension verify

Keep the original request and its scope. Verify through the real entry point, compare the effect with a known target, and report what was observed apart from what was simulated or not run. To build, repair or release an extension, use `dev-tools:chrome-extension` if it is installed; this skill only verifies.

## Pick the target

| Target | Do |
| --- | --- |
| Installed extension | [Installed extension](references/verification.md#installed-extension), with the production build in Chromium |
| App embedded in a host's frames (editor plugin, widget, webview) | [Embedded app](references/embedded-frames.md); no extension or toolbar is involved |
| Page-only UI | Stop here and use the project's own web tests (`design:ui-interaction-dev` when available) |

## Run the bundled checks

Use Node.js 22 or newer for the bundled scripts.

From this folder, with `PW_PROJECT` a trusted project that has Playwright and its full Chromium ([setup](references/verification.md#setup)):

```sh
node --test scripts/*.test.mjs
node scripts/verify.mjs "$PW_PROJECT"
node scripts/verify-frames.mjs "$PW_PROJECT"
```

The first runs offline on synthetic pixels. The others drive the **bundled fixtures** in `examples/`, so a pass shows that the method works here and says nothing about the product. `--extension <build>` on `verify.mjs` fits only a build with the same synthetic contract. A `skip:` line means unverified, even with exit code 0.

For the product, prefer its installed test suite. Otherwise copy the driver and the modules beside it into a disposable project and replace the selectors, listener, target and expected output with the product's.

## Report

Give one record per launch configuration: the command, the build (name, version, hash), the installed path and extension id, the running browser's version and launch options, the viewport, reported and measured scale where pixels matter, each control exercised with its result, one deliberately broken case that failed for the expected reason, and cleanup. Mark a dispatched toolbar action and a denial set by script as simulated. The native permission prompt and an installed host nobody opened are unverified: name the next action for each.

The scripts and examples here are generated copies; `scripts/generated.json` names their sources.
