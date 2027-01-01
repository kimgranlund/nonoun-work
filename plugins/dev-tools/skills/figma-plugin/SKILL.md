---
name: figma-plugin
description: "Build, debug, verify or publish Figma plugins, including sandbox code, iframe UI and editable imports."
---

# Figma plugin

Start with one thing a person can **do in the destination**. “After import, change the amount, widen the card and undo once” is testable. For a read-only tool, specify the result and prove the document stayed unchanged.

Identify the editor, command, document scope, intended change and current build. Inspect the project instructions, manifest, generator, entry files, tests and any registered or submitted copy relevant to the request. Keep review, implementation and publication within the requested scope.

## Choose the route

| Task | Read first | Prove |
| --- | --- | --- |
| New classic plugin, build or registration | [Architecture and starter](references/architecture.md) | Launch the intended code from the right manifest |
| Blank panel, stuck request, theme, resize or controls | [UI and messages](references/ui-and-messages.md) | One valid reply updates the correct state, including in a nested sandbox |
| Import, generate, edit, repair or resize layers | [Document edits](references/document-edits.md) | Correct native structure, later edits, failure cleanup and Undo |
| Test an installed build or isolate a regression | [Verification](references/verification.md) and [worked cases](references/element-capture.md) | First failing boundary, negative control, fixed result and outstanding native evidence |
| Prepare or update a Community release | [Publishing](references/publishing.md) and [review sheet](templates/review.md) | Identity, exact bytes, reviewer path and separately observed release states |

## Work through the user action

1. Trace input → UI message → sandbox validation → page or selection → effect → acknowledgement. For a defect, use one small synthetic example and find the first divergence before changing code. Check which build is running first.
2. Keep document access in the plugin runtime. Keep browser controls, file input and presentation in the UI. Preflight without mutation, validate the final request again and recheck its target after async work. Avoid a UI when a command alone suffices.
3. Define the unit of work and Undo boundary. Track created nodes immediately. For existing nodes, plan restoration separately. Distinguish a failed write from a committed write whose reply was lost.
4. Test the project's actual emitted files. Run the most relevant checks available. Use fixtures to isolate a cause and the real editor for native rendering, font metrics, selection behavior and Undo. Leave existing submissions and registered builds intact unless updating them is authorized.

## Run the tools

Use Node.js 22 or newer for the bundled scripts.

From this skill's directory, use absolute paths to the actual manifest and a trusted project with Playwright and full Chromium. See [verification](references/verification.md) for setup and the limits of each command.

```sh
node scripts/inspect-plugin.mjs "$MANIFEST"
node --test scripts/*.test.mjs
node scripts/verify-ui.mjs "$PW_PROJECT"
```

Only the first inspects the supplied plugin. The other commands cover this skill's inspector and [Editable Label starter](templates/editable-label/manifest.json). Adapt checks to the requested product. Report exact build, command, observed result and any remaining native check. Keep private file content, document identifiers and credentials out of shared evidence.

## Route neighboring work

- Use `dev-tools:chrome-extension` for a browser producer or generic embedded app. Its `references/embedded-frames.md` owns general frame tests. Apply the [Figma-specific contract](references/ui-and-messages.md) for this host.
- `design:ui-colors` owns the Figma variables export format. `design:ui-kit-inspector` covers token inspection patterns. Consult `design:ui-interaction-dev` for keyboard and focus patterns. Plugin code owns applying changes and proving the resulting document state.
- `design:make-figma-agent-connector` is the explicit Claude Code bridge setup workflow. Ordinary plugin work needs no connector, tunnel or bearer token. For manipulating a design file directly through an available Figma tool, use its own workflow. This starter targets classic Figma Design plugins. Recheck APIs and publishing rules for widgets, Dev Mode, FigJam, Slides and other surfaces.
