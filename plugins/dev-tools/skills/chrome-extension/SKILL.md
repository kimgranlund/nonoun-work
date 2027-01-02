---
name: chrome-extension
description: "Build, debug, verify or ship Chrome/Chromium MV3 extensions, or verify embedded apps across host frames (page-only UI: design:ui-interaction-dev). Permissions, service workers, injected UI, toolbar actions, capture scale, clipboard, downloads, Web Store review."
---

# Chrome extension

Start with the observable result. “Select a card, import it and edit the total” implies a different implementation from “attach a picture of the card.” Identify the actual host, user gesture, intended target and final consumer. Inspect the project instructions, manifest generator, production output, tests and release state available for that request. Preserve existing toolchains and compatible data formats.

## Pick the shortest route

| Request | Start here | Evidence to return |
| --- | --- | --- |
| Plan or build an MV3 extension | [Architecture and permissions](references/architecture.md) with [Heading Count](references/architecture.md#start-a-small-extension) or [Word Count](references/architecture.md#word-count) | One complete workflow, ownership, access and failure behavior |
| Inject controls or fix interactions on a page | [On-page UI](references/on-page-ui.md) | Keyboard and pointer paths, layout and teardown on a difficult host |
| Capture pixels, export data or hand off to another app | [Capture and export](references/capture.md) and the [Element Capture case](references/element-capture.md) | Decoded output or the action completed in its destination |
| Verify a built extension or diagnose a browser-only failure | [Installed verification](references/verification.md) and [evidence fields](references/evidence-record.md) | The actual installed build, controls exercised, failure control and limits |
| Verify an editor plugin, iframe, widget or webview | [Embedded frames](references/embedded-frames.md) | Frame tree, accepted and rejected replies, teardown and native coverage |
| Package, review or update a listing | [Release checks](references/release.md) and [copyable review sheet](templates/review.md) | Package identity, data and permission review, reviewer path and confirmed release state |

For Figma plugin development, native document edits or Community release, use `dev-tools:figma-plugin`. Keep browser capture and generic frame tests here.

Use only the relevant routes. An embedded app needs no extension installation or toolbar. For an ordinary page with neither integration, stop here and use the project's web interaction workflow (design:ui-interaction-dev when available).

## Work from the boundary that matters

1. For a new feature, define a single observable success and a refusal or cancellation case. Choose the smallest permission set that supports them. Prove the hardest crossing early, using synthetic data.
2. For a defect, reproduce against the loaded version before changing code. Trace the same input through invocation, sender and target, operation, encoded result and receiver. Locate the first divergence. Change its owner and keep a test that fails on the original defect.
3. Separate UI state from browser effects. Give each operation an identity. Ignore stale completions, release temporary access and make retry safe. Record expected absence of side effects such as clipboard changes on denial.
4. Verify through the intended entry point and inspect the result. For a request to implement or test, run the applicable project checks. Keep a plan-only or review-only request within scope. Preserve pending submissions and respect authorization for external actions.

## Run the bundled checks

Use Node.js 22 or newer for the bundled scripts.

Resolve commands from this skill's directory. Use absolute paths for the unpacked build and a trusted project that supplies Playwright and its full Chromium. See [setup and adaptation](references/verification.md#run-the-example).

```sh
node scripts/inspect-build.mjs "$BUILD"
node --test scripts/*.test.mjs
node scripts/verify-popup.mjs "$PW_PROJECT"
node scripts/verify.mjs "$PW_PROJECT"
node scripts/verify-frames.mjs "$PW_PROJECT"
```

The first command checks a real unpacked MV3 directory statically. The second runs offline regression tests. The last three exercise the **bundled fixtures** for popup, injected picker and embedded frames respectively. Use the project's installed tests or adapt the driver to the product before claiming product coverage. A `skip:` line means unverified even with exit code zero.

## Hand off

Give the result, exact artifact and commands, what the user could do, what failed safely, and any remaining check with its next action. Separate static checks, fixture evidence, installed automation, native observations and public availability. Redact private content, credentials and personal paths in shared evidence. Reuse the [review sheet](templates/review.md) when a handoff needs to survive the session.
