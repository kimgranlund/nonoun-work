# UI architecture

Section 14 of the project instructions template, moved here whole from [SKILL.md](../SKILL.md).

- CSS in cascade layers (reset, tokens, base, components, patterns, modules, layouts, views, utilities), with each piece wrapped in `@scope` and using `:where()` selectors so specificity stays at zero.
- Color tokens come from a 12-step scale system such as Radix: one neutral plus one accent, in light and dark. Treat materials (flat, physical, outline) as a system rather than one-off styles.
- Structure: components → patterns → modules → layouts → views → flows, each in its own folder.
- Views read through queries and write only through commands.
- Keep the runtime small, with one consistent API (define, store and events, command bus), so it can be replaced later.
