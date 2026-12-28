// An exact construction: how three rounds of marking the same share of each line find a point on a cubic curve
// (de Casteljau). Every position and every number in a label is computed.
export function build({ g, s }) {
  const t = 0.3, curve = [[70, 300], [130, 90], [420, 90], [520, 280]];
  const round = (points) => points.slice(1).map((q, i) => g.lerp(points[i], q, t));
  const first = round(curve), second = round(first), [found] = round(second);

  // what the figure claims: the point lies on the curve, and the last line touches the curve there
  const off = g.length(g.sub(found, g.cubic_point(curve, t)));
  const turn = g.cross(g.unit(g.sub(second[1], second[0])), g.unit(g.cubic_d1(curve, t)));
  if (off > 1e-9 || Math.abs(turn) > 1e-9) throw new Error("the construction misses the curve");

  const share = g.pct(t), [p0, p1, p2, p3] = curve;
  return s.doc(600, 400, "A point on a curve in three rounds",
    `A cubic curve with its four control points. Marking ${share} along each of the three lines between them gives three points, ${share} between those gives two, and ${share} between those gives one. That last point lies on the curve, and the last line touches the curve there.`, [
      s.text([30, 40], "A point on a curve in three rounds", "fig-title"),
      s.text([30, 62], `Each round marks ${share} of every line`, "fig-label-sm"),
      s.line(p0, p1, "fig-handle"), s.line(p1, p2, "fig-handle"), s.line(p2, p3, "fig-handle"),
      s.line(first[0], first[1], "fig-ghost"), s.line(first[1], first[2], "fig-ghost"),
      s.line(second[0], second[1], "fig-guide"),
      s.curve(curve),
      first.map(s.control), second.map(s.control),
      curve.map(s.anchor), s.mark(found),
      s.text([p0[0], p0[1] + 24], "start", "fig-label-sm", "middle"),
      s.text([p3[0], p3[1] + 24], "end", "fig-label-sm", "middle"),
      s.arrow([330, 240], g.add(found, [8, 10]), { hi: true }),
      s.text([336, 252], `(${g.fmt(found[0], 1)}, ${g.fmt(found[1], 1)})`),
      s.text([336, 270], "on the curve, by construction", "fig-label-sm"),
      s.text([30, 376], `${share} of the way in time is ${g.pct(g.arc_length(g.split_cubic(curve, t)[0]) / g.arc_length(curve), 1)} of the length.`, "fig-label-sm"),
    ]);
}
