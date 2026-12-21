# Evidence record

One record per launch configuration. `scripts/verify.mjs` prints these fields in this order.

| Field | What it holds |
| --- | --- |
| command | The exact command, with the Playwright project and any `--extension` path |
| build | Manifest name and version, and a hash of the build's files |
| shipping manifest | Whether the loaded manifest carries a test override (step 2 of the procedure) |
| browser | Browser and version, from the running browser, not the package version |
| launch | Channel, headless, viewport, emulated scale and every launch argument |
| installed | The path loaded and the extension id it got |
| listener | Whether the worker had registered the action listener |
| toolbar | How the action ran: simulated (`Extensions.triggerAction`) or native (a person clicked) |
| intendedTab | The UI appeared on the intended tab and not on the decoy |
| shadow | The root is closed, and how the controls were found |
| viewport | CSS viewport (`innerWidth` x `innerHeight`) |
| reportedScale | `devicePixelRatio` as the page reports it |
| bitmap | Decoded size of the `captureVisibleTab` PNG |
| measuredScale | `bitmap / viewport`, on x and y separately |
| dprCrop | The target cropped with scale = `devicePixelRatio`, and its verdict |
| measuredCrop | The target cropped with the measured scale, and its verdict |
| download | The downloaded file, its decoded size and its verdict against the target, out to all four edges |
| clipboardPregranted | Pre-granted access: the panel's status and the text read back, its bitmap size and both scales checked against the measured ones |
| clipboardDenied | Simulated denial: how it was simulated, the panel's status, the sentinel still on the clipboard |
| nativePrompt | Observed by a person in a normal Chrome profile, or unverified with the outstanding step |
| cleanup | Profile and downloads folder removed |

## A recorded run

Recorded on 2026-12-18 with Playwright 1.66.0 and Chromium 160.0.8195.19, headless, macOS arm64.
Both configurations used a 1000 x 650 CSS viewport and `deviceScaleFactor: 2`; the target is a
120 x 60 CSS px block at (100, 80). These numbers describe that browser build only; record your own.

| Configuration | Reported DPR | Decoded bitmap | Measured scale | DPR crop | Measured crop |
| --- | --- | --- | --- | --- | --- |
| Emulated scale only | 2 | 1000 x 650 | x 1, y 1 | (200, 160) 240 x 120: background, wrong | (100, 80) 120 x 60: matches |
| Also `--force-device-scale-factor=2` | 2 | 2000 x 1300 | x 2, y 2 | (200, 160) 240 x 120: matches | (200, 160) 240 x 120: matches |

The emulated scale changed what the page reported but not the captured bitmap, so a crop that
assumed `devicePixelRatio` read the page background. Only the measured scale was right in both
configurations. In both, the toolbar invocation was simulated with `Extensions.triggerAction`, the
clipboard denial with `Browser.setPermission`, and the native permission prompt stayed unverified.
