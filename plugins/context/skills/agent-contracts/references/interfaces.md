# Schemas and interfaces

Choose the consumer and its failure modes first. Preserve an established format when it expresses the required distinction and the reader can enforce it. There is no universal manifest format.

## Authoring and interchange

| Situation | Useful choice | Check at the boundary |
|---|---|---|
| Portable records, tools and model responses | JSON plus a pinned JSON Schema dialect | Parse strict JSON, reject duplicate keys and validate the value |
| Internal developer-owned catalogue | Typed constants or builders in TypeScript, Python or another host language | Export plain data in a trusted build. Check emitted values against the consuming runtime |
| Human configuration | YAML with a restricted loader or TOML | Reject duplicate keys and unsupported tags. Test dates, leading zeros, implicit booleans and merge precedence |
| Narrative plus structured metadata | Markdown with constrained frontmatter | Parse headers as data, keep instructions separate from quoted content and link required fields to stable anchors |
| Append-only evidence and events | JSON Lines, project event schema or a streaming interface | Validate each entry, order, stream identity, size, redaction and partial final lines |
| Flat mappings and translations | CSV or TSV plus declared columns, encoding and key rules | Round-trip quoting, locale, missing cells, significant zeros and duplicate IDs |
| Large binary service protocols | Protobuf, Avro or existing IDL | Test field number reuse, field presence, enum evolution and conversion to the agent-facing view |
| Cross-domain linked records | JSON-LD and controlled contexts, or existing RDF shapes | Pin context resolution, restrict references and test identity and graph constraints |

Never load untrusted TypeScript, Python, shell or executable configuration to discover data. A type assertion, successful parse or generated example alone gives no evidence that the running consumer enforces a contract.

## Author the boundary

- Give the document a profile and revision. Distinguish the document format version, domain API version, publication revision and observed host version. Do not infer one from another.
- For [JSON Schema](https://json-schema.org/draft/2020-12/json-schema-core), declare the dialect with `$schema`, a durable schema identity with `$id` and shared definitions with `$defs`. Resolve references against a trusted, pinned set. Treat [JSON Pointer](https://www.rfc-editor.org/rfc/rfc6901.html) paths as data. Report the offending field and expected constraint.
- Use explicit object types, required keys, disjoint discriminated alternatives and bounded arrays. Distinguish omitted, null, empty, false and zero. Document whether unknown fields are rejected, ignored, preserved or allowed only in a dedicated extension key. Consider composed schemas when closing properties. Test the actual validator with extra fields.
- Define string normalization, units, sign, precision, currency, timezone, inclusive limits and rounding. For exact large IDs or decimal amounts use strings or a compatible exact representation. Explicitly declare application defaults. Test whether the validator changes data, coerces types or asserts formats. Avoid implicit mutation.
- Keep semantic checks separate from shape checks. Validate endpoint kinds, required relations, cross-record uniqueness, version dependencies, selector conflicts and conditional state. Document anything only a live service can check.
- For structured model output, test the subset supported by the selected host. Preserve the full contract at the receiving boundary. Handle refusal, truncation and invalid output before building a call.

## Protocol adapters

| Consumer | Use the existing authority | Maintain in the projection |
|---|---|---|
| [MCP tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) | Version-negotiated server catalogue and operation implementation | Name, descriptions, argument shape, optional output schema, effect hints, errors, lifecycle and discovery changes. Never treat tool annotations as permission |
| [OpenAPI](https://spec.openapis.org/oas/v3.1.1.html) | Operation, security requirements, path and response contracts | Stable operation ID, parameter locations, content types, response choices and auth scope. Do not flatten away required headers or pagination |
| [AsyncAPI](https://www.asyncapi.com/docs/reference/specification/v3.0.0) or [CloudEvents](https://cloudevents.io/) | Producer, schema and transport contract | Channel, direction, event type and version, correlation, idempotency, delivery order and retry policy |
| CLI or SDK | Command registry or typed implementation | Operation ID, typed options, stream boundaries, machine-readable results, exit status and reversible behaviour |
| Policy service | Versioned evaluator and trusted facts | Subject, action, resource, context, outcome and obligations. [Rego](https://www.openpolicyagent.org/docs/policy-language) is one option where already deployed |

For each adapter trace one user request through canonical ID, argument normalization, the host declaration, actual call boundary and result. Test a rejected request and a changed host descriptor. Document any unsupported features rather than fabricating parity.

## A callable record

Give the agent enough information to distinguish similar operations. The host needs enough information to enforce the selected operation independently.

1. Identify operation and target, their kinds, purpose, exclusions, related operations and version.
2. Declare input and output schemas, supported hosts, unit conventions, bounded payloads and a complete example.
3. State effects, prerequisites, policy decision point, confirmation scope, cost and rate limits, concurrency and cancellation.
4. Define success evidence, partial completion, error codes, safe recovery, retry and idempotency semantics. A timeout can leave the result unknown. For HTTP, consider [Problem Details](https://www.rfc-editor.org/rfc/rfc9457.html) with safe extensions.
5. Record source, revision, maintainer, consumer and observable tests. Generate host-specific views from the real declaration. Keep unsupported mappings visible.
