# Verification by boundary

Record the artifact, environment, action, expected result, observed result and any simulation. A design mock, browser iframe and native editor answer different questions.

## Run the examples

Start in the skill folder with Node.js 22+. The first two commands work offline. For UI checks set PW_PROJECT to a trusted Playwright folder with its matching full Chromium and skip the setup pair, or use the pair with npm and network access.

```sh
node scripts/inspect-plugin.mjs templates/editable-label/manifest.json
node --test scripts/*.test.mjs
PW_PROJECT="$(mktemp -d)"
(cd "$PW_PROJECT" && npm init -y && npm install playwright && npx playwright install chromium)
node scripts/verify-ui.mjs "$PW_PROJECT"
```

Remove only scratch files you created. If prerequisites are unavailable, name the unverified command. A substitute system browser can fail to advance the sandbox clock at `No reply yet.`. Check the Playwright browser version before diagnosing the plugin. The inspector is read-only. The offline runtime checks execute the trusted starter and [rename example](architecture.md#rename-selected-rectangles) in a Node VM with a small test double. A VM is not a security boundary. The browser check serves synthetic editor HTML through request interception. It tests the actual starter UI with direct and nested frames and synthetic replies. It never installs in Figma.

## Verify the actual plugin

| Boundary | Positive evidence | Deliberately fail it |
| --- | --- | --- |
| Registration | Compare manifest and entry hashes, displayed command and distinctive UI state | Use a copy with an obsolete entry or mismatched expected ID |
| UI | Show a sample, open a file, type or paste, resize and retry using real controls | Try invalid input, a stale response, wrong origin and disabled duplicate action |
| Protocol | Drive the emitted runtime through `figma.ui.onmessage` with a trusted fake host | Simulate wrong fields, a page switch during font load, a late reply and a duplicate submit |
| Mutation | Inspect native types, names, dimensions, properties and parent relationships | Throw after creating a node, during a setter or on a later asset. Check originals and retry |
| Fidelity | Compare one stable fixture at the same scale and exercise subsequent edits | Substitute a face, remove one child, widen a row, compare borders on and off |
| Installed behavior | Run the registered copy on an authorized disposable file and record app version and artifact | Check Undo, reopen, selection changes, real font availability, keyboard focus and theme |
| Release | Verify the actual Community item and install its public version when available | Detect a staged or historical build presented as current |

Use the project's own regeneration, type and regression commands. Don't import a new build over a registered submission for convenience. Make a clearly named, independent QA copy when appropriate. Record any manifest differences and compare the actual main and UI hashes. Do not alter someone else's design to get a stronger test.

For **Editable Label**, follow [the native checklist](architecture.md#start-from-editable-label). For an importer, run the [worked examples](element-capture.md) against a new and a legacy file. Test editing, resizing and undoing on separate runs so intervening edits do not hide the import's Undo boundary.

## Diagnose the first divergence

1. Wrong UI or command → compare the registered folder, generated entry files and running copy.
2. No response → distinguish missing send, rejected sender, wrong envelope, stale ID, failed runtime or missed reply. Record phase and synthetic ID only.
3. Missing data in the file → trace the producer and asset collection. A receiving plugin cannot reconstruct absent children.
4. Correct file, wrong preview → compare projection, clipping, font fallback and coordinate transforms.
5. Correct preview, wrong canvas → inspect font loading, append order, width modes, paints and stroke accounting.
6. Correct initial appearance, wrong editing behavior → inspect actual node types, fill versus child, constraints, layout, resizing and Undo.

Preserve one failing input and a passing control. Confirm the expected assertion fails on the earlier implementation, then passes after the correction. A timeout alone does not identify the cause.
