# Preset constants

Every constant a preset fixes, with the standard preset's value. The equations never change; a preset is these values (`PRESETS` in `scripts/derive.mjs`). **ladder** is standard on another unit, every other constant shared. **affine** gives most of them as lines in n with its reasons in `PRESETS.affine.reasons`; `scripts/derive.mjs --lines --preset affine` prints them.

| Constant | Meaning | standard |
|---|---|---|
| a_q, b_q | unit q = a_q·n + b_q (preset key `unit.a`, `unit.b`) | ½, −3 (q = 4px at 14); ladder ¾, −6.75 (q = 3.75px, h = 30 at 14) |
| I_δ | inset by density | 1 / 1.5 / 2 |
| g_c | control gutter | ½ |
| S | slot | 5 |
| soft, κ_s | radius at the soft anchor, and its κ | 3, ¾ |
| d_c, frame row | padding of menus, listboxes and segmented hosts (a number in q, g_c or m_c) and their item height (fit: h − 2d_c; m_c: S + 2m_c; h_o; h) | ¾, fit |
| card depths | card depth ladder | 0…9 |
| ℓ | level multipliers of I: composite, group, collection, panel (region band), page | ½, 1, 2, 2, 4 |
| flow | the gaps down a page section, in body sizes F: kicker, heading, paragraph, actions, note; section padding | 1, 1¼, 1¼, 2½, 1; 3¼ |
| icons | sm (tethered to the text size F), md, lg, full (= S) | F, 4, 4.5, 5 |
| type (m_t, k_t) | size F + m_t·q, line size + k_t·q | see `references/equations.md` |
| e.y, ρ, k_a, β, σ, θ | elevation: key offset, layer ratio, anchor layer, blur ratio, spread ratio, light angle | 1, 2, 2, 2, 0, 0° |
| L, λ, B_α | layers, alpha decay, alpha budget (light / dark) | 4, ¾, 0.19 / 0.45 |
| s | elevation levels: raised, popup, floating, modal | ½, 1, 1½, 2 |
| L_i, B_i | inset series (recesses): layers, budget; levels pressed, recessed, display | 2, 0.12 / 0.30; 1, 2, 3 |
| w, o | focus ring width and offset; w = max(minWidth, ½q), minWidth 2px; whole px when crisp | ½, ½ |
| T_hit | hit targets, pointer / touch (px) | 24 / 44 |
| b | border (px) | 1 |
| A_f, D_f, c_f, w̄ | font ascent, descent, cap height, average advance (em) | 0.969, 0.242, 0.727, 0.5 |
| fluid | n(W) endpoints, step, align | (360, 14) → (1440, 16), step 2 |
| units, dials | optional: a unit per stratum; default κ per stratum, card depth and density | dials: κ_card ½ |
| spacing | popover and dialog depth as ratios of d, nesting f | ¾, 1½, ½ |
| measure, aspects, avatars, ρ_s | characters per line, ratios, avatar ladder, icon stroke ratio | 45 / 66 / 75; 1:1 … 21:9; 4, 5, 6, 8, 10, 20; 3/32 |
