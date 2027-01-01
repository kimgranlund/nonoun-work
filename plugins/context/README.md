# Context

Use [agent-contracts](skills/agent-contracts/SKILL.md) to check requests, releases and style records against a contract.

Its `.mjs` commands require Node.js 22 or newer. Check with `node --version` before installing the example dependencies. In a disposable copy of the skill, run `npm ci --ignore-scripts`, then `npm test`. The conformance check copies records with `structuredClone()`.
