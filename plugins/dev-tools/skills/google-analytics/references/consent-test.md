# The consent test

`scripts/consent.mjs` opens the site in a real browser as three visitors: one who does not choose, one who says yes and later takes it back, and one who says no. It answers every measuring request itself, so Google never gets one.

## What it does in each state

| State | What the test does | What must be true |
|---|---|---|
| First load | Opens every page of the plan, then tries every event, without a choice | No request and no measuring cookie |
| Accept | Presses the yes on the first page | One `page_view`, and cookies only where the plan puts them |
| Reload | Loads the page again after a yes, and after a no | The choice holds, the page does not ask again, and `page_view` counts once |
| Decline | Presses the no, tries the events in that tab and in new ones | No request and no measuring cookie |
| Withdrawal | Takes the yes back, tries the events in that tab and in new ones, loads again | No request, and the cookies are gone |

After the yes each event gets a new tab and one try. It must be sent once, with the parameters of the plan and to the ID of the plan. So a wrong name shows as two findings: the planned one was never seen, and another one is not in the plan.

## What a finding often means

| Finding | Usual cause |
|---|---|
| Requests before any choice | The tag is in the page itself, or an old one stayed on one page. Consent mode in its advanced form also sends requests while consent is denied: Google calls them cookieless pings. Say so, and let the user decide whether that is what the privacy text promises |
| Requests after declining | The no is saved but not read, or an event goes past the function that checks it |
| Requests after withdrawing | The library is still in memory. Set `window['ga-disable-G-...'] = true`, or load the page again |
| Cookies stay after withdrawing | They are deleted on another path or domain than the one they were set on |
| An event is sent twice | Two listeners, two tags, or a tag beside a container |
| Tried, never seen | Another name, a condition that was not met, or a listener that is added later. Look at the event's "only if" in the audit |

## What it cannot see

- What a container sends. A site with Google Tag Manager loads its tags from Google, and this test answers with nothing in their place. It says so in the report.
- What the stream adds by itself, because the setting is behind the login.
- A choice inside an iframe of another host. Many ready-made consent banners are built that way. The test then ends with 2, because it does not find the control or cannot load it. Report the consent as "unverified". When the banner is loaded as a script from another host, name that host with `--allow`.
- A request sent while a page closes: it sees that a connection to a measuring host was tried, and stops it, but not what was in it.
- Other trackers. They are stopped and listed at the end of the report, and nobody has judged them.
- Other browsers. It is Chromium only.

A site that measures through its own host cannot be tested on its public address, because the test cannot stop those requests without stopping the site. It refuses and ends with 2. Use `--from` with a copy.

`--wait` is how long it listens in each state. Google's library collects events for about 5 seconds before it sends them, so a shorter wait with that library shows a clean page that is not clean.

## The two walls

Every request is stopped inside the browser unless it goes to the site itself or to a host named with `--allow`, and even those get only requests that read. Behind that, the browser resolves every other host to this machine, where a listener notes the name and hangs up. `--allow` is for a framework or a font, never for a measuring host: the test stops when a measuring request would go to an allowed host.

## Its own tests

From the skill folder:

```
node --test tests/audit.test.mjs tests/judge.test.mjs tests/starter.test.mjs
node tests/verify-consent.mjs <folder with Playwright>
```

The second one runs the test on [the example site](../examples/site/index.html) as it is, and with one fault planted at a time. Add part of a case's name to run only that one.
