# Extension review sheet

Use the applicable rows only. Replace placeholders with evidence or “unverified” and the missing check. Keep sensitive evidence private.

## Workflow

- User gesture → intended tab, document or host → visible outcome →
- Supported Chrome versions and reason for minimum →
- Second invocation, cancellation, denial and retry →
- Receiving app or fallback independent of another store →

| Capability or origin | Trigger and reason | Required, optional or already granted | Data read or written | Retention, recipients and cleanup | Denial test |
| --- | --- | --- | --- | --- | --- |
| … | … | … | … | … | … |

## Build and verification

- Commit, build command, variant, version, extension ID →
- Unpacked and re-extracted tree hashes, ZIP SHA-256, manifest diff, timestamp and receipt →
- Browser, profile, command, fixture, expected result, observed output →
- Wrong-target or broken case that the test rejected →
- Simulated permission and input steps →
- Native checks completed and outstanding →
- Teardown and absence of unexpected writes →

## Reviewer instructions

1. Install [version] in [supported browser]. Open [public fixture].
2. Invoke [entry]. Select [known target] and choose [action].
3. Inspect [destination]. Expect [concrete result].
4. Repeat with [specific denial or cancellation]. Expect [safe state and recovery].

## Release record

| Surface | Version or item | Expected | Observed and when | Evidence | Pending action |
| --- | --- | --- | --- | --- | --- |
| Build and permissions | … | … | … | … | … |
| Privacy, publisher and support | … | … | … | … | … |
| Listing and media | … | … | … | … | … |
| Submission, approval and rollout | … | … | … | … | … |
| Signed-out listing and clean install | … | … | … | … | … |
| Companion and linked documentation | … | … | … | … | … |
