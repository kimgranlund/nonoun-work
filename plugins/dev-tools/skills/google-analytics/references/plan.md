# The event plan

One JSON file says what the site measures and why. Both scripts read it, and both refuse a plan with a missing or unknown key. Start from [the example](../examples/site/plan.json).

| Key | What to write |
|---|---|
| `site` | The full public address, with a `/` at the end |
| `pages` | Every page to look at, relative to `site`. `"./"` is the start page and comes first: the choice is made there |
| `measurementId` | The `G-` ID, or `null` when there is none |
| `consent` | `null` when the site asks nothing. Otherwise see below |
| `questions` | What somebody wants to know: `question`, `metric`, `events`, `decision` |
| `events` | `name`, `trigger`, `params`, `steps` |

`page_view` needs no entry in `events`. Google's library sends it by itself.

## Questions first

- `question`: in the user's words.
- `metric`: the number that answers it, with what it is divided by. "Share of visits with `demo_complete` among visits with `demo_start`" can be read later. "Engagement" cannot.
- `events`: the events that number needs, or `page_view`.
- `decision`: what changes when the number is high or low. Without one the question is curiosity, and the event is a cost without a use.

## Consent

`accept`, `decline` and `withdraw` are lists of selectors, pressed in order on the first page. When the choice sits behind a settings button, that button comes first in the list. `cookieDomain` and `cookiePath` say where the measuring cookies should live. A site under a path of a shared host, such as a project page on GitHub Pages, should keep them on that path. Otherwise every other site on the host gets them.

A leading dot in `cookieDomain` means every host below the domain. Google's setting `cookie_domain: 'auto'` does that. `'none'` keeps the cookie on the one host.

## One domain, several sites

`one.example.com` and `two.example.com` are two sites with one parent. Google's default, `'auto'`, [stores the cookie on the parent](https://developers.google.com/analytics/devguides/collection/ga4/reference/config), so each site gets the other's cookies, and a no on one leaves or deletes what the other set. Unless the user wants one visitor counted across all of them, write the site's own host in `cookieDomain`, without a leading dot, and set `cookie_domain: 'none'` in the code. The consent test then names every cookie that lands on the parent.

**After a move to a new address** look at three things there, because each fails without an error:

- Does the tag still run? Many sites measure only on a fixed address, like the example's `BASE`. The consent test on the new address then says "no page_view after accepting".
- Is the visitor asked again? A choice is saved for one host, so the new one does not know it.
- Do the stream's address in Google Analytics, the privacy text and the plan's `site` name the new address?

## Steps

`steps` say how to try the event, one after the other: `click #demo`, or a DOM event and a selector, such as `ended video` or `change #size`. The first step's selector is also how the scripts find the pages that have the control. Choose the event the code listens to, and use its own events for what a test cannot do by hand, such as watching a video to its end.

## Names

Google's limits, read on 2026-12-28 in [event names](https://support.google.com/analytics/answer/13316687) and [limits](https://support.google.com/analytics/answer/9267744):

- A name starts with a letter, holds only letters, digits and `_`, and has at most 40 characters. Capitals count, so `Demo` and `demo` are two events.
- An event carries at most 25 parameters. A parameter's name has at most 40 characters and its value at most 100.
- Some names are reserved. The audit reports the reserved event names and prefixes.
- Google uses some names itself, such as `click`, `file_download`, `video_start` and `form_submit`, when [enhanced measurement](https://support.google.com/analytics/answer/9216061) is on. A site that sends the same name mixes two meanings in one row. The audit names them as a question, because the setting is behind the login.

A pattern that lasts is `<thing>_<what happened>`: `demo_start`, `guide_open`. Put the variant in a parameter and not in the name: `size_choose` with `size`, not `size_choose_large`.

## Parameters

List every parameter the event may carry. Anything else that goes out is a finding. A parameter shows in reports only after somebody registers it as a custom dimension, which is behind the login.

Keep values to a short list of known words. Free text, a file name, an address with a query or an ID of a person does not belong in an event.
