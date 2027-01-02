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

Use Node 22+. For live consent checks set PW_PROJECT to a Playwright folder with Chromium and LIBRARY to a fresh file outside the project. Download once with network access. Ask before installing. Without either prerequisite, audit locally and mark consent unverified.

```
curl -f -o "$LIBRARY" "https://www.googletagmanager.com/gtag/js?id=G-0000000000"
```

The test replaces the made-up ID with the site's. For an offline rehearsal skip curl, use Playwright with Chromium and set LIBRARY to `tests/fixtures/library.js`. This cannot prove Google's cookie or request behavior.

## Steps

Run from the skill folder. Set COPY to a fresh project copy and PLAN to a JSON file outside it. Use absolute paths. In a git copy record `git status --porcelain --ignored` now.

1. **List what is there.** Run the second command only for a public check with SITE set to the live URL. Hosted tags may differ.

   ```
   node scripts/audit.mjs "$COPY"
   node scripts/audit.mjs "$SITE"
   ```

   The audit lists detected tags, consent commands, controls, events, triggers, conditions and parameters. With or without a plan, a `FOUND` line names repeated loads of the same literal GA4 ID and their locations. A loader and its matching config count once. The audit counts each HTML page with its directly linked scripts, and each app page with its parent layouts. It flags uncertain combinations separately when it cannot tell which files run together. Look up each trigger it could not work out.

2. **Write the plan.** Copy [the example](examples/site/plan.json) and change it with [the plan's rules](references/plan.md). Start from the questions. An event that answers none of them should go, and a question without an event is a gap. Ask the user what they would do differently after a high or a low number. If they do not know yet, propose an answer and mark it "proposed".

3. **Compare the plan with the code.**

   ```
   node scripts/audit.mjs "$COPY" "$PLAN"
   ```

4. **Test consent and events in a browser.** Read [what the test does and cannot see](references/consent-test.md) before you explain a finding.

   ```
   node scripts/consent.mjs "$PLAN" --playwright "$PW_PROJECT" --library "$LIBRARY" --from "$COPY"
   ```

   It also names planned events with no control on any page. The audit alone cannot run the page.

   Use a built site with index.html at the copy root. Omit `--from "$COPY"` only for a public check with the real library.

5. **Compare the privacy text.** Read it on the site and hold it against what steps 1 and 4 showed: which events, which cookies, who gets the data, how to take a yes back. How long a cookie lives is `cookie_expires` in the audit's `config` or `set` line. Without it, Google's default is [two years](https://developers.google.com/analytics/devguides/collection/ga4/reference/config). This is reading, not a script. You are not giving legal advice, so report differences and not whether the text is enough.

6. **List what is behind the login** with [these steps](references/behind-a-login.md).

7. **Show that nothing changed.** Run step 1 again. The same fingerprint means the same files were read. Repeat the git check inside the copy and compare.

Both scripts end with 0 for no finding, 1 for findings and 2 when they could not judge. Never report a 2 as a pass.

## A site without a tag

"No tag" is a full answer. Write the plan with `"measurementId": null` and `"consent": null`, and with the events that the questions would need. The audit then names each event that is not wired yet: that is the list of gaps. For a local trial use `"site": "https://shop.invalid/"` and `"pages": ["./"]`. Check the controls with step 4. Its states around a choice are "not applicable", which is not a pass.

## After the report

Offer the fixes in this order: anything sent before a yes or after a no, then wrong and double events, then gaps, then events nobody uses. Test a fix with `--from` before it goes live. A release needs its own yes from the user.

When the site has moved, or shares a domain with other sites, read [one domain, several sites](references/plan.md#one-domain-several-sites) first.

For a site that starts from nothing, [the example's script](examples/site/analytics.js) is a small starter to copy: it loads Google's library only after a yes, keeps the cookies on the site's path and sends no query. Change the ID, the address and the events, then run step 4.
