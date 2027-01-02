# Replay an electric pickup proposal

Start with the [original sketch](examples/pickup.svg). In this exercise a human reads the short hood, sloping windshield and open bed as a pickup, and the bolt as electric power. If the cargo area is ambiguous, ask whether it should be open or enclosed. No image recognition or network service is needed.

## Run the trial

From the skill folder with Node 22 or later, give the command a new output directory outside the skill.

```sh
output=$(mktemp -d)
node scripts/pickup.mjs "$output/pickup-review"
node scripts/proof.mjs --overlay "$output/pickup-review/catalogue.json" before-16 after-16 > "$output/pickup-overlay.html"
```

The first command runs the whole trial. The second opens the same pair to the [standard proof workflow](proof.md). Change both IDs to compare the 32 px pair. Run the first command again with a different directory and compare the files. Existing directories are refused.

Read proof.html at 100% zoom before enlarging. The initial gap between the bolt and cab is 0.5 native units. Moving just the post gives 2 units. At 16 CSS px that changes 0.25 px to 1 px. At 32 CSS px it changes 0.5 px to 2 px. Check the registered overlay and both grounds. The window crowds the small cab. Keep that alternative in rejected/ for comparison. Both corrected drawings still need a recognition test and a product check.

## Authoring exchange

Keep the family record in version control alongside the source sketch, component pins and editable geometry. In an existing project, map those records into the same inputs. Keep replies and human decisions by revision. Put derived files in separate review and release directories. Only the approved registry can supply a release. No output of this exercise is a release.

1. Use [transport.json](examples/transport.json) as the source of policy. The [typed extension](icon-rules.md) is optional. Each approved value in this fictional study is local to it. Revisions must change with their inputs.
2. Call `prepare(family, intent, revision)` from [the exchange](../scripts/icon-exchange.mjs). The trial passes the recorded interpretation. An unclear intent yields a question. The resulting brief.json includes visible parts, locks, family and drawing pins, resolved values and reasons, [neighbours](icon-lookup.md) and failure conditions. The van tests confusion. The bus and bicycle supply wheel references.
3. An author or agent may return the [recorded reply](examples/pickup-reply.json). The only operation in this exercise replaces the named cab with its after construction. Cite the applied rule IDs and preserve both open checks. Rebuild the brief from trusted sources before applying a reply. Never accept pasted markup or a modified brief as authority. `propose` checks the entire reply before drawing. A stale revision, unknown field, forbidden part or missing rule stops the trial.
4. Use [draw](../scripts/pickup-art.mjs) for the same edit by hand. Edit the source controls for a different proposal and advance the source revision. The SVG specimens are editable snapshots. Keep the original sketch and the component record when editing them.
5. Record the per-size choice and rationale with the [registry](registry.md). The exercise simulates `review(previous, brief, reply, size, choice)` with a current SVG and history array. Accept selects a candidate in memory, reverse restores its predecessor, revise and reject leave the selection intact. Save a human decision separately. Keep rejected alternatives out of rules, catalogues and releases.

## Read the evidence

| Output | What to check |
| --- | --- |
| review.json | Cab, wheel pins, editable layers, rejected detail and open decisions for each master |
| measurements.json | [Vector and sampled ink](icon-geometry.md) at both densities. The horizontal probe at y = 9 passes through just the bolt and post. Missing raster evidence stays unknown. |
| wheel-impact.json and wheels.html | Direct and nested users, old pins and the proposed radius. No automatic adoption. |
| placements.json and modifiers.html | Anchor, priority and knockout for four treatments in both reading directions |
| axis-study.json | [Separate compatibility study](icon-axes.md) with a graded frame and a discrete truck silhouette. Its window belongs to another drawing. |
| drift.json | [Registered changes](icon-drift.md) against the proposal source, including a bounded overlay. A difference requests review. |
| migration-study.json | [Simulated registry migration](icon-lifecycle.md) with an expired exception, a stale consumer and an altered mask, then a corrected run. Simulated checks grant no actual approval. |

## Construct and place parts

The [component library](../scripts/icon-parts.mjs) keys a part by ID and revision. Each part declares its native box, source, named anchors, parameter ranges, stroke policy and ordered layers. Place an instance by subtracting its anchor, applying positive uniform scale, then translating to the destination. Apply enclosing transforms last. Fixed strokes stay in source units. Scaled strokes follow the accumulated scale. A layer is a circle, an ordered list of absolute path commands with coordinate pairs, or another pin. Unsupported transforms must be resolved by the author first.

Flatten only for proof or delivery. Retain the original instances. For a detached local copy store the returned ink in a top-level detached instance in destination coordinates. It has no dependency edge. To preview revision 2, change only the selected pins on a copy and compare the affected masters and states. A radius override stays explicit. See the [wheel and arrowhead tests](../tests/icon-parts.test.mjs) for a nested assembly and transformed controls.

## Place a modifier

Pass the master returned by `draw({size})` to [compose](../scripts/icon-modifiers.mjs) with the requested IDs and `{size, rtl, rules}`. An empty list returns the original SVG byte for byte. Otherwise a mark replaces the bolt. The highest priority gets the single slot. A prohibited pair or a tie for first stops placement.

The vehicle stays fixed. The disabled slash runs from (2, 2) to (18, 18) in both directions. Badges use (27.5, 4.5) for left to right and (4.5, 4.5) for right to left. This clears the full windshield stroke and both wheels. A badge has diameter 9 at 32 px and 8 at 16 px. Its nominal circle must fit the box. The transparent cut extends one unit beyond it, including past the box where there is no ink. Check the warning dot and open counters at actual size. A collision returns a request for another drawing. Use standalone SVGs or give each embedded mask a unique ID.

## Sources

The [tracking issue](https://github.com/kimgranlund/nonoun-work/issues/1464) links the original briefs and research. The reversible editing workflow was a conceptual precedent. The [GLIF component model](https://github.com/unified-font-object/ufo-spec/blob/ffb351f0248a4670e9223bb7d13c8be443eb392c/versions/ufo3/glyphs/glif.md) informed named anchors. These drawings, operations and study values are original. For point insertion and join checks see the [cubic studies](icon-curves.md).
