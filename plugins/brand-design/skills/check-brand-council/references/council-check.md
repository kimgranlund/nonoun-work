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
| 9 | `claims` | The packet without UNMEASURED seats | `claims` for every critic, and `ownership`. Keep `ownership` private and tell each critic only its own ids |
| 10 | `chair` | `participants`, the same `claims` list and `replies` by handle (null for UNMEASURED) | Anonymous claims and replies by slot for the Chair |
| 11 | `joints` | `participants`, that `ownership`, and `replies` by handle, without UNMEASURED replies. Add `"scope": "advisory"` in an advisory run | The state of each proposal, and `corroborated` with both conclusions side by side for you to confirm |

```sh
python3 -I "$BRAND_DESIGN/scripts/council_check.py" outcomes < "$PACKET"
```

`$BRAND_DESIGN` is the plugin root (`${CLAUDE_PLUGIN_ROOT}` in Claude Code).

## Prepare the Claude Code Chair dispatch

Keep the participant order fixed privately. The first participant is `s01`, then `s02`,
and so on. Include the persona for project display names that differ from the handle
(use a first line of the form `# Display Name — lens`). Run:

```sh
python3 -I "$BRAND_DESIGN/scripts/council_check.py" chair < "$ROUND"
```

The command replaces signatures and masks handles and display names inside replies.
It checks the finished JSON and Chair agent text for remaining names and attribution fields.
Use stdout alone, unchanged, as the unnamed Chair's prompt. Never forward the input packet
or the output of `claims`. On failure or without the checker, report that anonymous delivery
was unavailable and leave phase 2 UNMEASURED. Only after the Chair ends, use the saved
order and originals to attribute the report and run `joints`.

## Check a project's own collector

A project may read the replies with its own code, for example a parser copied from an older version.
Before a paid run, compare it with `outcomes`. The check sends synthetic replies and calls no model:

```sh
python3 -I "$BRAND_DESIGN/scripts/council_check.py" collector -- python3 council/answer.py
```

The command after `--` runs once per reply, from the current folder. It gets a packet with one seat on
stdin and prints a JSON object. `outcomes` maps the handle to `findings`, `clean pass`, `abstention` or
`failed`. `retry` and `counted` are optional lists of handles, compared when present. Call only the
project's code that reads a reply, never the code that dispatches a critic. For a parser `read_reply`
in `council_wrapper.py` that raises `ValueError` on a bad reply, `council/answer.py` is:

```python
import json
import sys

from council_wrapper import read_reply  # The project's own parser, in the same folder.

packet = json.load(sys.stdin)
outcomes = {}
for handle, seat in packet["participants"].items():
    try:
        outcomes[handle] = read_reply(seat["report"], handle, packet)
    except ValueError:
        outcomes[handle] = "failed"
print(json.dumps({"outcomes": outcomes, "retry": [h for h in outcomes if outcomes[h] == "failed"]}))
```

The replies are an abstention of a spoken-only critic, a clean and a critical verdict, malformed
footers, no reply, and exclusions that wrongly carry a finding. Each `DIFFERENT` line names the reply
and both answers. The exit code is 0 when all agree and 1 on a difference, a collector that gives no
answer, or judge instructions that no longer match the replies.

## Upgrade note: a judge may abstain in the blind round

**What changed.** In brand-design 0.20.0 and older every blind reply ended with a `Verdict: ` line. Now
a critic whose persona excludes the medium returns an empty table and one `Abstention: ` line in its
place. That is a valid reply.

**Is your project affected?** Only if its own code reads the replies. Look for code that requires
`Verdict:`, then run the check above. An affected collector differs on `spoken-only abstention`: it
retries that critic, pays for a second reply, and records the seat UNMEASURED.

**What to do.** Prefer `council_check.py outcomes` over a copy, so the next change arrives with the
plugin. If you keep a copy, change it until the check passes. Do not make the parser accept any reply
without a verdict: a missing footer is still a failure.

An exclusion by medium is not missing evidence. An abstention is a complete answer: keep it visible,
do not retry it, and do not count it toward the minimum. UNMEASURED means that a critic who should
have judged gave no usable reply twice.
