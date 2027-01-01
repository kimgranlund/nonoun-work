# Design tokens

## Learn the existing dialect

Inventory packages, variable collections, theme selectors, component styles, TS exports, Figma modes and platform adapters. Choose one editable authority per decision. Preserve existing public names and units unless a migration is in scope. Give agents a map between the canonical path, code symbol, CSS name and design-tool identifier. Differentiate a design token, a content string, a measured runtime value and a layout formula.

[Design Tokens Format 2025.10](https://www.designtokens.org/tr/2025.10/format/) defines interchange. It does not choose a naming system or require three tiers. Use its typed values, group semantics, aliases and descriptions where supported. Declare the profile and any unsupported features. Check paths after transformations, including case changes, prefixing, separators, numeric keys and reserved language words. A path uses dots between segments. Literal segment names cannot contain dots or braces or start with a dollar sign. Keep descriptions and deprecation reasons on the owning record.

## Choose names that help people decide

Use a stable segment order with controlled words. The following is a starter convention, adaptable to [Spectrum’s taxonomy](https://spectrum.adobe.com/page/design-tokens/) or a project’s established vocabulary. Prefer singular nouns, consistent spelling and no undocumented abbreviations.

| Layer | Grammar | Example | Reason to add |
|---|---|---|---|
| Reference | ref · type · family · step | ref.color.neutral.900, ref.space.200 | Defines an available value, palette step or scale |
| Semantic | semantic · type · role · emphasis · optional state | semantic.color.text.primary, semantic.color.action.primary.hover | Defines the purpose and which contexts may change it |
| Component | component · family · optional variant · part or property · optional state | component.button.ink, component.button.primary.icon.hover | Defines an independent local contract, e.g. an icon-only button's mark |

Use the most broadly valid role a consumer can legitimately depend on. Separate danger and brand roles even if both resolve to the same red. Share a role only if a future change should propagate to all its consumers. Resist independently naming every possible slot and state. A generic text role often needs no component token. A one-off calculated width usually needs a local layout rule. Keep tier and variant names out of a semantic role if context supplies them. Avoid ambiguous “primary” without the subject it modifies.

In the worked example, author literal leaves under ref, alias semantic leaves to ref, and alias component leaves to semantic. Components may consume either of the latter two. This strict direction is a local lint policy. A system with semantic inheritance, platform aliases or multi-step composition should declare a different allowed graph and still detect cycles, broken links and type changes.

## Build ladders by purpose

1. Collect observed values with frequency, part, medium and context. Cluster near-duplicates. Explain outliers before consolidating. Avoid a scale that merely enumerates every number found.
2. Choose the property that should progress, the direction, anchors, step IDs, use cases and exceptions. Step numbers are ordered addresses, not encoded pixels or a promise of equal perceptual steps. Leave space between IDs. Expose role names at point of use.
3. Derive a compact ladder, then evaluate real adjacent examples. Treat a missing step and a redundant one as different findings. Verify order after target conversion. Record intentional plateaus at breakpoints.
4. Retain migration aliases until consumers have moved. Diff added, removed, renamed, retyped and re-resolved roles across every supported context before release. A value-only change may still alter contrast, wrapping or emphasis.

| Scale | Useful test |
|---|---|
| Color | Choose light and dark anchors, control hue and chroma throughout, measure perceptual adjacency and actual contrast pairs after gamut mapping. Do not infer contrast from step distance |
| Space | Derive a small factor series from text and control rhythm, e.g. 4, 8, 12, 16, 24, 32. Distinguish gaps, internal padding, page margins and gutters even at equal values |
| Type | Pair size with weight, line height, tracking, measure, language and fallback. Test adjacent roles at actual widths and user font settings |
| Shape and elevation | Separate stroke widths, radius families, nested-curve rules and compound shadow recipes. Check edges under scaling, inset and high contrast |
| Motion | Name feedback, disclosure, navigation and emphasis by purpose. Give reduced motion a deliberate mapping. A smaller duration alone may still leave disorienting movement |

## Resolve contexts

Record defaults and valid combinations for brand, host, theme, contrast, density, reduced motion and direction. Put overrides on the smallest relevant layer. Define which axis wins per property and test clashes, e.g. host selection versus increased contrast. Respect accessibility preferences throughout. Resolve each supported context from clean inputs. The [DTCG Resolver](https://www.designtokens.org/tr/2025.10/resolver/) defines sets, modifiers and resolution order. Use it for interchange with supporting tools or publish a documented equivalent. The example command compiles **one already selected context**.

Ship both aliases for intent and resolved values for diagnostics. An agent should be able to ask what changes when a palette step is edited, find every affected consumer and see test evidence. The example resolves a forward token chain and direct registry consumers. At scale, generate a reverse adjacency index and traverse it transitively.

## Trace a spacing choice

Keep the editable input, its derived role and the consuming part together in the inventory. Trace the height choice through the control unit to the icon-to-label gap. Record which scope supplied an override. A literal count and an inherited role can have equal values today and different values at the next size.
