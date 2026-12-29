---
name: cloudflare-domain
description: "Connect, migrate, diagnose, verify or retire a Cloudflare-managed custom domain. Includes GitHub Pages, Cloudflare Pages, Vercel and optional Google Search Console verification and sitemap submission."
disable-model-invocation: true
user-invocable: true
---

# Cloudflare Domain

Start from the user's hostname and the project in front of you. A Cloudflare zone can point to a site hosted anywhere. Identify who serves the page before choosing what to change.

| Request | Work to do |
|---|---|
| Inspect, troubleshoot or plan | Read the inventory, reproduce the symptom, report the first failing layer and a proposed change. Keep this read-only. |
| Connect or move | Check the project, prepare the host, apply only authorized changes, verify the new site and old links. |
| Check an existing site | Run the relevant public checks in [Discovery](references/discovery.md). A working site does not need another deployment. |
| Verify with Google or submit a sitemap | Use the [Search Console procedure](references/discovery.md#search-console) for the requested property and action. |
| Resume or undo | Re-read live state against the last checkpoint. Continue at the first unmet condition or follow recovery below. |

Use the project's own branching, publishing and review rules. Run bundled commands from this skill's directory with Python 3.9 or newer. In a shell, keep the project path explicit when using `git -C` or `gh --repo`. Keep private evidence in the project's designated ignored scratch area.

## 1. Establish the starting state

- Read the remote, deploy workflow, production project, published branch or artifact, existing domain and current public URL. Inspect build base paths, absolute links, site configuration, redirect rules and origin allowlists. A repository name alone cannot identify the live project.
- Confirm the exact Cloudflare account and authoritative zone. Compare delegated nameservers with the zone and check for a delegated child. Inspect every matching DNS row, including proxy state, TTL and any managed records. Check parent wildcards separately. Public DNS alone cannot distinguish a wildcard response, flattened answer or proxy from an exact record.
- Capture a timestamped baseline of the old and proposed URLs, TLS result, path redirects, provider binding, affected rows and deployment revision. Keep record IDs and rollback details private. Omit credentials, verification values and unrelated record contents. Use an existing scoped connector, configured CLI or authenticated dashboard. Never ask for a token in chat or dump headers, cookies or environment files.
- Map the user's authorization to specific writes. A request to connect the named site can cover its binding and DNS. Keep unrelated settings, account-wide rules, registration, paid upgrades, publishing, deletion and third-party submissions outside the work unless authorized. Reuse explicit approvals. Ask one focused question only for consequential gaps, such as a different active site at the target.

## 2. Prepare and connect

Read the matching [provider procedure](references/providers.md) before writes. Build a before/after table of hostname, service, target, proxy mode, expected result and undo. Show anything being displaced. Keep the old service recoverable until the replacement passes.

1. Prepare the site at the new base. Test representative HTML, nested assets, navigation, a deep link and a query string. Check canonicals, sitemap, social cards and docs or package URLs. Identify dependent callbacks and Worker allowlists. Use `cloudflare-worker` for separately authorized Worker changes if available, otherwise name the exact origin change and test allowed and denied origins. Never widen access to make a test pass.
2. Associate the hostname with the intended application. Follow service-specific ownership challenges. An association awaiting DNS is expected. Stop on a different owner, an unverified target, or an unexpected service controlling the name.
3. For a dedicated subdomain CNAME, run the [offline planner](references/providers.md#plan-a-subdomain). For an apex or a provider-managed record use the manual comparison there. Refresh the zone immediately before writing. If the name, target, inventory or project changed, discard the old plan. Keep matching state untouched.
4. Apply the smallest approved change using the provider procedure. Read back both dashboards. If a write times out, check the live object before retrying. Record the actual result and remaining steps after each change. Never replay the whole migration on a retry.
5. Follow the project's release process if a deployment is authorized and needed. Confirm the actual deployed revision. Wait for valid TLS and then enforce the intended HTTPS behavior. Verify the [public result](references/discovery.md) before treating the move as complete.

## Diagnose and resume

Check in order. Repair only the layer with evidence of a fault.

| Observation | Next check |
|---|---|
| Old host or unexpected 404 | Compare exact rows and wildcard fallback with authoritative answers. Check project binding, deployed artifact and base path. A resolving name can still point at a different application. |
| Correct authoritative answer, old public answer | Compare recursive results and previous TTL. Wait for caches. Do not rewrite an identical record. |
| HTTPS fails | Check certificate coverage, provider provisioning, validation records, CAA and proxy mode. Keep certificate validation enabled. |
| Redirect loop or missing path | Trace one hop at a time. Compare edge rules, application redirects and origin scheme. Check host, path and query independently. |
| HTML loads but assets, chat or previews fail | Inspect nested URLs, stale origin references, service allowlists and cache headers. Check the actual production build. |

Use bounded polling for pending states, for example after 15, 30, 60 and 120 seconds. Stop on success, an explicit error or the deadline. For a provider's longer wait, save the observed status, last check and next read-only probe. Do not report pending work as verified.

## Recovery and handoff

For a content regression restore the known-good deployment through the project's release process. For a routing regression confirm the old destination still claims the hostname and serves valid TLS before routing traffic back. Restore only the changed rows and prior proxy state. If the name was newly added, confirm the effect of wildcard fallback before removing that exact record. On retirement remove the pointing DNS first, wait out cached answers, then release the binding. Preserve independent ownership records. Verify old and new URLs again.

Report the host, deployment, exact changes and unchanged records, evidence for each completed check, what remains unverified, and rollback or next probe. Link the private checkpoint. For Google distinguish verification, submission, processing, discovery and indexing. A resumed run should skip every completed write.
