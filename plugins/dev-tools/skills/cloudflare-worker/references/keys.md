# Keys and tokens of a Worker that already runs

Cloudflare's pages and Wrangler 4.176 were read on 2026-12-30. Use Python 3.9+ on macOS or Linux with Git for local files. Online commands need authenticated GitHub CLI or Node.js with npm and authenticated Wrangler, as shown. The user types every value. You see names only.

## Which projects share a token?

One token for several projects means that a leak in one opens all, and a replacement breaks all. GitHub can't tell you: it never shows a secret again. Local env files can be compared. SKILL is the full path of this skill's folder:

```bash
python3 SKILL/scripts/env_keys.py list /path/one/.env /path/two/.env
```

It prints names and which hold the same value. Lines that are no plain `NAME=value` appear by number only, because a piece of a key can look like a name. It also points out plain lines that a shell would run or change in part. It is no full shell check, so do not `source` the file after a clean answer either. It reads only the files you name: say which ones you did not look at.

## Replace a Cloudflare token

"Roll" keeps the permissions, makes a new value and [invalidates the old one](https://developers.cloudflare.com/fundamentals/api/how-to/roll-token/). That page describes a user's own tokens. For tokens of an account, which this skill uses, the [API has the same call](https://developers.cloudflare.com/api/resources/accounts/subresources/tokens/subresources/value/methods/update/). Expect the old one to stop at once. So find every place that uses the token first: the GitHub environment, a local env file, another machine. Between the roll and the last place, deploys fail. The running Worker does not need the token and keeps answering.

1. Ask for a yes, and name the places.
2. The user opens the token in Cloudflare, chooses Roll and copies the new value. It is shown once. Do not look at that page.
3. The user puts it in each place, one command at a time:

   ```bash
   gh secret set CLOUDFLARE_API_TOKEN --env cloudflare --repo OWNER/REPO
   ```

   ```bash
   python3 SKILL/scripts/env_keys.py set /path/to/.env CLOUDFLARE_API_TOKEN
   ```

   The second one is an exception, for a project that already keeps the token in a local file: GitHub alone is better. It asks for the value and hides it, and changes one line. It refuses a file that Git would commit, and one with a line it can't read for sure, such as a key over several lines. Beside a bare repository it always refuses, because Git can't answer there. Give the user the full path in place of SKILL.
4. Prove it with a deploy, after a yes. A saved secret is not yet a working one.

**To give two projects a token each:** the user makes a new token for each of them, puts each in its places, and proves both with a deploy. Then the user deletes the shared one.

If the user checks a token by hand: one made under Manage Account is known only to `/accounts/ACCOUNT_ID/tokens/verify`. The address `/user/tokens/verify` calls it invalid, though it works. In a shell the command would keep the token in the history, so prefer the deploy.

## Give a running Worker one more key

For example the key of a second provider.

1. **Look that the Worker exists, by its exact name:** `npx wrangler secret list --name NAME`. This matters, because `secret put` with a name that does not exist offers to make a new, empty Worker. When nobody can answer, as in a script or in your shell, it makes one without asking.
2. Ask for a yes. `secret put` puts a new version live at once.
3. The user runs it and types the value: `npx wrangler secret put NEW_KEY --name NAME`. Then list the names again.
4. Save it in the GitHub environment too, and add it to the workflow: the check at the start, and a step that gives it to the Worker. Otherwise a Worker that is made anew comes back without it.
5. Say that the key does nothing until the code reads it. Set the provider's spend limit before that.
