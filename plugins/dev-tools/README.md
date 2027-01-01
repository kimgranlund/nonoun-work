# Dev Tools

Check your version with `node --version`.

| Commands | Minimum supported Node.js | Why |
|---|---|---|
| Skill scripts (`.mjs`) | Node.js 22 | Oldest maintained line. The [analytics audit](skills/google-analytics/SKILL.md) uses `URL.canParse()` and `fetch()`. |
| [Model gateway](skills/model-gateway/SKILL.md) (`.ts`) | Node.js 22.18 | Runs TypeScript directly with type stripping enabled by default. |
