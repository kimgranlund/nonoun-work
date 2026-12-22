# Colour, gamut and precision

## Decide which data is authoritative

- Use OKLCH when designing related colours by perceived lightness, chroma and hue. Use floating-point sRGB for an exact sRGB source or where interoperability is central. Respect an existing Display P3 or other tagged original. Never assign a new space to unchanged channels.
- Keep a single tagged master, its alpha, precision and source. Preserve input values across builds. Avoid editing decimal exports or reconstructing originals from a swatch. Store multiple encodings only as generated views with a trace back to the master.
- Six-digit hex represents 8-bit sRGB exactly. Preserve an original authored that way. When a source has more precision, exporting to hex quantises it. Wide-gamut conversion can lose colours regardless of channel precision. Generate hex only for targets that need it, label the fallback and handle alpha separately. Never treat the fallback as the master.

The [DTCG Color Module](https://www.designtokens.org/tr/2025.10/color/) uses a colour-space tag, components and optional alpha. Its optional hex fallback is allowed by that format. The fixture deliberately excludes it in authored data. Numeric OKLCH uses L in 0–1, nonnegative C and H in degrees in [0, 360). Chroma is not a percentage of gamut. Use the source format's rules for missing components and distinguish an undefined hue from a chosen zero-degree hue when interpolating greys. The numeric-only example has no missing-channel support. For sRGB use normalised encoded channels in the nominal range for authored in-gamut samples. Linear sRGB is a separate representation.

## Author a useful ramp

Start with functional anchors such as readable text, a control boundary and a selected fill. Decide how lightness should progress and where the colours must remain distinguishable. Adjust chroma per lightness and gamut, keeping a deliberate hue path. Equal OKLCH lightness steps are a starting point. Review actual patches in context, including near-white and near-black endpoints. Use a labelled difference metric such as ΔE in OKLab to find outliers. Do not treat it as a contrast test or impose one numeric tolerance across every target.

## Export deliberately

1. Validate finite channels and units. Preserve full numeric precision internally. Carry unrounded results into comparison and decide display rounding separately. Record the target profile, conversion library, version, gamut policy and output precision.
2. Convert through a colour-managed library. Check the destination gamut before reducing precision. Preserve the source, map a separate copy and report the affected IDs and measured difference. Avoid clamping raw channels as the default mapping policy. Compare results on target hardware for important identity colours. See [CSS Color 4](https://www.w3.org/TR/css-color-4/) and [Color.js gamut mapping](https://colorjs.io/docs/gamut-mapping).
3. Emit the required target. The fixture writes floating-point CSS color(srgb … / …) and preserves aliases. For other targets, supply fallbacks and progressive wide-gamut overrides only where supported. Detect meaningful hue shifts, collapsed adjacent steps, unexpected alpha loss and differences from declared thresholds after serialisation.
4. Test each semantic foreground against the actual background, including surfaces beneath translucent layers, states, images and gradients. Resolve the browser's compositing result before using the applicable luminance calculation. For WCAG 2.x sRGB contrast use relative luminance from linearised channels, never OKLCH lightness or a rounded ratio. For translucent, complex or untested wide-gamut output mark verification incomplete. The fixture refuses translucent contrast pairs.

For WCAG 2.2 AA, normal text generally needs 4.5:1 and large text 3:1. Check essential non-text UI and graphical information at 3:1 against relevant adjacent colours, accounting for documented exceptions. Distinguish contrast within a state from the contrast between two successive states. Also check non-colour cues, forced colours and focus visibility. These tests cannot alone establish compliance. See [text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) and [non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html).
