# Reader

The reader runs offline and reads frames saved by older builds.

- Consumer rule: accept the current frame schema version and the one before it. The producer side of the schema is the engine package's contract, routed from the root entry.
- Entry point: [main](src/main.py).
