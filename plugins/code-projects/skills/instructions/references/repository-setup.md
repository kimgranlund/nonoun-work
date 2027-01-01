# Repository setup that makes this work


- The PR template carries a Lane field (quick, standard or deep), and a workflow reads it. Quick and Standard PRs get auto-merge once the Review section names the independent review or says that no behaviour changes, and Deep PRs get `review-fable` unless a person must review (section 5).
- Path rules override the lane: changes to core or real-time code, dependency manifests, `.github/`, format versions, or the protected tests and checks always get the review tier above them, whatever lane the PR claims.
- Keep the paths in one list file, one `<prefix> [tier]` per line, where the tier is opus (the default), fable or the person; when several match, the most senior tier wins. Labels name the reviewer (`review-opus`, `review-fable`, `needs-<person>`), not a generic `needs-human`. For each missing label, set `label` to its name and run `gh label create "$label"` in the checkout with authenticated GitHub CLI and `issues: write`.
- The PR template carries a Review section (builder model, `/code-review` level, reviewer model, findings fixed) and a "Calls made" section listing the reversible choices made without asking.
- A scheduled workflow labels PRs open for more than 48 hours as stale.
- Prove that each CI check catches a deliberately planted mistake before relying on it.
- Branch rules usually can't be set by an agent. Commit the ruleset as `.github/rulesets/main.json`, and have the person import it from Settings, then Rules, then Rulesets, then New ruleset, then Import. Tell them to press **Create** with Enforcement status set to **Active**, because importing only fills in the form. Then verify that the ruleset is listed.
- Finish setup with one throwaway Quick PR that merges itself, to prove the path from end to end.
- Until the branch rules are active, other threads open draft PRs only, because auto-merge without required checks doesn't wait for CI.
