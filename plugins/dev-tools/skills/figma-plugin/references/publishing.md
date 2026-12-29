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

## What unlocks each link and claim

The [publishing guide](https://help.figma.com/hc/en-us/articles/360042293394-Publish-plugins-to-the-Figma-Community) puts a new plugin into the Published section with an In review badge. That is the publisher's own list, not the public page. While it says In review, every install claim stays blocked. Content that does not depend on the plugin may go live at any time.

| Item | Unlocked by | Until then |
| --- | --- | --- |
| Install link or button, on the site or in a README | The plugin's own Community page, opened signed out, offers it, and a fresh install works | "Coming to Figma Community", without a link |
| The same claim in another product's listing | The same page. The other product's approval does not count | The other listing says that the plugin is separate and not out yet |
| Release note "Published" | The public page, on or after that day | "Submitted for review", with the day |
| Artwork or video that says or shows "available", or ends on an install link | The public page | Leave the claim out, or keep the artwork back |
| Artwork that names a version or shows a screen | The public release has that version and that screen | Show the public release |
| Artwork that shows the workflow without an install claim | Nothing. Label a simulation as one | It may go live |
| Reviewer fallback, such as a bundled sample | It works in the exact submitted build, without a login or a companion | Do not submit. It does not wait for any approval |
| Support page: contact, privacy, terms, reading a file format | Nothing | It may go live, and the reviewer needs it |
| Support page: steps that begin with installing the plugin | The public page | Say at the top that the plugin is not out yet |

A page that tells people to run the plugin, and does not say that it is not out yet, makes an install claim.

When the public page is confirmed, look again at exactly the items that still say "coming" and at the artwork that shows another version. Example: a site has a line "coming to Community", a cover picture with that badge, a help section with the same words, a sample file and a web demo. With the listing confirmed, look again at the line, the cover and the help section. The sample and the demo stay as they are. If one item also needs a companion that is still in review, it waits.

`dev-tools:release-reconciliation` makes this list from a record of the pages, if it is installed. Without it, go through the table once for each item.
