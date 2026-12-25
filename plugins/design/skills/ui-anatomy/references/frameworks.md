# React, Svelte and Solid

Roles, relations, nesting and ownership are the same in every framework. This page holds only what differs. Contents: [Rows and identity](#rows-and-identity) · [When focus can be set](#when-focus-can-be-set) · [Ids](#ids) · [Children](#children) · [Values](#values) · [Server rendering](#server-rendering) · [Overlays](#overlays) · [Custom elements inside a framework](#custom-elements-inside-a-framework)

Read on 2026-12-24 for React 19 (19.3.1), Svelte 5 (5.63.0), Solid 1.9 (1.9.21) and Solid 2 (2.0.6). These are statements from the sources, not runs of our own. Check the project's version first: Solid 1.9 and 2 differ in how a list is keyed.

## Rows and identity

Why a row must stay the same element: [ownership.md](ownership.md#identity-across-a-redraw).

| Framework | How a row keeps its element |
|---|---|
| React 19 | A [`key` from the data](https://react.dev/learn/rendering-lists#why-does-react-need-keys). Without one, React uses the index. A key made during rendering builds every row again and loses input in it. State also ends when [another component renders at the same place](https://react.dev/learn/preserving-and-resetting-state) |
| Svelte 5 | A [keyed each block](https://svelte.dev/docs/svelte/each#Keyed-each-blocks), `{#each items as item (item.id)}`. Without the key, Svelte adds and removes at the end and changes the rows in between, so an element shows another record |
| Solid 1.9 | [`For`](https://unpkg.com/solid-js@1.9.21/types/render/flow.d.ts) makes a row per item; [`Index`](https://unpkg.com/solid-js@1.9.21/types/render/flow.d.ts) makes a row per position, for lists with fixed places and changing values |
| Solid 2 | [`For`](https://docs.solidjs.com/reference/solid-js/components-jsx/for) keys by item reference. New objects for the same data make new rows, and [a focused input loses focus](https://docs.solidjs.com/guides/lists). Use `keyed={(item) => item.id}` or a store. `keyed={false}` keys by position |

Solid 2 states that a kept row that moves [keeps focus only where the browser has `moveBefore`](https://docs.solidjs.com/guides/lists).

## When focus can be set

After a state change the new element does not exist yet. A call to `focus()` right after it reaches the old one or none. Where focus should go is behavior: `focus.after-move-out`, `mode.focus-return`.

| Framework | The element is there |
|---|---|
| React 19 | In an effect, since [React sets refs right after it updates the DOM](https://react.dev/learn/manipulating-the-dom-with-refs#when-react-attaches-the-refs). In an event handler, after [`flushSync`](https://react.dev/learn/manipulating-the-dom-with-refs#flushing-state-updates-synchronously-with-flush-sync) around the state change |
| Svelte 5 | After [`await tick()`](https://svelte.dev/docs/svelte/lifecycle-hooks#tick) |
| Solid 1.9 | At first render, in [`onMount`](https://unpkg.com/solid-js@1.9.21/types/reactive/signal.d.ts). Later changes: left open here, no source read |
| Solid 2 | In [`onSettled`](https://docs.solidjs.com/reference/solid-js/lifecycle-actions/on-settled), also from an event handler; or after [`flush()`](https://docs.solidjs.com/reference/solid-js/reactivity/flush). `onMount` no longer exists |

## Ids

A relation needs an id that is unique per instance and equal on server and client.

| Framework | Source of the id | Note |
|---|---|---|
| React 19 | [`useId`](https://react.dev/reference/react/useId) | Several roots on a page need an `identifierPrefix`, the same on server and client. The format [changed within 19](https://react.dev/blog/2025/10/01/react-19-2#update-the-default-useid-prefix): `:r:` in 19.0, `«r»` in 19.1, `_r_` in 19.2. Never build or match such an id by hand |
| Svelte 5 | [`$props.id()`](https://svelte.dev/docs/svelte/$props#$props.id()) | From 5.20.0. One per component instance; add a suffix for each part |
| Solid 1.9 | [`createUniqueId`](https://unpkg.com/solid-js@1.9.21/types/render/component.d.ts) | Outside hydration it is a [counter](https://unpkg.com/solid-js@1.9.21/dist/solid.js) |
| Solid 2 | [`createUniqueId`](https://docs.solidjs.com/reference/solid-js/components-context/create-unique-id) | Call it in the component body, so that server and client agree |

Ids for relations are not keys. React [says so for `useId`](https://react.dev/reference/react/useId#caveats). To find a part in a test or a script, use `data-part` and not the generated id.

## Children

- React: reading and changing `children` with the `Children` methods is [uncommon and leads to fragile code](https://react.dev/reference/react/Children). A wrapped option is not found that way. Let each part register through context, or take the options as data.
- Svelte 5: children are [snippets](https://svelte.dev/docs/svelte/snippet), which a component renders and does not search. Use context for the parts, or pass data and a snippet for one row.
- Solid: [`children()`](https://docs.solidjs.com/reference/solid-js/components-context/children) resolves them once. Reading `props.children` in several places creates them several times.
- In all three, a component does not change by script the attributes that the framework renders. The next render may put them back.

## Values

- React: an input is [controlled or uncontrolled for its lifetime](https://react.dev/reference/react-dom/components/input#caveats), and a controlled one must update its state synchronously in `onChange`. So the draft of a combobox is state that changes with every key, and the accepted value is a second one.
- Svelte 5: a component [can override a prop for a while](https://svelte.dev/docs/svelte/$props#Updating-props) without telling the parent. That fits a draft. The accepted value goes back through a callback or a `$bindable` prop.

## Server rendering

The browser parses the server's HTML before the framework reads it. If the parser moves something, the tree no longer matches.

| Framework | On a mismatch |
|---|---|
| React 19 | [The content must be identical, and attribute differences may stay unrepaired](https://react.dev/reference/react-dom/client/hydrateRoot#caveats) |
| Svelte 5 | [`hydration_mismatch`](https://svelte.dev/docs/svelte/runtime-warnings#Client-warnings-hydration_mismatch), with HTML that the browser repaired as its example. The compiler reports [`node_invalid_placement`](https://svelte.dev/docs/svelte/compiler-errors#node_invalid_placement) for a `div` in a `p` |
| Solid 2 | [Warnings for a different tag or structure](https://docs.solidjs.com/concepts/rendering-and-ssr). It reports [`INVALID_HTML_NESTING`](https://docs.solidjs.com/guides/ssr-safe-code) when children put a `div` into a component's `p`. A text that differs gives no warning, and the server's text stays |

- State what each part may contain: [element.md](element.md#what-a-part-may-contain). A component that renders `<p>{children}</p>` breaks as soon as a page passes a block.
- What depends on time, locale, storage or the window is read after hydration: in an effect in React ([two passes](https://react.dev/reference/react-dom/client/hydrateRoot#handling-different-client-and-server-content)), or with a server snapshot in [`useSyncExternalStore`](https://react.dev/reference/react/useSyncExternalStore); in [`onMount`](https://svelte.dev/docs/svelte/lifecycle-hooks#onMount) in Svelte; in [`onSettled`](https://docs.solidjs.com/concepts/rendering-and-ssr) in Solid 2.
- Role, name and relations belong in the server's HTML. If a script writes them after hydration, the page is without them until then.

## Overlays

- React: a [portal](https://react.dev/reference/react-dom/createPortal) changes the place in the DOM, while events still bubble along the React tree. A `closest()` from inside the portal does not find the component.
- Solid 2: [a `Portal` is empty in the server's HTML](https://docs.solidjs.com/reference/solid-web/rendering-ssr/hydrate).
- A native [`popover`](https://html.spec.whatwg.org/multipage/popover.html#dom-showpopover) is shown in the top layer and keeps its place in the DOM. Ids, `closest()` and form owner stay as they are, so prefer it to a portal. What a popup in a dialog needs: `overlay.portal-inside`.

## Custom elements inside a framework

- A custom element with parts in light DOM shares its children with the framework. Give the framework a container of its own: [ownership.md](ownership.md#parts).
- React 19 sets a prop as a [property when the element has one, else as an attribute](https://react.dev/blog/2024/12/05/react-19#support-for-custom-elements). On the server it writes only primitive values, so options passed as an array are missing in the server's HTML.
- An attribute the component manages is not also written in the template. Two writers: [mistake 7](mistakes.md#7-one-rule-or-attribute-with-two-writers).
