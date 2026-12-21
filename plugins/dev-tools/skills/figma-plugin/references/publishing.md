# From a development copy to Community

Use the live [classic plugin publishing guide](https://help.figma.com/hc/en-us/articles/360042293394-Publish-plugins-to-the-Figma-Community) and the actual publisher form for current fields and constraints. Record what the project observed separately. Applying for review, approval and public installation are different events.

## Establish identity before changing anything

- Verify team, publisher, editor, assigned plugin ID, registered manifest path, current release, draft and review status. The name is mutable. A 64-bit identifier belongs in a string. The manifest `api` is an API contract, not the Community release number.
- Build and test in an isolated directory. Check generated output and preserve approved inputs. Do not overwrite a registered submission or a protected archive while making a QA copy. Keep the production ID in the production manifest. Record intentional QA-only differences.
- Run the inspector on the registered copy, QA copy and extracted candidate separately. Supply the trusted item ID from the existing registration or receipt for an update. Reading it from the same candidate defeats this check.

```sh
node scripts/inspect-plugin.mjs "$MANIFEST" --expect-id "$REGISTERED_ID"
```

The inspector checks selected manifest fields and relative entry files under a stable plugin directory. It rejects symlinks along entry paths, reports network and development settings and hashes the manifest, main and declared UI entries. It supports a UI string, named UI paths or a command without UI. Treat warnings as review items. It cannot check the live registration, a full archive, arbitrary imports, secrets, dependencies or publishing eligibility.

- Independently allowlist archive contents, compare file bytes, check notices and compute the archive SHA-256. Watch for generated files, extra folders, internal fixtures and hidden metadata. Preserve the exact artifact and receipt. Compare the folder Figma actually loads against the approved bytes. An archived ZIP alone cannot show which code ran.
- For an authorized update, back up the registered files and check for unexpected drift before replacing them. Reinspect, reload and test. On uncertainty, read back the actual result before retrying. Respect instructions to leave a review pending even if the dashboard allows updates.

## Give a reviewer an independent path

Describe a task and an observable change. A companion extension, external account or private file can block review. Offer a bundled sample through the same validator and mutation path as real input. Explain any required external access and provide safe test access only through the approved channel.

Element Capture's historical reviewer walkthrough opened a sample, selected parts, created native layers, changed the amount and inspected imported vectors. A separate simulated demo explained the workflow. Label simulations. Check playback without the owner's credentials. Use synthetic examples, readable type, actual controls, and a clear before and after.

Verify title, short description, formatted About, supported editors, category, tags, icon, cover, carousel order, reviewer instructions and video if requested. Retain a monitored support route. Element Capture's form required an email even though public bug reporting used GitHub Issues. Check publisher authentication and the actual contact and privacy fields early. Reconcile all network declarations with data handling, retention, third parties, telemetry and links. Avoid private filenames, document URLs and personal data in public proofs.

## Confirm availability

After an authorized submission, preserve item, receipt, timestamp, release identifier, hashes and observed state. A plugin can appear in a Published section with an In review badge. Confirm a public listing and fresh installation before updating linked stores, videos, guides and release notes. Keep a companion product's state separate. Do not announce staged features as live.
