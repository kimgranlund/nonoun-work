# Linting strategy

Give each rule an ID, reason, owner, applicable files, severity, examples of pass and fail, correction and test. Report source path, location or data pointer, relevant mode and dependency chain. Distinguish defects from questions of taste. Baseline an existing system in report-only mode. Fail new violations first, then tighten rules when false positives are understood. Keep existing accessibility blockers visible.

## Layers

| Boundary | Check | Enforcement |
|---|---|---|
| Data and schema | Validate versions, types, units, constraints and required metadata. Reject duplicate keys at parse time in production | Block malformed input |
| Names and graph | Invalid names, publication collisions, missing or circular aliases, wrong target kinds, ambiguous terms, unknown references, incomplete contexts | Block structural defects. Review unused roles and excessive aliases |
| Values | Broken scale order, precision loss, gamut mapping, unexpected changes or disappearing steps. Check actual role pairs on declared backgrounds | Block invalid values and required contrast failures. Report mapping for review |
| Source | Parse CSS, TS and JSX. Enforce semantic consumption, approved component imports, accessible attributes, roles, content keys and real action bindings. Isolate theme definitions and generated files | Block proven bypasses. Warn on unknown dynamic values |
| Rendered result | Computed styles, rendered sizes and text, focus paths, pointer and keyboard behaviour, instant feedback, localisation, reduced motion, host overrides | Fail reproducible behavioural regressions. Attach screenshots or traces for interpretation |
| Publication | Rebuild generated code and downloads, resolve anchors, check package imports, release scope, notices and private data | Reject drift, missing public assets or unsupported release claims |

Use existing tools first. Implement project-specific CSS rules with [Stylelint plugins](https://stylelint.io/developer-guide/plugins/) and JS or JSX rules with [ESLint custom rules](https://eslint.org/docs/latest/extend/custom-rules). Resolve imported symbols where aliases matter. Do not treat text search as an AST or static lint as visual inspection. Limit auto-fixes to unambiguous, behaviour-preserving changes. A palette value shared by two roles requires a human or task-specific choice.

## Rollout and exceptions

- Local edit — lint changed authorship files and run targeted tests. Expose a command to trace a failure to its source.
- Pull request — validate the entire reference graph, traverse affected consumers, regenerate outputs, run interaction checks and compare the baseline. For a changed global token include surfaces outside the changed folder.
- Release — test supported contexts and actual deployed artifacts. Keep untested combinations and intermittent results explicit.
- An exception includes rule, exact scope, rationale, evidence, responsible owner and expiry or review condition. Fail expired exceptions. Keep critical failures visible even if temporarily accepted.

## Executable starter

The bundled checker fails fast. It uses Ajv, a token graph, Color.js and a PostCSS declaration walk. It accepts numeric sRGB or OKLCH, px or rem dimensions, explicit leaf types, whole-value aliases, two sample ladders and opaque contrast pairs. It enforces the fixture's three-tier direction, catches common literal paints in component CSS and checks generated CSS freshness. The example intentionally narrows inputs. Use broader adapters for full DTCG support, existing CSS practices and platform features.

It does not parse JS styles, model every CSS shorthand, detect duplicate keys discarded by JSON.parse, simulate browsers, prove release evidence, implement a full resolver or certify accessibility. Add those checks where the project requires them. Run the negative tests before trusting a new rule. Never apply the example's thresholds or lint policies to an unrelated codebase without reviewing its constraints.
