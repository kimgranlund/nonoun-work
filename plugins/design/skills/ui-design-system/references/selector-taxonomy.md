# Selector taxonomy and state ownership

**Principle.** Choose a selector that expresses why a rule applies and where its authority ends. Preserve native semantics. The examples below are recommended defaults for a light-DOM kit. Adopt the project's equivalent conventions for scoped modules, custom elements, framework variants or native controls.

## Classify selectors by intent

| Intent | Example | Review question |
|---|---|---|
| Component root | `.button` | Does the selector identify a stable component across hosts? |
| Public part | `.button > [data-part="label"]` | Can the recipe reach a nested control by mistake? |
| Variant | `.button[data-variant="primary"]` | Does the manifest support this variation? |
| Persistent state | `[aria-pressed="true"]` | Is this the real state of a compatible toggle? |
| Interaction | `:focus-visible` | Can real input produce and clear the state? |
| Context | `[data-theme="dark"]` | Where does a nested context take over? |
| Layout | `.toolbar` | Is it arranging children within the supported contract? |
| Utility | `.visually-hidden` | Does it have one clear, reusable responsibility? |
| Simulation | `[data-preview-state="hover"]` | Is it confined to documentation and tests? |

A selector can combine several intents. Track its owner and affected property separately. Use real semantic attributes only for their intended meaning. Prefer native `:disabled` and `:checked` where supported. For custom controls keep the accessible state, behaviour and visible treatment in sync. An ARIA attribute alone does not suppress activation. Avoid attaching styling to copy, test-only IDs or incidental wrapper depth.

## Compose states by property

Name the cue, trigger, affected part and exit condition. State combinations can coexist. Give the cue for each state a property that remains legible when another state changes.

| State | Observable contract |
|---|---|
| Rest | The control communicates its purpose and current value without interaction. |
| Hover | Pointer feedback identifies an available action. Essential information remains accessible without hover. |
| Focus-visible | Keyboard location stays discernible over pressed, selected and hovered surfaces. |
| Active or pressed | Temporary feedback follows the gesture and clears on release or cancellation. |
| Selected or checked | The value remains visible after focus leaves. |
| Disabled | Unavailable actions reject activation and suppress misleading hover feedback. |
| Read-only | The value stays legible and supports inspection or copying where appropriate. |
| Loading or busy | Progress is apparent. Prevent duplicate work and preserve supported cancellation. |
| Invalid | Identify the problem and the recovery path independently of colour. |
| Dragging | Track the value, release and cancellation. Provide a non-drag route. |
| Expanded | Synchronise disclosure, visibility, focus and the directional cue on open and close. |

For each applicable combination specify face, ink, border, outline, shape, shadow, cursor and transition. For example, selection may own the fill, focus the outline and hover an inset edge. Reserve border space or use a non-layout cue to prevent movement. Test hover with keyboard focus, focus after selection, disabled under the pointer and blur after activation. Check contrast, touch, forced colours and reduced motion. Keep feedback meaningful when movement is removed. See [interaction design](behaviour.md#interaction-design).

## Turn conventions into checks

A low-specificity default makes intended changes easier. A **project policy** gives the actual ceiling, permitted selector forms and exceptions per owner or layer. A team can allow ID selectors in document navigation while forbidding them in recipes. A blanket zero budget, a particular prefix and a specific part attribute all require project authority.

| Selector | Specificity | What a check should recognise |
|---|---|---|
| `:where(.button:hover)` | 0,0,0 | The whole condition is inside the adjustment. |
| `:where(:scope).extra` | 0,1,0 | The class outside the function still counts. |
| `:where(#demo)` | 0,0,0 | A separate ban on IDs can still reject this selector. |
| `.button:is(.primary, #demo)` | 1,1,0 | The highest argument weight contributes even on a class match. |

Parse selector lists, functional pseudo-classes, nesting and conditional rules. Test the compiled selectors too. Keep ID bans, specificity, layer order, ownership and important declarations independent. Include a valid case and single-fault mutations inside media queries at different indentation levels. Use the [source inventory](style-audit.md#run-a-source-inventory) for candidates and browser probes for actual precedence and leakage. The scanner's budget applies to a whole invocation. Use scoped runs or a project adapter for different budgets.

For agent retrieval, index the selector's intent, owner, source, layer, context, target part, declaration and public dependencies. Keep the stable component and declaration IDs when spelling changes. Resolve competing candidates in the observed host before attributing an effective value.
