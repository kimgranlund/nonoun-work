// Every primitive of the kit once, and an accepted finding.
export const allow = [{ rule: "label-overlap", match: "'under' and 'over' overlap", reason: "the fixture shows an accepted finding" }];
export async function build({ g, s }) {
  const curve = [[330, 150], [360, 60], [450, 60], [480, 150]], one = [30, 80, 120, 60], two = [200, 200, 140, 60];
  return s.doc(520, 300, "The kit", "Each primitive of the kit, drawn once.", [
    s.text([500, 30], "at the end", "fig-label-sm", "end"),
    s.box(one, ["One", "small line"], { hi: true }), s.box(two, ["Two"], { shape: "io" }), s.box([390, 215, 60, 60], ["Go"], { shape: "terminal" }),
    s.connect(one, two, { label: "leads to" }),
    s.arrow([60, 280], [60, 200], { label: "up" }), s.arrow([180, 40], [100, 40], { label: "back", hi: true }),
    s.region([360, 185, 120, 100], "Frame"),
    s.rect([330, 150, 150, 10], "fig-ink"), s.curve(curve), s.line([330, 160], [480, 160]),
    g.comb(curve, 1500, 12).map(([a, b]) => s.line(a, b, "fig-comb")),
    s.path("M330 170 L480 170", "fig-ghost"), s.path("M330 175 L480 175"),
    s.anchor(curve[0]), s.control(curve[1]), s.mark(curve[3]), s.circle(curve[2], 6, "fig-guide"),
    s.text([30, 30], "under"), s.text([40, 32], "over"),
  ]);
}
