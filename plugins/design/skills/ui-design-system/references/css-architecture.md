# CSS architecture

Use this reference to assign ownership before writing a stylesheet or changing a cascade. For a live discrepancy, use the [style audit](style-audit.md). For implementing a kit or probing a host, use `ui-frameworks`.

## Assign responsibility by property

**Principle.** Someone should be able to explain why a property has its current value, who can change it and how the change reaches every intended consumer.

**Recommended default.** Keep each recipe near its component. Compose controls through public parts, semantic tokens and documented variants. Let the parent arrange its children. Keep demonstrations and simulations separate from production styling.

| Owner | Typical decisions | Boundary to protect |
|---|---|---|
| Foundations | Reset, scale definitions, roles and context mapping | Expose typed values and supported overrides |
| Primitive or component | Internal padding, face, corners, label, focus and interaction states | Keep private structure local |
| Pattern | Relationship among parts, grouping and coordinated states | Use public APIs for child variants |
| Layout or view | Available space, flow, wrapping and placement | Let each child adapt to its allocation |
| Guide, embed or export | Surrounding layout, specimen controls and medium-specific rules | Identify simulated states and approved host differences |
| Utility or override | One documented adjustment | Constrain its scope and lifetime |

**Project policy.** Record the actual owner, permitted consumers, exposed parts, override points and forbidden dependencies. For example, a project may reserve internal button padding for the button recipe and allow a toolbar to set only gap and density. Check the toolbar and an adjacent standalone button. Record a violation only if that boundary applies.

## Establish cascade order

For a new layered project, consider this starting order. Combine or omit layers that have no distinct responsibility.

```css
@layer reset, tokens, base, primitives, components, patterns,
       layouts, views, utilities, overrides;
```

Declare the order before the rules it governs. Place third-party styles deliberately. Review every entry point, lazy route and export in its built order. A different architecture may use local modules, scoped styles, shadow roots or a framework's own ordering. Record how it guarantees predictable precedence.

- A normal unlayered author rule can defeat normal layered recipes. Important declarations reverse layer priority. Avoid solving a loading problem with increasingly specific selectors.
- Keep selectors as simple as the public contract allows. Distinguish order, specificity, scope proximity, inheritance and active transitions when tracing a winner. Use the [selector taxonomy](selector-taxonomy.md) for the vocabulary and budgets.
- Give simulations separate hooks and restrict them to fixtures. Keep print, embedded and standalone builds in the inventory. Inspect resets and utility collisions in each.
- Choose the earliest durable fix. Correct a role shared by all consumers, a part recipe for one control, or a layout for one host. Document the exact reason, owner and removal condition for a temporary override.

## Bound each context

Map theme, material, density and direction at their actual owners. Specify which values may inherit and which reset at a boundary. Test inner and outer contexts in both orders and include a sibling outside the change.

```css
[data-material="plain"] { --control-edge: transparent; }
[data-material="raised"] { --control-edge: currentColor; }

@scope ([data-material="raised"]) to ([data-material]) {
  .control { border-color: var(--control-edge); }
}
```

Here the scope limits selector reach. The inner declaration supplies the plain value for inherited consumers. A scope limit alone cannot reset inherited custom properties. Check portals and shadow hosts independently. Where scope support is unavailable, start with a usable base recipe and apply the material through locally rebound roles or another supported boundary.

## Fit the host

Use the viewport for page structure and the allocated container for local arrangements when possible. Start with a usable narrow layout, then enhance it for more space. Put the query container on an ancestor of the elements that adapt. Test long text, zoom, keyboard reachability and both directions. A narrow panel and a wide panel in the same viewport expose accidental dependence on window width.

```css
.inspector { container-type: inline-size; }
.field-row { display: grid; gap: var(--field-gap); }

@container (inline-size >= 24rem) {
  .field-row { grid-template-columns: minmax(0, 1fr) auto; }
}
```

The threshold belongs to this example. Derive the project's threshold from its content, density and translations. Confirm the result immediately below, at and above that width. Check fallbacks for unsupported CSS features, forced colours, reduced motion and constrained media.

## Verify a change

Compare the same component, part, variant, data, state and environment across hosts. Confirm the intended token drives the winning property using a temporary distinct value at its owner. Restore the original state. Check a neighbouring control for leakage. Preserve public names and migration aliases while consumers move.

Record each result as shared behaviour, approved variant, host layout, guide simulation, defect or unverified. A guide-only override that hides a product defect needs a correction at the product owner. The [shared regression exercise](style-audit.md#shared-regression-exercise) demonstrates this boundary.
