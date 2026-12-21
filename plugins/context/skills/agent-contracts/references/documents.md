# Document map

Use this as a selection guide. Rows are responsibilities. Several may live in one small file or be views of a service. Start with existing records and a failing or planned decision. Add a new artifact only when the consumer needs a distinct lookup, validation, authority, lifetime or access boundary.

## Durable descriptions

| Artifact | Question at runtime | Minimum useful contract | Failure to test |
|---|---|---|---|
| Entry descriptor, package manifest | Where do I start? | Profile, release, supported consumers, index locator, integrity source | Unsupported profile |
| Item manifest, resource card | What is this for? | Stable ID, kind, scope, purpose, exclusions, owner, source, typed links | Same name, different purpose |
| Catalogue, registry, symbol table | Which candidate should I load? | Projected stable IDs, lookup keys, kinds, availability hints and immutable locators | Orphan, collision, stale projection |
| Lexicon, glossary, alias table | What does the phrase mean here? | Locale, sense, preferred term, aliases, retired terms and scope | Homonym or retired name |
| Taxonomy, facets, code list | Which categories narrow the choice? | IDs, permitted parents, independent facets, membership rules | Cyclic parent or invalid combination |
| Ontology, domain model | Which claims follow? | Entity kinds, typed edges, direction, cardinality, inference limits | Wrong endpoint or invented converse |
| Crosswalk, unit table | Can one host's value stand for another? | Versioned source and target IDs, direction, relation, precision and loss | Approximate map treated as exact |
| Schema, type definition, grammar | Is this representation admissible? | Dialect, version, required fields, ranges, discriminants and unknown-field policy | Missing vs null, wrong units |
| Action descriptor, tool catalogue | How could a capability be invoked? | Name, inputs, output, effects, conditions, limits, errors and recovery | Name exists but tool unavailable |
| Policy, decision table | Which rule applies to this actor and resource? | Trusted policy source, inputs, precedence, outcome, explanation, version | Unknown facts or conflicting rules |
| Playbook, procedure, state machine | What step is legal now? | State, event, guard, transition, effect, timeout and recovery | Duplicate event or interrupted step |
| Instructions, prompt template | How should the model frame the task? | Role, trusted origin, variable slots, input boundaries, output shape and stop rules | Quoted text treated as instruction |
| Example, counterexample, golden case | What would a correct interpretation look like? | Input, context, expected choice or abstention, rationale, origin | Copying an illustrative ID into a live action |

## Live and derived evidence

| Artifact | Owner and lifetime | Read or enforce |
|---|---|---|
| Host profile, feature flags, capability snapshot | Host adapter, scoped to session, tenant and version | Intersect declared support with observed availability. Recheck before effect |
| Identity, consent and approval receipt | Trusted authorization service, short lived | Bind to actor, target, action and exact arguments. Never accept a model-written approval |
| Session state, memory, working set | Session or memory owner with retention rules | Separate observed facts from summaries and preferences. Scope, expire and permit correction |
| Retrieval index, embeddings, search metadata | Generated per source revision and access scope | Find candidates, then load authoritative records. Filter before disclosing existence |
| Context packet, tool projection | Derived for one request | Include relevant definitions, constraints and source IDs. Bound size and lifetime |
| Plan, task graph, handoff | Orchestrator, one run or checkpoint | Carry goal, completed steps, evidence and pending decisions. Revalidate on resume |
| Event envelope, observation, receipt | Producer or execution host | Identify what actually occurred, sequence, correlation, output and failure class |
| Error catalogue, recovery table | API owner, versioned with interface | Stable codes, actionable fields, retry conditions and stop rules |
| Trace, provenance, decision log | Observer or build service, retention limited | Record selected and rejected IDs, versions, evidence, missing facts and outcome |
| Migration, compatibility matrix, release manifest | Producer with named consumers | Describe supported readers, deprecated IDs, replacements and rollback targets |
| Evaluation suite, verification report | Test owner, tied to revision and host | Separate expected outcomes from observed evidence and coverage limits |

## Pick the smallest useful set

- **Read-only glossary.** A labelled term list plus exact lookup and ambiguity handling may suffice. A graph adds value only when a relationship changes a decision.
- **Tool choice.** Start with the real tool declarations, an index and live capability data. Add a policy adapter where an effect needs authorization. Keep the tool implementation authoritative for execution.
- **Cross-host operation.** Use stable domain IDs, host mappings, supported versions, typed inputs, host-scoped live facts and a receipt. Include loss and fallback behaviour.
- **Multi-turn work.** Add a transition model, current checkpoint and an outcome query for uncertain completion. Store enough provenance to invalidate stale state.

For each proposed artifact record one row with its decision, producer, authority, reader, key, version, trust boundary, freshness, visibility, missing-data behaviour and check. Remove any row with no consumer. Retain a human explanation when reasoning or policy history would be lost in a compact runtime view.
