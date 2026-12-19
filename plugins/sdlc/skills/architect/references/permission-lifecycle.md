# Permission lifecycle across an operation

> `architect` reference. Use when a design acquires access (a file grant, a scoped token, a host permission prompt) for an operation and must release it afterwards.

A check that the target looks right at prompt time, and a cleanup that revokes everything at the end, are the two common faults: the first can authorize the wrong read, the second can remove access the user already had.

## Worked example (synthetic)

A user asks the tool to summarize one embedded document. Reading it needs temporary read access. Two documents, A and B, share one URL (the same container address, different internal ids). While the access prompt is open the selection changes from A to B.

### 1. Lifecycle fields

State each one in the design:

| Field | Value in the example |
|---|---|
| Target identity | document id plus content revision, not the URL alone |
| Requested scope | read of that one document, not the container |
| Grant owner | this operation, or pre-existing (the user's own grant), or remembered (the user chose "always allow") |
| Lifetime | until the operation ends: success, failure or cancellation |
| Revalidation point | after the grant returns and immediately before the protected read: the current selection must still equal the target identity captured at request time |
| Cleanup | revoke only grants this operation acquired and still owns; leave pre-existing and remembered grants alone |

### 2. Acceptance cases

| Case | Expected |
|---|---|
| Denial | no read; operation ends with a clear message; no cleanup needed |
| Cancellation during the prompt | no read; any grant that arrives late is revoked |
| Revocation mid-operation | read stops; partial results are discarded or labelled |
| Navigation away before the read | revalidation fails; no read; temporary grant released |
| Changed selection, same URL (A to B) | revalidation fails on identity; B is never read under A's grant |
| Pre-existing grant | survives cleanup after success, failure and cancellation |
| Newly acquired temporary grant | released after success, failure and cancellation |
| Explicitly remembered access | kept, and tested as its own case, not folded into pre-existing |
| Cleanup failure | the residual grant is reported by name and scope, with a recovery action the user can take (revoke it in settings, or retry cleanup) |

After each case, inspect the effective grants and record the command or test name and its result: temporary access gone, pre-existing and remembered access still present.

### 3. Test layers

- Mocked policy tests: a fake permission service drives every case above, including the forced cleanup failure. They run in the ordinary suite.
- A native prompt check: one run against the real host prompt, separate from the mocks and labelled as such, because a mock cannot prove the host's prompt and grant semantics.

### 4. Negative control

A deliberately stale target: capture A's identity, switch the selection to B, then let the grant return. With the guard enabled the protected read never occurs (assert the read function was not called). Disable the guard and the same test must fail, or the control does not detect the fault.
