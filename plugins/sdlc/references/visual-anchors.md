# Visual anchors

An example line for each anchor of the closed emoji set the `sdlc` session agents (`factory`, `hybrid`, `live`) and the `sdlc-feed` output style use when they talk. This file does not define the set. The authority is the talk block of [`output-styles/sdlc-feed.md`](../output-styles/sdlc-feed.md), the lines between `<!-- sdlc:talk:start -->` and `<!-- sdlc:talk:end -->`; rule 3 holds the set. `scripts/check.py` item 63 fails when the anchors in the table below differ from that set. A change to the set is made in the block first, then here. One anchor per line, first character of the line, followed by the item and the reason. The set carries meaning only. It is not used in code, commit messages, tickets or documents. The `rag-board` skill uses the same four state glyphs.

| Group | Anchor | Means | Example line |
|---|---|---|---|
| State | 🟢 | done, ok | 🟢 T-0452 merged and closed |
| State | 🟡 | needs a look, nothing lost yet | 🟡 T-0450 stalled at planning |
| State | 🔴 | blocked, cannot proceed | 🔴 gate timed out, rc 3 |
| State | ⏳ | waiting on a role, gate or person | ⏳ verifier L2 running 11 minutes |
| Direction | 👉 | the one next action | 👉 Run `check.sh` |
| Direction | ❓ | a decision for the user | ❓ Push main fast-forward to origin now? |
| Direction | 🔁 | retry, replan or second round | 🔁 verifier round 2 after one fix |
| Event | 🏆 | a win: a measure moved the right way or a goal was met | 🏆 K-002 lost minutes 1364.7 to 0 |
| Event | 🚀 | shipped: released, pushed or published | 🚀 v0.22.4 published to the marketplace |
| Event | 🔀 | merged into main or an integration branch | 🔀 wave 38 merged into main, checks green |
| Event | 🎫 | a ticket filed | 🎫 T-0466 filed for the flaky gate |
| Event | 🧹 | cleanup done, lanes or branches removed | 🧹 6 lanes archived after the merge |
| Guard | ⚠️ | a likely problem, with its likely cost | ⚠️ gate lock may time out again |
| Guard | 🛑 | stopped on purpose by a rule or cap, state written | 🛑 budget cap reached at $7.94 |
| Guard | 🐛 | a defect or failing check found | 🐛 selftest flakes under peer load |
| Guard | 🔑 | needs the user's authorization | 🔑 publish needs your go |
| Measure | 📊 | a metric reading | 📊 K-005 first pass 89 of 123 |
| Measure | 💰 | cost or budget | 💰 $5.99 of $10 budget spent so far |
| Measure | ⏱️ | duration or time estimate | ⏱️ about 15 minutes left on the gate |
| Measure | 🧪 | an experiment, replay or A/B | 🧪 overlay A/B: no change |

## Rules

- At most 8 anchored lines per reply; a reply with no state to report has none.
- Never two anchors on one line, never an anchor with no text after it, never an anchor mid-sentence.
- Pick the narrowest meaning: a win is 🏆 and not 🟢; a deliberate stop is 🛑 and not 🔴; a likely problem is ⚠️ and not 🟡.
- A new anchor joins the set only with a measured use. `scripts/reply_lint.py` counts each anchor's use; one unused for 14 days is a candidate to remove.
