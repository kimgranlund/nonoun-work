---
name: cloudflare-worker
description: "Set up, deploy, check, rotate or stop a Cloudflare Worker from a GitHub repo, with no secret passing through the agent. Has a tested server to copy that holds a model key for a public page. Use for \"make the chat work on GitHub Pages\", \"set up Cloudflare keys for this project\", \"turn the Worker off\". NOT for several model providers (model-gateway) or hosting a site on Cloudflare Pages."
disable-model-invocation: true
user-invocable: true
---

# cloudflare-worker

A Worker is a small server on Cloudflare. A project needs one when a public page must do something that needs a secret, such as asking a model. This skill sets one up, proves it works and looks after it.

| You are asked to | Do |
|---|---|
| Make a chat or another keyed call work on a public page | [Build it](#build-it), then [Set it up](#set-it-up) |
| Set up Cloudflare keys for a project | Steps 1, 2, 4 and 5 of [Set it up](#set-it-up). Say that they do nothing until something there deploys |
| Say whether it works, or why it does not | [Where it stands](#where-it-stands), then [When it fails](#when-it-fails) |
| Change a limit, change the key, turn it off | [Later](#later) |
| Replace or compare tokens, or give a running Worker one more key | [Keys and tokens](references/keys.md) |

**Read the project's own rules first.** They win over this page. Look for a Worker that is already there: `wrangler.toml`, `wrangler.jsonc`, a workflow that runs Wrangler.

## Rules

- **No secret passes through you.** Not in chat, a command, a file, a connector call or a page you read. The user types each one into a prompt that hides it. You list names, never values. If a secret appears in the conversation, say so and ask the user to replace it.
- **Never create a token or a key**, with a connector or in a browser: the answer or the next page shows it. You may fill in the form. Stop before the button that creates it, and look at that tab again only when the user says it is closed.
- **Never open, print or `source` a local env file.** With a space after `=` the shell runs the value as a command and prints it in the error. `scripts/env_keys.py list` tells names and which are the same, never a value ([how](references/keys.md)). When a command that names such a file is refused, give it to the user; `git status --porcelain --ignored` shows whether git ignores it.
- **Ask before each act that others can see or that costs money:** a new environment, a deploy, a public variable, a real message, turning it off. The user's request may already contain the yes.
- Do not weaken a limit, the origin list or the branch rule to get past a failure.

## What does each part

| Part | How |
|---|---|
| GitHub | `gh`. Take `OWNER/REPO` from the remote of the project's folder: repos with names that look alike are easy to confuse |
| Cloudflare | The user's Cloudflare connector if there is one, else a browser where the user is signed in, else the steps in the dashboard. Offer the choice once |
| The model key | The user, in the provider's console |

## Build it

For a page that asks Claude. Skip this for another kind of Worker.

1. Copy `templates/key-proxy/` into the project, for example as `server/key-proxy/`, and `templates/deploy.yml` to `.github/workflows/`.
2. Fill in `config.mjs` (the models a page may choose from, the page's own tools, the first instructions) and `wrangler.toml` (the name, the origins, the two limits). Wrangler refuses the name until `PROJECT` is replaced. An origin has no path: `https://ACCOUNT.github.io` lets in every page of that account.
3. Run `node --test worker.test.mjs` in the folder with Node.js 22 or newer. It needs no network and no key.
4. Tell the page the address, from a setting that the site's build fills in. With no address the page says that no model answers. The page asks `GET /v1/messages` first: it shows the chat when `ready` is true, and offers the names in `models`. It sends one of those names as `model`; the first is used without one.
5. Work out the worst day for the user before anything is live: calls a day × (the largest request × the input price of the dearest model + the longest answer × the output price). Read the prices on the provider's page. The largest request is `maxBytes`: count four bytes to a token, and one byte to a token as the upper bound.

What the template holds, and why:

- **The server holds the list of models, the effort, the length and the first instructions,** and refuses any other field, tool or kind of content. Otherwise a stranger can use your key for anything.
- **It counts before it calls**, in one Durable Object, so calls sent together do not pass a limit. The origin check stops other sites, not scripts: a script can send any origin. The limits and the provider's own spend limit hold the cost.
- **A missing setting refuses every call.** So does a counter that does not answer.
- **It stores no address,** only a keyed hash that is cleared within two days, and it logs a failure's status alone.

## Set it up

1. **Account.** Read the account ID and the `workers.dev` name on Cloudflare's Workers & Pages page. With several accounts, ask which one. With no `workers.dev` name a first deploy fails: the user picks it, since every Worker of the account carries it. The account ID is not a secret.
2. **A GitHub environment, limited to the default branch.** No other branch can then read its secrets.

   ```bash
   gh api --method PUT repos/OWNER/REPO/environments/cloudflare --input - <<<'{"deployment_branch_policy":{"protected_branches":false,"custom_branch_policies":true}}'
   gh api --method POST repos/OWNER/REPO/environments/cloudflare/deployment-branch-policies -f name=main -f type=branch
   ```

   Read the policy back. Set the ID yourself: `gh secret set CLOUDFLARE_ACCOUNT_ID --env cloudflare --repo OWNER/REPO --body ID`.
3. **The model key** (the user). In a workspace made for this alone, with a monthly spend limit. The limit is the last thing between a mistake and the bill, so ask whether it is set.
4. **The Cloudflare token** (the user). Manage Account, Account API tokens, Create Token, the template "Edit Cloudflare Workers", for one account, named after the project. **It can change every Worker of that account.** So give each project its own, and keep it on GitHub alone, not in a local env file.
5. **The secrets** (the user, in a terminal). Each command asks for its value and hides it. Give each in a block of its own:

   ```bash
   gh secret set CLOUDFLARE_API_TOKEN --env cloudflare --repo OWNER/REPO
   ```

   ```bash
   gh secret set ANTHROPIC_API_KEY --env cloudflare --repo OWNER/REPO
   ```

   After each one, `gh secret list --env cloudflare --repo OWNER/REPO`. **A missing name means that the prompt still waits in that terminal.** The user ends it with Ctrl+C before pasting anything else there, or it takes the wrong secret.
6. **Deploy** (after a yes), when the code is on the default branch: `gh workflow run chat-proxy.yml --ref main`, then `gh run watch ID --exit-status`.
7. **Prove it,** in this order. The address is `https://NAME.ACCOUNT-NAME.workers.dev/v1/messages`.
   - Wait for twelve good answers in a row. A new address flips between 200 and Cloudflare's own 404, `error code: 1042`, for a few minutes.
   - A GET with the page's `Origin` answers 200 and `"ready":true`. With another origin, and with none, 403.
   - A POST with a field the page would not send answers 400.
   - After a yes, one short real message. Only this shows that the key is accepted.
8. **Tell the page** its address, publish it, open it as a visitor and send one message there.

## Where it stands

Reads only, and none costs money:

- `gh secret list --env cloudflare`, the environment's `deployment-branch-policies`, and `gh run list --workflow chat-proxy.yml`.
- The two GETs of step 7.
- With a connector: the Worker's date, the names of its secrets, its requests and errors.

## When it fails

| You see | It is |
|---|---|
| A first deploy fails and names a subdomain | The account has no `workers.dev` name: step 1 |
| `Authentication error` in the deploy | The token is of another account, or lacks the Workers permission: step 4 |
| 404, `error code: 1042` | A new address that has not spread yet, or a wrong name |
| 403, `origin` | The page's origin is not in `ALLOWED_ORIGINS`, or it has a path or a slash at the end |
| `"ready":false`, or 503 `setup` | The key, a limit or the store is not set. The key goes in after the deploy, so read that step of the run |
| 503, `count` | The Durable Object does not answer: the `migrations` part of `wrangler.toml` |
| 502, `upstream` | The provider refused the call. The Worker's log has the status: 401 is the key, 400 the request |
| 429, `limit` | A visitor's or the day's limit, until midnight UTC |

Read `gh run view ID --log-failed`, fix the cause, and do not run the same thing again unchanged.

**The free plan's daily requests are shared by every Worker of the account** (100,000 on the day this was written; Cloudflare's page wins). One busy or attacked Worker can stop the others.

## Later

- **Change a limit:** `wrangler.toml`, `config.mjs` and the worst day's cost together, then steps 6 and 7.
- **Change the key:** the user makes a new one, then steps 5 to 7. Only then does the user delete the old one.
- **Change the first instructions or the tools:** the page and the Worker must agree, so deploy the Worker first when it accepts more, and the page first when it accepts less.
- **Turn it off now** (after a yes): disable the Worker's `workers.dev` address in Cloudflare. If the key may have leaked, the user deletes it in the provider's console, which stops the spending at once.

At the end, record in the project what is live, since when, its address and limits, and what was tried. Say what you did not check.
