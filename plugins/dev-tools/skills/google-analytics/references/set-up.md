# Setting up a property and a dashboard

These steps change the user's Google account. The user signs in, accepts every agreement and gives a yes before anything is created. They were done in a browser on 2026-12-30 for six new properties and one dashboard. Google moves its buttons often: when a name is different, look instead of guessing.

## Whose account?

One login can open accounts of several clients or employers. Ask for the account's name before you open the console, and compare it on every page before you change something. A property in the wrong account is hard to notice later. Look through the account's properties and their streams first: the site may already have one.

## A property for one site

1. Admin, Create, Property. Name it after the site, and set the time zone and the currency. The time zone decides where a day ends in every report, so use the same one for sites that will be compared.
2. Industry, size and goals only choose which reports Google shows. The user answers them.
3. Create a web stream with the public address.
4. **Enhanced measurement is on by default.** It [adds events by itself](https://support.google.com/analytics/answer/9216061), such as outbound clicks and search terms. Compare them with the plan and the privacy text, and let the user decide. If the plan names every event, turn it off.
5. Wait until the page has settled, open the stream again and read back the address, the Measurement ID and that switch. Read too early, the switch showed "off" when it was on.
6. Write down for each site: account, property, property ID, Measurement ID, address, time zone, the switch and the day. The Measurement ID is no secret. It stands in the public page.

A property measures nothing yet. Next come the plan and the code, then the consent test.

## A first dashboard

Data Studio, called Looker Studio before, makes a report from [a link](https://developers.google.com/data-studio/integrate/linking-api). Fill in the two numbers and the names:

```
https://datastudio.google.com/reporting/create?c.mode=edit&r.reportName=REPORT&ds.connector=googleAnalytics&ds.accountId=ACCOUNT&ds.propertyId=PROPERTY&ds.datasourceName=SITE&ds.refreshFields=true
```

- The account ID and the property ID are plain numbers from Admin. The property ID is not the `G-` ID.
- Without `ds.refreshFields=true` the charts of a new report ended in a data set error. An alias such as `ds.ds0.` was refused there: it belongs to an existing template.
- With several Google logins, check which one is active. `/u/1/` or `/u/2/` after the host chooses another.
- The link only makes a draft. The first save asks the user to accept terms, so stop there. After that, changes are saved by themselves.

**What to put on it:** only what answers the plan's questions. A small start is visitors, sessions, page views, visitors by day, pages, sources, events, and a control for the dates. For several sites, one page for each, all built the same.

**When you build it in a browser for the user:**

- Remove a chart with Delete. Backspace can leave the report.
- Choose a field by its full name and read it back. A search for "Views" also offers "Views per session".
- Check the finished page: open it for reading, change the dates and see every chart follow, then compare the event counts with Reports, Events for the same dates.
- Open Share and read who has access. Change nothing there without the user's word.

**Say with the numbers** the first day with data, that only visitors who agreed are counted, and that a new property's first visits are often the makers' own.
