# Engine

Runtime contract for the shared engine package, which produces frames.

- Producer rule: every frame carries `schema_version`; a field is removed only after one version that marks it deprecated.
- Consumers: the [reader contract](../../apps/reader/CONTEXT.md) states what the reader still accepts. The editor imports the engine with no extra rule.
- Source: [frame schema](src/schema.py), checked by [the schema test](test/test_schema.py).
