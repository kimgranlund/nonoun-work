---
name: cloudflare-worker
description: "Set up, deploy, check, rotate or stop a Cloudflare Worker from a GitHub repo, with no secret passing through the agent. Has a tested server to copy that holds a model key for a public page. Use for \"make the chat work on GitHub Pages\", \"set up Cloudflare keys for this project\", \"turn the Worker off\". NOT for several model providers (model-gateway) or hosting a site on Cloudflare Pages."
disable-model-invocation: true
user-invocable: true
---

# cloudflare-worker

For a first try without an account, see [Try it offline](#try-it-offline). For a project, read its rules first. They win. Look for `wrangler.toml`, `wrangler.jsonc` and workflows that run Wrangler.

| You are asked to | Do |
|---|---|
| Make a Claude chat work on a public page | [Build it](#build-it), then [Set it up](#set-it-up) |
| Set up Cloudflare keys only | [Set it up](#set-it-up) steps 1, 2, 4 and 5 (Cloudflare names only). They take effect at deploy |
| Say whether it works, or why it does not | [Where it stands](#where-it-stands), then [When it fails](#when-it-fails) |
| Change a limit, change the key, turn it off | [Later](#later) |
| Replace or compare tokens, or give a running Worker one more key | [Keys and tokens](references/keys.md) |

## Rules

- **No secret passes through you.** Not in chat, a command, a file, a connector call or a page you read. The user types each one into a prompt that hides it. You list names, never values. If a secret appears in the conversation, say so and ask the user to replace it.
- **Never create a token or a key**, with a connector or in a browser: the answer or the next page shows it. You may fill in the form. Stop before the button that creates it, and look at that tab again only when the user says it is closed.
- **Never open, print or `source` a local env file.** A space after `=` can print the secret in a shell error. [Compare names and values safely](references/keys.md). If refused, give the command to the user. In the project, `git status --porcelain --ignored` shows ignored files.
- **Ask before each act that others can see or that costs money:** a new environment, a deploy, a public variable, a real message, turning it off. The user's request may already contain the yes.
- Do not weaken a limit, the origin list or the branch rule to get past a failure.

## Try it offline

In an empty folder with Node.js 22 or newer, save this bakery counter as `worker.mjs`:
```js
let visits = 0;
export default { fetch() { return new Response(String(++visits)); } };
```
Save this as `check.mjs` beside it:
```js
import worker from './worker.mjs';
for (let i = 0; i < 2; i++) {
  const reply = await worker.fetch(new Request('https://bakery.example/'));
  console.log(await reply.text());
}
```
Run `node check.mjs` there. Expect 1 then 2 on separate lines, starting over each run. This calls the handler in memory. Live Workers can restart or run in separate instances, so a real total needs shared persistent storage. **Offline work ends here for the counter.**

## Build it

For Claude chat only, with Node.js 22 or newer:

1. From this skill copy `templates/key-proxy/` to `server/key-proxy/` and `templates/deploy.yml` to `.github/workflows/deploy.yml` in the project. Adjust `FOLDER` if moved and use the default branch in the workflow.
2. Fill in `config.mjs` (the models a page may choose from, the page's own tools, the first instructions) and `wrangler.toml` (the name, the origins, the two limits). Replace `PROJECT` in both files (lowercase slug for the Worker) and `ACCOUNT` in the origin. An origin has no path: `https://ACCOUNT.github.io` lets in every page of that account.
3. Run `node --test worker.test.mjs` in `server/key-proxy/`. All tests should pass without network or key. **Offline work ends here.**
4. Prepare a build setting for the address from step 7 below. With no address the page says that no model answers. The page asks `GET /v1/messages` first: it shows the chat when `ready` is true, and offers the names in `models`. It sends one of those names as `model`; the first is used without one.
5. Before going live, check provider prices online. Estimate daily cost from the daily cap times the dearest call. Budget up to one input token per request byte (`maxBytes`), plus server instructions, tool overhead, cache charges and `maxTokens` output. Enforce a provider spend limit.

- **The server holds the list of models, the effort, the length and the first instructions,** and refuses any other field, tool or kind of content. Otherwise a stranger can use your key for anything.
- **It counts before it calls**, in one Durable Object, so calls sent together do not pass a limit. The origin check stops other sites, not scripts: a script can send any origin. The limits and the provider's own spend limit hold the cost.
- **A missing setting refuses every call.** So does a counter that does not answer.
- **It stores no address,** only a keyed hash that is cleared within two days, and it logs a failure's status alone.

## Set it up

Online from here. Use the Cloudflare connector, signed-in browser or dashboard (offer the choice once). Run GitHub commands in Bash with authenticated `gh` in the project. Use its remote for `OWNER/REPO`, default branch for `main` and account or run ID for `ID`.

1. **Account.** Read the account ID and the `workers.dev` name on Cloudflare's Workers & Pages page. With several accounts, ask which one. With no `workers.dev` name a first deploy fails: the user picks it, since every Worker of the account carries it. The account ID is not a secret.
2. **A GitHub environment, limited to the default branch.** No other branch can then read its secrets.

   ```bash
   gh api --method PUT repos/OWNER/REPO/environments/cloudflare --input - <<<'{"deployment_branch_policy":{"protected_branches":false,"custom_branch_policies":true}}'
   gh api --method POST repos/OWNER/REPO/environments/cloudflare/deployment-branch-policies -f name=main -f type=branch
   ```

   Confirm the default branch alone is allowed with `gh api --paginate repos/OWNER/REPO/environments/cloudflare/deployment-branch-policies` before adding secrets. Set the ID yourself: `gh secret set CLOUDFLARE_ACCOUNT_ID --env cloudflare --repo OWNER/REPO --body ID`.
3. **For chat only**, the user creates the model key in a dedicated provider workspace. Confirm its monthly spend limit.
4. **The Cloudflare token** (the user). Manage Account, Account API tokens, Create Token, the template "Edit Cloudflare Workers", for one account, named after the project. **It can change every Worker of that account.** So give each project its own, and keep it on GitHub alone, not in a local env file.
5. **The secrets** (the user, in a terminal). Each command asks for its value and hides it. Give each in a block of its own:

   ```bash
   gh secret set CLOUDFLARE_API_TOKEN --env cloudflare --repo OWNER/REPO
   ```

   For chat only:
   ```bash
   gh secret set ANTHROPIC_API_KEY --env cloudflare --repo OWNER/REPO
   ```

   Check each with `gh secret list --env cloudflare --repo OWNER/REPO`. If absent, check for errors or a waiting prompt. Cancel any pending prompt with Ctrl+C before pasting again.
6. **Deploy the chat proxy** after a yes, with the code on the default branch. Run `gh workflow run deploy.yml --ref main`, find its ID with `gh run list --workflow deploy.yml`, then `gh run watch ID --exit-status`.
7. **Prove it,** in this order. Use the Worker name in `wrangler.toml` and subdomain from step 1: `https://NAME.SUBDOMAIN.workers.dev/v1/messages`.
   - Retry the allowed GET below for a few minutes if a new address alternates between 200 and 404. Wait for twelve consecutive successes.
   - A GET with the page's `Origin` answers 200 and `"ready":true`. With another origin, and with none, 403.
   - An allowed-origin POST with a field the page would not send answers 400.
   - After a yes, one short real message. Only this shows that the key is accepted.
8. **Tell the page** its address, publish it, open it as a visitor and send one message there.

## Where it stands

For the chat proxy, read only. GETs count toward the request quota.

- `gh secret list --env cloudflare`, the environment's `deployment-branch-policies`, and `gh run list --workflow deploy.yml`.
- The three origin checks in step 7.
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

Read `gh run view ID --log-failed` only for logs known to contain no secrets. Fix the cause before retrying.

**The free plan's daily requests are shared by every Worker of the account** (100,000 on the day this was written; Cloudflare's page wins). One busy or attacked Worker can stop the others.

## Later

- **Change a limit:** `wrangler.toml`, `config.mjs` and the worst day's cost together, then steps 6 and 7.
- **Change the key:** the user makes a new one, then steps 5 to 7. Only then does the user delete the old one.
- **Change the first instructions or the tools:** the page and the Worker must agree, so deploy the Worker first when it accepts more, and the page first when it accepts less.
- **Turn it off now** (after a yes): disable the Worker's `workers.dev` address in Cloudflare. If the key may have leaked, the user deletes it in the provider's console, which stops the spending at once.

At the end, record in the project what is live, since when, its address and limits, and what was tried. Say what you did not check.
