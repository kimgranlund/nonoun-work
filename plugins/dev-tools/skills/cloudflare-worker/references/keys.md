# Keys and tokens of a Worker that already runs

Cloudflare's pages and Wrangler 4.176 were read on 2026-12-30. The user types every value. You see names only.

## Which projects share a token?

One token for several projects means that a leak in one opens all, and a replacement breaks all. GitHub can't tell you: it never shows a secret again. Local env files can be compared:

```bash
python3 scripts/env_keys.py list /path/one/.env /path/two/.env
```

It prints names, "set" or "empty", and which are the same. It also names lines that a shell would run instead of read. It reads only the files you name, so say which ones you did not look at.

## Replace a Cloudflare token

"Roll" keeps the permissions, makes a new value and **stops the old one at once**. So find every place that uses the token first: the GitHub environment, a local env file, another machine. Between the roll and the last place, deploys fail. The running Worker does not need the token and keeps answering.

1. Ask for a yes, and name the places.
2. The user opens the token in Cloudflare, chooses Roll and copies the new value. It is shown once. Do not look at that page.
3. The user puts it in each place, one command at a time:

   ```bash
   gh secret set CLOUDFLARE_API_TOKEN --env cloudflare --repo OWNER/REPO
   ```

   ```bash
   python3 scripts/env_keys.py set /path/to/.env CLOUDFLARE_API_TOKEN
   ```

   The second one is only for a project that keeps the token in a local file. It asks for the value and hides it, changes one line, and refuses a file that Git would commit.
4. Prove it with a deploy, after a yes, or with `wrangler whoami` in a run that has the token. A saved secret is not yet a working one.

To give two projects a token each, make a second token for one of them. Do not roll the shared one before both have their own.

If the user checks a token by hand: one made under Manage Account is known only to `/accounts/ACCOUNT_ID/tokens/verify`. The address `/user/tokens/verify` calls it invalid, though it works. In a shell the command would keep the token in the history, so prefer the deploy.

## Give a running Worker one more key

For example the key of a second provider.

1. **Look that the Worker exists, by its exact name:** `npx wrangler secret list --name NAME`. This matters, because `secret put` with a name that does not exist offers to make a new, empty Worker. When nobody can answer, as in a script or in your shell, it makes one without asking.
2. Ask for a yes. `secret put` puts a new version live at once.
3. The user runs it and types the value: `npx wrangler secret put NEW_KEY --name NAME`. Then list the names again.
4. Save it in the GitHub environment too, and add it to the workflow: the check at the start, and a step that gives it to the Worker. Otherwise a Worker that is made anew comes back without it.
5. Say that the key does nothing until the code reads it. Set the provider's spend limit before that.
