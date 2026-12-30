---
name: google-analytics
description: "Plan, set up and check a site's Google Analytics (GA4): events, property, dashboard, what the code sends, whether consent holds. NOT for interpreting report numbers."
---

# google-analytics

Answer two questions about a site, with evidence: what does it measure and what for, and does it send anything without permission? The result is one report, made from [the form](templates/report.md).

It can also guide a new property and a first dashboard: [setting up](references/set-up.md). That part changes things in the user's account, so each step there needs the user's yes. The audit itself changes no setting and reads no report. It says which steps are left for somebody with access.

## Rules

- **Checking only reads.** The audit and the consent test change nothing in the project. Keep the plan and the report outside the project unless the user wants them in it. Change the site only when asked, after the report.
- **No measuring request leaves the machine.** Try events only with `consent.mjs`. A press on a live page in an ordinary browser counts as a visitor and stays in the reports.
- **Name no number from a report.** A fact behind a login counts only from a dated note by somebody who looked. Without one it is "unverified", with the step that would check it.
- **"Nothing found" needs what was looked at.** Both scripts end with a list of what they did not look at. Take it into the report.
- **Use what the project has.** The audit lists the project's own event list, checks and notes. Read them first, and name every difference from the code instead of picking a side.
- **No personal data in events.** No names, addresses, typed text, captured content or addresses with a query. Say so when an event carries one.

## What it needs

Node 20 or newer (tried with 24). The consent test also needs a folder with Playwright and its Chromium, and Google's own library, saved once. Ask before you install anything. Without Playwright, do the audit, and report the consent test as "unverified".

```
curl -o <folder outside the project>/gtag.js "https://www.googletagmanager.com/gtag/js?id=G-0000000000"
```

The ID is made up, so this counts no visit. The test puts the site's ID in its place. It uses Google's file because cookies and requests come from there, and a copy written by hand would only show what its writer believed.

## Steps

Run the commands from this skill's folder. Take a fresh copy of the project, not the folder somebody works in.

1. **List what is there**, in the code and on the public page. They can differ: a release may be old, or a tag may come from the host.

   ```
   node scripts/audit.mjs <folder>
   node scripts/audit.mjs https://site.example/app/
   ```

   You get the tags, the consent commands and controls, and every event with its trigger, its conditions and its parameters. With or without a plan, a `FOUND` line names repeated loads of the same literal GA4 ID and their locations. A loader and its matching config count once. The audit counts each HTML page with its directly linked scripts, and each app page with its parent layouts. It flags uncertain combinations separately when it cannot tell which files run together. Look up each trigger it could not work out.

2. **Write the plan.** Copy [the example](examples/site/plan.json) and change it with [the plan's rules](references/plan.md). Start from the questions. An event that answers none of them should go, and a question without an event is a gap. Ask the user what they would do differently after a high or a low number. If they do not know yet, propose an answer and mark it "proposed".

3. **Compare the plan with the code.**

   ```
   node scripts/audit.mjs <folder> <plan.json>
   ```

4. **Test consent and events in a browser.** Read [what the test does and cannot see](references/consent-test.md) before you explain a finding.

   ```
   node scripts/consent.mjs <plan.json> --playwright <folder> --library <gtag.js>
   ```

   It also names each event that is wired but has no control on any page. The audit alone cannot tell that, because it does not run the page.

   It opens the public pages. Add `--from <folder>` to take the site from a copy instead, for example to test a fix.

5. **Compare the privacy text.** Read it on the site and hold it against what steps 1 and 4 showed: which events, which cookies, who gets the data, how to take a yes back. How long a cookie lives is `cookie_expires` in the audit's `config` or `set` line. Without it, Google's default is [two years](https://developers.google.com/analytics/devguides/collection/ga4/reference/config). This is reading, not a script. You are not giving legal advice, so report differences and not whether the text is enough.

6. **List what is behind the login** with [these steps](references/behind-a-login.md).

7. **Show that nothing changed.** Run step 1 again. The same fingerprint means the same files were read. For a copy with git, `git status --porcelain --ignored` before and after must match too.

Both scripts end with 0 for no finding, 1 for findings and 2 when they could not judge. Never report a 2 as a pass.

## A site without a tag

"No tag" is a full answer. Write the plan with `"measurementId": null` and `"consent": null`, and with the events that the questions would need. The audit then names each event that is not wired yet: that is the list of gaps. The consent test still runs. It shows whether the page sends anything and whether each planned control is there. Its states around a choice are "not applicable", which is not a pass.

## After the report

Offer the fixes in this order: anything sent before a yes or after a no, then wrong and double events, then gaps, then events nobody uses. Test a fix with `--from` before it goes live. A release needs its own yes from the user.

When the site has moved, or shares a domain with other sites, read [one domain, several sites](references/plan.md#one-domain-several-sites) first.

For a site that starts from nothing, [the example's script](examples/site/analytics.js) is a small starter to copy: it loads Google's library only after a yes, keeps the cookies on the site's path and sends no query. Change the ID, the address and the events, then run step 4.
