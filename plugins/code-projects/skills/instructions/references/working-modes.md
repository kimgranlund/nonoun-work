# Working modes (use cases)

Section 9 of the project instructions template, moved here whole from [SKILL.md](../SKILL.md).

Separate building the system from using it. The published artifacts are the boundary: builders change the source, and users only read what was published. Give every file one mode, and give each mode its own entry files. Never make a downstream mode read source.
- **Maintainer:** builds, changes and prototypes at every level. Needs AGENTS.md at the root (with CLAUDE.md pointing to it), README.md, the `.claude/` layer, and decision records. Optimize for routing: where things live and which rules apply.
  - Its entry files (README, INDEX, CONTEXT and AGENTS per folder, and the root routing table) are set up with `code-projects:context`.
- **Composer:** people or their agents assembling things from the published kit. Needs runtime formats: a registry, a manifest per unit, schemas, `llms.txt`, and a knowledge base of units and recipes. Later, an MCP tool surface so agents can build and validate. Optimize for machine-readable, versioned data.
- **Extender:** third parties adding units or packs. Needs an SDK or template, the published schemas, a conformance test kit, and a contributing guide. This mode is what forces the contract to stay stable.
- **Integrator:** embedding the system in other apps or hosts. Needs a stable API reference, typed packages, and standard interop formats.
- **End user / Performer:** uses the product with no code. Needs the app, presets and templates, and shareable state. Optimize for stability and speed.
- **Steward:** releases, semver, changelogs, deprecations, migrations and registry publishing. Needs RELEASING.md and CI automation.
- Agents act in any mode. Design the Composer surface for agents from the start when the core objects are plain data.
- Generate downstream files (registries, manifests, `llms.txt`, API docs) from source in CI, or validate them there. Never edit them by hand.
- Add a mode's surface only when someone in that mode actually exists. Until then, keep a line naming it in INDEX.md (lean profile: in the root routing table; see `code-projects:context`).
