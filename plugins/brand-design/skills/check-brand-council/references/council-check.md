# Count replies and match joint findings with a script

`scripts/council_check.py` applies two `council-rules` tables on any host, without model calls:
the [four outcomes of a blind reply](../../council-rules/references/blind-fanout-mechanics.md#four-outcomes-of-a-blind-reply)
and the [three states of a joint finding](../../council-rules/references/two-phase-model.md#joint-findings-three-states).
In Codex the [runner](codex.md) already applies both and writes `blind.json` and `joint.json`. In
Claude Code run it yourself. Without a shell apply the tables by hand and say so.

Build each JSON input programmatically from the verbatim replies, outside Git. The packet has the
fields in [Blind inputs](codex.md#blind-inputs), plus each critic's `report`. For this script only
`label`, `role`, `panel` (the sub-council names of the seat) and `report` are needed.

| Step | Command | Input | Output |
|---|---|---|---|
| 3, 5 | `outcomes` | The packet | `outcomes`, `retry` (re-dispatch only these, once), `counted`, `meets_minimum` |
| 6 | `outcomes` | The packet with `"contested": ["<handle>", "<handle>"]` | Also `third_voters`. An empty list means hung |
| 9 | `claims` | The packet without UNMEASURED seats | `claims` for every critic, and `ownership`. Keep `ownership` to yourself and the Chair, and tell each critic only its own ids |
| 11 | `joints` | `participants`, that `ownership`, and `replies` by handle, without UNMEASURED replies. Add `"scope": "advisory"` in an advisory run | The state of each proposal, and `corroborated` with both conclusions side by side for you to confirm |

```sh
python3 -I "$BRAND_DESIGN/scripts/council_check.py" outcomes < "$PACKET"
```

`$BRAND_DESIGN` is the plugin root (`${CLAUDE_PLUGIN_ROOT}` in Claude Code).
