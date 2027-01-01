# What is behind the login

Nothing here can be seen from the code or the public page. Put every row into the report as "unverified", with its step, until somebody with access sends a dated note of what they saw. Do not ask for a password or a key.

Menu names and delays come from Google's public help, read on 2026-12-28. They were not tried in an account.

| What to check | Step | API, for a project that has authorized access |
|---|---|---|
| The ID in the code belongs to the right property and stream | Admin, Data collection and modification, Data streams, open the stream: its address and its Measurement ID match the site | `properties.dataStreams.list` (Admin API v1beta) |
| What the stream adds by itself | The same page, Enhanced measurement: note each switch. `page_view` on a change of the browser history, `click`, `file_download` and `video_start` can repeat the site's own events | `properties.dataStreams.getEnhancedMeasurementSettings` (v1alpha) |
| How long data is kept | Admin, Data Settings, Data Retention: note the period and compare it with the privacy text | `properties.getDataRetentionSettings` (v1beta) |
| Which events count as key events | Admin, Data display, Events: the ones with a star | `properties.keyEvents.list` (v1beta) |
| Parameters can be used in reports | Admin, Custom definitions: one entry for each parameter that a question needs | `properties.customDimensions.list` (v1beta) |

## Do the events arrive?

These are four checks, not one. In one project Realtime showed visits while the standard reports were still empty, and later one card stayed empty while the totals beside it were right.

1. **Realtime.** The maintainer opens the public site, says yes and presses each control once. Reports, Realtime then shows each event name within a few minutes, and keeps the last 30 minutes. API: `properties.runRealtimeReport` with `eventName` and `eventCount`. This is a real visit, so the maintainer decides to make it, not you.
2. **The standard report.** Processing takes [24 to 48 hours](https://support.google.com/analytics/answer/11198161). After that, the Events report for that day shows the same names. API: `properties.runReport` for one dated day with `eventName` and `eventCount`.
3. **Each card that a question uses.** Open its full report and compare the total for the same dates. An empty card beside a filled report is a fault of that card or its filter, not of the tag.
4. **A no stays a no.** The maintainer declines in a private window and presses a control. Realtime must not show a new event from that visit. On a busy site this cannot be told apart from others, so the consent test is the better proof.

For each one note the date, the dates of the report, the name of the property and what was seen. A number without its dates proves nothing later.

Sources: [data streams](https://support.google.com/analytics/answer/9304153), [data retention](https://support.google.com/analytics/answer/7667196), [key events](https://support.google.com/analytics/answer/13128484), [custom definitions](https://support.google.com/analytics/answer/14240153), [Realtime](https://support.google.com/analytics/answer/9271392), [Admin API](https://developers.google.com/analytics/devguides/config/admin/v1/rest), [Data API](https://developers.google.com/analytics/devguides/reporting/data/v1/rest).
