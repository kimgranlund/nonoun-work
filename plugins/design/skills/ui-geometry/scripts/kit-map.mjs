// Which affine-preset row each length token of @affine-ui/tokens is (references/affine-kit.json), for
// scripts/kit-parity.test.mjs. Every token in the fixture is in exactly one of MAP, INPUTS or INTERNAL; a new kit token
// fails the coverage test until it is placed. GAPS lists the tokens known to differ from the preset, or with no row yet,
// each with the plan's gap id: the parity test expects each to fail and fails when one passes, so the list only shrinks.

/** Kit token → row id in derive({ preset: PRESETS.affine }), or null where the preset has no row yet (a gap). */
export const MAP = {
  '--control-slot': 'controls.control.s',
  '--control-margin': 'controls.control.i', // the kit's M is the preset's I; the kit's I is M − B (G7)
  '--control-inset': 'collections.border.d_c-inner-padding',
  '--control-gutter': 'controls.gap.hosted',
  '--control-height': 'controls.control.h',
  '--control-row-gap': 'controls.gap.grouped',
  '--control-icon-sm': 'controls.icon.a.sm',
  '--control-icon-md': 'controls.icon.a.md',
  '--control-icon-lg': 'controls.icon.a.lg',
  '--control-text-edge': 'controls.control.t',
  '--control-end-empty': 'controls.control.button-end',
  '--control-end-cell': 'controls.control.end-cell',
  '--radius-control': 'controls.curvature.r',
  '--radius-nested': 'controls.curvature.r_s',
  '--radius-surface': 'containers.curvature.r-card-slot',
  '--radius-dialog': 'containers.curvature.r-dialog',
  '--type-leading': 'unit.type.leading',
  '--type-label': 'unit.type.label-md',
  '--type-label-sm': 'unit.type.label-sm',
  '--type-label-lg': 'unit.type.label-lg',
  '--type-body': 'unit.type.body-md',
  '--type-body-sm': 'unit.type.body-sm',
  '--type-body-lg': 'unit.type.body-lg',
  '--type-title': 'unit.type.title-md',
  '--type-title-sm': 'unit.type.title-sm',
  '--type-title-lg': 'unit.type.title-lg',
  '--type-subheading': 'unit.type.subheading-md',
  '--type-subheading-sm': 'unit.type.subheading-sm',
  '--type-subheading-lg': 'unit.type.subheading-lg',
  '--type-heading': 'unit.type.heading-md',
  '--type-heading-sm': 'unit.type.heading-sm',
  '--type-heading-lg': 'unit.type.heading-lg',
  '--type-display': 'unit.type.display-md',
  '--type-display-sm': 'unit.type.display-sm',
  '--type-display-lg': 'unit.type.display-lg',
  '--type-line-label': 'unit.type.label-md-line',
  '--type-line-body': 'unit.type.body-md-line',
  '--type-line-title': 'unit.type.title-md-line',
  '--small-mark-sm': 'controls.mark.mark.sm',
  '--small-mark-md': 'controls.mark.mark.md',
  '--small-mark-lg': 'controls.mark.mark.lg',
  '--small-mark-radius-sm': 'controls.mark.mark-radius.sm',
  '--small-mark-radius-md': 'controls.mark.mark-radius.md',
  '--small-mark-radius-lg': 'controls.mark.mark-radius.lg',
  '--small-switch-width-sm': 'controls.mark.switch-track.sm',
  '--small-switch-width-md': 'controls.mark.switch-track.md',
  '--small-switch-width-lg': 'controls.mark.switch-track.lg',
  '--small-switch-thumb-sm': 'controls.mark.switch-thumb.sm',
  '--small-switch-thumb-md': 'controls.mark.switch-thumb.md',
  '--small-switch-thumb-lg': 'controls.mark.switch-thumb.lg',
  '--small-range-thumb-sm': 'controls.mark.range-thumb.sm',
  '--small-range-thumb-md': 'controls.mark.range-thumb.md',
  '--small-range-thumb-lg': 'controls.mark.range-thumb.lg',
  '--small-range-track-sm': 'controls.mark.range-track.sm',
  '--small-range-track-md': 'controls.mark.range-track.md',
  '--small-range-track-lg': 'controls.mark.range-track.lg',
  '--small-range-thumb-width': 'collections.track.slider-thumb-width',
  '--small-nested-height': 'controls.control.h_o',
  '--levels-field-gap': 'containers.gap.label-control-control-help',
  '--levels-group-gap': 'containers.gap.between-form-fields',
  '--levels-surface-padding': 'containers.frame.nest-f-0-depth',
  '--levels-section-gap': 'layout.gap.section',
  '--levels-dialog-padding': 'containers.frame.dialog-inset',
  '--levels-region-padding': 'containers.frame.panel-inset',
  '--layout-sidebar-width': 'containers.width.panel',
  '--layout-rail-width': 'containers.width.rail',
  '--layout-header-height': 'layout.width.header',
  '--layout-measure': 'layout.width.measure',
  '--layout-dock-width': 'layout.width.docking-width',
  '--popup-step': 'collections.width.popup-step',
  '--popup-cap': 'collections.width.popup-cap',
  '--page-margin': 'layout.grid.m',
  '--page-gutter': 'layout.grid.g',
  '--page-inset': 'layout.grid.column-inset',
  '--page-margin-regular': 'layout.width.viewport-margin',
  '--page-margin-compact': 'layout.grid.m-compact',
}

/** Constants the kit names as inputs: a preset key, not a row. */
export const INPUTS = {
  '--control-border': 'b, the border (unit.border.b is not emitted: a constant, not a line)',
  '--control-slot-offset': 'the slot line\'s offset, preset key slot',
  '--control-margin-offset': 'the margin line\'s offset, preset key inset',
  '--control-row-gap-floor': 'the row gap\'s px floor, the third entry of its source line',
  '--radius-offset': 'the radius line\'s offset, preset key soft',
  '--layout-sidebar-offset': 'the sidebar line\'s offset, preset key widths.panel',
  '--small-range-track-cut': 'the range track\'s cut, preset key marks.sizes.rangeCut',
  '--tiers-content-text': 'the content tier\'s text step (G3)',
  '--tiers-brand-text': 'the brand tier\'s text step (G3)',
  '--type-display-offset': 'the display line\'s offset',
  '--type-heading-offset': 'the heading line\'s offset',
  '--type-subheading-offset': 'the subheading line\'s offset',
  '--type-label-step': 'the label\'s step from the body',
  '--type-title-step': 'the title\'s step from the body',
  '--type-step': 'the step between the sm, md and lg columns (G2)',
  '--type-role-gap': 'the least gap between roles from title up (G1)',
  '--type-floor': 'the least text size (G1)',
  '--type-label-tracking': 'a button label\'s tracking, in em; not a length of the geometry',
}

/** Intermediates the kit composes its roles from; a reader reads the role, not these. */
export const INTERNAL = {
  '--type-f-sm': 'the text size the sm column reads, F − step',
  '--type-f-md': 'F',
  '--type-f-lg': 'the text size the lg column reads, F + step',
  '--type-s-sm': 'the slot at the sm column\'s text size',
  '--type-s-md': 'the slot at F',
  '--type-s-lg': 'the slot at the lg column\'s text size',
  '--levels-surface-base': 'S before the tier: levels-surface-padding reads it',
  '--levels-dialog-base': 'H before the tier: levels-dialog-padding reads it',
}

/** Tokens that differ from the preset (or have no row), with the plan's gap id, in the product tier. */
export const GAPS = {}

// The linked contract is shared. The CSS spellings and line units belong to each package.
const common = {
  controlHeight: 'control-height', controlUnit: 'control-unit', layoutUnit: 'layout-unit',
  textEnd: 'control-side-padding', iconEnd: 'control-icon-padding', partGap: 'control-part-gap', controlGap: 'control-gap'
}
export const LINKED = {
  affine: {
    ...common, textStep: 'control-step', controlRadius: 'radius-control',
    labelLine: 'type-line-label', bodyLine: 'type-line-body',
    iconSmall: 'control-icon-sm', iconMedium: 'control-icon-md', iconLarge: 'control-icon-lg',
    mediumIconOuterInset: 'control-icon-outer-inset', mediumIconClearance: 'control-icon-clearance',
    fieldLabelGap: 'levels-field-gap', fieldGroupGap: 'levels-group-gap',
    cardInset: 'levels-surface-padding', pageInset: 'page-margin'
  },
  nowind: {
    ...common, textStep: 'step', controlRadius: 'control-radius',
    labelLine: 'label-line', bodyLine: 'body-line',
    iconSmall: 'icon-small', iconMedium: 'icon-medium', iconLarge: 'icon-large',
    mediumIconOuterInset: 'medium-icon-outer-inset', mediumIconClearance: 'medium-icon-clearance',
    fieldLabelGap: 'field-label-gap', fieldGroupGap: 'field-group-gap',
    cardInset: 'card-content-inset', pageInset: 'page-content-inset'
  }
}
