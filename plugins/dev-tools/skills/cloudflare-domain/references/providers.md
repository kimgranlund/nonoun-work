# Hosting and DNS

Check the provider's current screen and linked instructions before changing settings. Run commands with an authenticated identity already authorized for the project. Never put credentials in the plan.

## GitHub Pages

1. Confirm the owner and repository with `gh repo view --json nameWithOwner,url` from the project. Inspect `gh api repos/OWNER/REPO/pages --jq '{html_url,build_type,source,cname,status,https_enforced}'`. Record the deployment revision and current domain. A missing or inaccessible Pages site needs a separate publishing decision.
2. Verify ownership where possible. Under repository Settings → Pages set the bare hostname in Custom domain. Confirm the pending association before pointing DNS. With the authorized CLI use `gh api -X PUT repos/OWNER/REPO/pages -f cname=HOST` with the actual hostname. Check branch publishing for an automatically created CNAME commit and preserve the file in subsequent builds. Actions publishing uses the Pages setting.
3. For a subdomain use the Pages account's `OWNER.github.io` name without a scheme, repository suffix or slash. Start DNS-only for direct Pages validation and certificate provisioning. Do not change an existing proxy setting silently. At an apex use the [current GitHub record set](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site) and the manual procedure below. Check for competing IPv6 routes.
4. Wait for Pages' DNS and certificate status. Confirm valid HTTPS for the intended hostname, then enable Enforce HTTPS, or use `gh api -X PUT repos/OWNER/REPO/pages -F https_enforced=true`. Read settings back. Test the old repository prefix at root and on nested paths, and check whether a project base-path setting still injects that prefix.

[GitHub Pages custom domains](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site) · [Pages REST API](https://docs.github.com/en/rest/pages/pages)

## Cloudflare Pages

Identify the production Pages project and its assigned pages.dev hostname in Workers & Pages. Choose Custom domains → Set up a custom domain, then follow the association and validation steps. Check the proposed rows and any conflict before confirming. The wizard may create DNS in the same zone. Re-read records before any manual addition. For an external subdomain use the exact CNAME the wizard supplies after associating the hostname. An apex on this service needs a Cloudflare zone in the appropriate account. Stop before a nameserver change or zone transfer. If the correct row exists but activation fails, inspect custom domain status, validation challenges, access rules and CAA. [Cloudflare Pages custom domains](https://developers.cloudflare.com/pages/configuration/custom-domains/)

## Vercel and other hosts

In the correct team and production project, open Settings → Domains. Add the hostname to the intended deployment environment. Check any proposed redirect or ownership transfer. Read the exact recommended records for this project. Add a requested verification TXT only at the specified name and preserve siblings. Use the supplied subdomain CNAME or apex addresses and proxy instructions. Wait for a valid configuration and certificate, then test the production URL. Never reuse a target from another project. For an unfamiliar host, get equivalent association, validation and recovery instructions from its current documentation before making changes. [Vercel custom domains](https://vercel.com/docs/domains/working-with-domains/add-a-domain)

## Plan a subdomain

The offline planner handles one dedicated CNAME. Use a sanitized JSON snapshot with the shape of [the Nowind fixture](../tests/nowind.json). It models a prior state, never the source for a live change. Use actual fully qualified names and only the relevant rows. Include every exact record, relevant wildcard and any delegation. Set `complete` only after checking pagination, zone boundaries and the unfiltered exact name. Set `attached` only after confirming that the correct app has accepted the binding. Use ASCII hostnames, converting international names with the provider if needed. Never include token or TXT values.

```sh
python3 -B scripts/plan.py "$BEFORE"
python3 -B scripts/plan.py "$BEFORE" --recheck "$FRESH"
```

- `keep` (0) means the explicit CNAME and proxy state match. Skip the write and verify the service.
- `create` (0) proposes adding the exact name while preserving its wildcard. Check for shadowing of wildcard descendants, managed hosts and delegated parents. Confirm that the target resolves independently without an alias loop. The planner does not check delegation, wildcard semantics or ownership.
- `review` (1) means an existing target, proxy mode or record type conflicts. Identify what uses it before proposing a replacement. A new name is often safer. Invalid input or changed inventory exits 2. Never treat a successful exit alone as authority to write.

The comparison is conservative and checks only supplied fields. Re-read the live ID, modification time and record settings too. For a change to an existing row, save its complete restorable configuration privately. For a new row, retain the new ID for a possible undo.

## Apply the approved delta

- In Cloudflare select the verified zone → DNS → Records. Filter the full hostname and check the exact name. Add the proposed record only if absent. Enter the host, target, provider-required proxy mode and approved TTL. When replacing a confirmed row, edit that row in place where possible. Check the fully expanded hostname before saving. Refresh and compare the saved values.
- With an already authorized Cloudflare API client, use the zone's DNS records list with an exact name filter and all pages. Use [create](https://developers.cloudflare.com/api/resources/dns/subresources/records/methods/create/) for a missing row or [patch](https://developers.cloudflare.com/api/resources/dns/subresources/records/methods/edit/) with the matched record ID and only approved fields. Check API success and verify with a fresh list. Never use an overwrite, broad delete or token creation to resolve an ambiguous result.
- For apex, multi-record or managed cases compare full record sets by owner name, type, value, proxy state and TTL. Preserve unrelated TXT, MX, CAA and verification records. Reconcile provider-created rows before writing. If the required changes conflict with existing services or require a deletion, explain the effect and resolve scope first. Keep rollback values for each individual delta.
- Compare `dig +short NS ZONE`, `dig @AUTHORITATIVE_NS HOST CNAME +noall +answer` and recursive A, AAAA and CNAME answers. Replace the uppercase names. For a proxied or flattened record the public CNAME can be hidden. Verify the target in the dashboard and check the public response separately. Avoid changing proxy settings just to expose DNS.

[DNS records](https://developers.cloudflare.com/dns/manage-dns-records/how-to/create-dns-records/) · [Proxy behavior](https://developers.cloudflare.com/dns/proxy-status/) · [Wildcards](https://developers.cloudflare.com/dns/manage-dns-records/reference/wildcard-dns-records/) · [Flattening](https://developers.cloudflare.com/dns/cname-flattening/)

## Checkpoint

Keep one project-private entry per step. Include UTC time, project and provider, old and desired origins, revision, observed state, approved delta, outcome, retry condition, exact undo and the next read-only command. Reference the private snapshot by location. Never copy credentials into evidence. On resumption compare the current binding and rows against both the baseline and the intended result. If neither matches, stop to reconcile concurrent work.
