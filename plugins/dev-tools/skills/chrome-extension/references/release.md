# Package and release

## Tie a claim to one artifact

1. Use the project's clean production build in a separate output directory. Read generated permissions and compare to the last distributed version. Inspect entry points, supported Chrome versions, keyboard bindings, bundled code, resources, license notices, icons, locale strings, and any new warning on update.
2. From the skill directory run `node scripts/inspect-build.mjs "$BUILD"` on the stable unpacked output. It requires a root UTF-8 JSON MV3 manifest, checks selected declared files and version format, rejects symlinks and common credential artifacts, and reports permission groups, matches, warnings and `treeSha256`. Investigate broad access, test settings and optional vs required hosts. A warning calls for review. The script does not follow imports, expand resource globs, audit all secrets, install code or validate store compliance.
3. Package the contents with `manifest.json` at ZIP root. Check every entry against an allowlist, reject duplicates and unintended paths or sensitive files and compute the ZIP SHA-256 separately. For a trusted archive from this build, extract into a fresh private directory, run the inspector again and compare the tree digest. The ZIP digest identifies the exact upload. The tree digest identifies relative file paths and contents. A rebuild can change either. If digests differ, compare relative paths and bytes, including hidden metadata such as `.DS_Store`. Rebuild a clean staging tree from allowlisted files and verify it against the archive. Never silently filter a difference or alter a submitted archive.
4. [Load and exercise](verification.md) the extracted output. Record browser, extension ID, version, digest and results. Check upgrade and clean profile behavior. Retain the exact ZIP hash, item ID, timestamp and submission receipt together. Keep the verified ZIP immutable and outside subsequent build targets. A changed byte requires reidentification and affected retests.

## Align disclosures with behavior

Trace every permission and data use in the actual build. Record the triggering action, page or origin, fields accessed, optional or required access, retention and deletion, network recipients, sharing, recovery and revocation. Include telemetry, dependencies, temporary reads and fallbacks. Check against the current [user data guidance](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq), dashboard and published policy. Avoid generic disclosures copied from an example.

For example, Element Capture processed page content locally and described Website content and User activity for selection input. Chrome supplied the full visible frame before cropping. DOM extraction could include offscreen content. Those distinctions mattered to the privacy explanation. Reassess categories for each product and release.

## Make review reproducible

- Confirm publisher account, public name, verified contact, current dashboard requirements and any attestations. Keep required publisher contact distinct from the public support route. Obtain actual authorization for certifications and publication. Never infer business practices solely from code.
- Write one no-login exercise on a stable public page with a named target, exact controls, expected result, and a fallback independent of companion approval. Give reviewers any essential access through approved private channels. Keep personal data out of demos and issue templates.
- Compare the manifest summary with the [store listing](https://developer.chrome.com/docs/webstore/cws-dashboard-listing), media, privacy, help and release notes. Show the task, action and result in the first visible asset. Use distinct examples. Demonstrate the handoff and the changed output. Identify simulations. Check current dimensions, localization and actual public media order before promising a poster-first gallery.

## Track publication separately

Use the [publishing workflow](https://developer.chrome.com/docs/webstore/publish/) for the selected item. Record draft, submitted, approved and publicly installable separately with version and observation time. Check whether approval publishes automatically. Preserve work already under review. Recheck item, account, version and artifact before any authorized write. If a submission outcome is unclear, read it back before retrying.

Confirm the signed-out listing and a fresh install before announcing availability. Update downstream links, formats, guides, media, metadata and changelog only when the corresponding feature is live. Track companion products independently. An automation should compare desired and observed state, skip completed writes, read back changes, report authentication blockers and keep unresolved tasks pending.
