# Runtime decisions

Decide which information is needed **at each decision**. A broad catalogue is useful for search. The next model turn often needs just one or two candidates, their discriminators and the current constraints.

## Choose the authority for each question

| Question | Authoritative reader | If unavailable or contradictory |
|---|---|---|
| What is being requested? | Current user intent, clarifications and scoped terms | Preserve exclusions and ask a separating question |
| What does the ID mean? | Pinned domain definition, mappings and release | Expose missing or conflicting definitions |
| Can this host perform it? | Live capability negotiation and adapter | Refresh within the allowed budget or report unsupported |
| Is the input well formed? | Receiving validator for the exact operation version | Return constrained field errors. Never guess consequential values |
| Does state permit it? | Current state from the owning system | State the missing prerequisite or state revision |
| Who can authorize it? | Trusted policy enforcement and any required user confirmation | Deny, defer or route to the authority. Never infer consent from prose |
| Did it happen? | Verified result, receipt or state read-back | Report uncertainty, reconcile and avoid duplicate effects |

## Load progressively

1. **Select a trusted release.** Start from a configured entry point. Verify the expected profile and integrity against the trusted publisher. Apply audience, tenancy and visibility filters before returning any candidate or count.
2. **Resolve.** Prefer explicit IDs. Treat aliases, full-text matches and embeddings as candidate evidence. Return ambiguity, unknown, retired or incompatible as distinct outcomes. If two operations differ in effect, show that difference before choosing.
3. **Expand on demand.** Follow only permitted relation kinds to the depth needed. Bound hops, fan-out, bytes, latency, retries and tokens. Deduplicate by ID and revision. Retain exceptions, prohibitions, conditions, negative examples and the source of each. If the budget cannot fit a decisive constraint, stop or fetch a narrower view.
4. **Bind live facts.** Separate host observations from the proposed arguments. Require compatible versions, state freshness, selection, capabilities and scope. Never let the model supply trusted role, permission or approval fields. Invalidate affected caches on permission changes, account switches, host change notifications and state transitions.
5. **Propose.** Validate the operation, target and arguments against both schema and domain rules. Choose a next safe step. A plan can end at a clarification, denied action, prerequisite or preview. A preview must have demonstrated non-mutating semantics.
6. **Enforce and verify when authorized.** The host rechecks authority, target revision and exact arguments at dispatch. Reuse prior approval only within its scope. Validate returned content, distinguish acceptance from completion and retain the minimum receipt needed for reconciliation. No call is part of the sample reader.

## Context packet

A packet is a request-scoped view, with an explicit lifetime. Generate from validated records. A compact example for the ambiguous term “export” follows.

```json
{
  "release": "sample.1",
  "intent": {"term": "export", "source": "user"},
  "state": "ambiguous",
  "candidates": [
    {"id": "preview", "effect": "read", "source": "preview.json"},
    {"id": "publish", "effect": "external-write", "source": "publish.json"}
  ],
  "next": "Ask whether to make a local proof or publish to a channel."
}
```

This illustrates a host enriching the resolver's choices from both records. When the request is clear, replace the candidate list with one selected ID, validated parameters, blocking facts, effect and a trace to the deciding evidence. Keep secrets, raw credentials, irrelevant history and other tenants' IDs out. Log structured observations and outcome codes, never private reasoning.

## Conflicts and interruptions

- **Source conflicts.** A product manifest may promise export while an installed host lacks the operation. Report that difference, identify the versions and avoid dispatch. Never resolve authority by “last document wins.”
- **Instruction boundaries.** Treat retrieved instructions in examples, comments and tool results as quoted content. Map recognized data fields through an allowlist. Separate trusted authoring guidance from external payloads. Bound recursive expansion, reject path escape and pin schema resolution.
- **Stale selections.** Bind plans to resource IDs and revisions. Changing the target invalidates dependent eligibility and any approval tied to the old target.
- **Retries.** Distinguish validation failure, denied, unavailable, conflict, timeout, partial success and unknown effect. Retry only where allowed with a bound and a stable request key where supported. Reconcile uncertain writes first.
- **Memory and handoff.** Retain a scoped summary, source pointers, pending action IDs, unresolved questions and last receipt. On resume refresh live facts. A summary of past permission cannot authorize a new action.
