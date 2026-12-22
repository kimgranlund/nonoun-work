<!-- Generated copy of plugins/design/skills/ui-materials/references/fills.md. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs. Only the CSS of its base block is here. -->

## Base block

```css
:root {
  /* palette inputs (terms.json › inputs) */
  --bg: var(--colors-bg);                 --display: var(--colors-black);
  --element: light-dark(var(--colors-surface, var(--colors-bg)), var(--colors-bg-muted));   /* light, dark */
  --overlay: var(--colors-bg-overlay, var(--element));
  --element-pressed: light-dark(var(--colors-bg-muted-active), var(--colors-bg-subtle));
  --recess: light-dark(var(--colors-bg-muted), var(--colors-bg));
  --etch: light-dark(var(--colors-neutral-3), var(--colors-neutral-2));
  --accent: var(--colors-primary-solid);  --accent-pressed: var(--colors-primary-solid-active);  --signal: var(--colors-primary-solid);  --hole: var(--colors-neutral-6);
  --select: var(--colors-bg-inverse);     --tint: var(--colors-bg-selected-multiple);
  --line: var(--colors-border);           --line-strong: var(--colors-border-strong);

  /* material tokens (terms.json › tokens) */
  --ground-face: var(--bg);               --ground-shadow: none;
  --raised-face: var(--element);          --raised-shadow-1: none;  --raised-shadow-2: none;
  --pressed-face: var(--element-pressed); --pressed-shadow: none;
  --etched-face: var(--etch);             --etched-shadow: none;
  --recessed-face: var(--recess);         --recessed-shadow: none;  --field-shadow: none;
  --display-face: var(--display);         --display-shadow: none;   --display-cover: none;
  --overlay-face: var(--overlay);         --overlay-shadow: none;   --overlay-backdrop: none;
  --solid-face: var(--accent);            --solid-shadow: none;     --on-solid: var(--colors-primary-on-solid);
  --solid-pressed-face: var(--accent-pressed);
  --selected-face: var(--select);         --on-selected: var(--colors-fg-inverse);  --tint-face: var(--tint);
  --emissive: var(--signal);              --emissive-shadow: none;
  --hole-face: var(--hole);               --hole-shadow: none;
  --ink: var(--colors-fg);                --ink-muted: var(--colors-fg-muted);  --ink-faint: var(--colors-fg-subtle);
  --on-display: var(--colors-white); --data-1: var(--colors-data-1);       /* … one per series */
  --media-filter: none;
}
```
