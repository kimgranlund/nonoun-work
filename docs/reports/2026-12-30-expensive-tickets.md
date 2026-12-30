---
doc-type: report
---

# Why a few tickets cost a third of a release, 30 December 2026

Waiting made them expensive, not writing. A builder's prompt cache lives five minutes. Each time a builder waits longer than that for a long check, its next step pays for the whole conversation again. Since T-1257 that was about $690 of the $1,252 that building cost, or 55 % (T-1420, #811).

[V] The counts come from the transcripts of 125 builder runs and 210 checker runs since T-1257 on this machine. [V] All cache writes in them have the five minute lifetime. Dollar amounts are estimates at list prices, not a bill. A "repeat" is a step after a pause that wrote at least 40 % of the earlier conversation again and read less than half of it.

## The tickets

| Ticket | Size | Criteria | Checks | Building | of which repeats | Repeats | Checking |
|---|---|---|---|---|---|---|---|
| T-1114 | L3 | not counted | 2 | $3.66 | $0 | 0 | $8.32 |
| T-1136 | L3 | 5 | 2 | $7.64 | $2.45 | 3 | $18.23 |
| T-1372 | L2 | 5 | 8 | $87.13 | $65.05 | 52 | $4.84 |
| T-1371 | L3 | 7 | 3 | $52.37 | $37.71 | 29 | $3.17 |
| T-1374 | L3 | 6 | 5 | $35.01 | $21.48 | 20 | $19.82 |
| T-1378 | L3 | 7 | 2 | $24.06 | $12.84 | 14 | $19.67 |

The amounts differ from those on the What shipped page, because the run records count only part of a builder that was continued several times.

## What they share

- Long conversations. The largest step of T-1371, T-1372, T-1374 and T-1378 held between 562,000 and 698,000 tokens. One repeat of 600,000 tokens costs about $3.
- Many pauses of 5 to 60 minutes. 114 of the 115 repeats in these four tickets followed such a pause, and one followed a longer one.
- T-1136 and T-1114 were expensive for another reason: their checks ran on the most expensive model, and each needed two.

It is common, not special to these tickets. 53 of 125 builder runs since T-1257 had five repeats or more, the median was three, and 24 had none.

What I did not find: a link with the number of criteria. T-1372 is the most expensive ticket and has only five.

## Proposals

| | Change | Would have saved since T-1257 |
|---|---|---|
| 1 | Builders get a cache lifetime of one hour. Claude Code has a field for it in an agent's own file (`experimental: cacheTtl: 1h`) | about $565, or 45 % of building |
| 2 | A builder starts all long checks at once and waits one time, instead of looking in between | not measured; it lowers the number of repeats, also on hosts without the field |
| 3 | The session that lands the work runs the long checks, and the builder is called back only for a fault | not measured; it overlaps with 1 and 2 |

How 1 was worked out: writing for one hour costs twice the input price instead of 1.25 times. The 146 million repeated tokens become reads, which saves about $690. The other 42 million written tokens cost about $125 more.

- Checkers should keep the five minutes. They repeat little ($58 of $315), and the higher price would use that up.
- [V] The field and the prices stand in the documentation of Claude Code, [prompt caching](https://code.claude.com/docs/en/prompt-caching), and of the [Claude API](https://platform.claude.com/docs/en/build-with-claude/prompt-caching).
- [U] Nobody here has tried the field yet. The documentation says that it is ignored while a subscription uses extra credits. A trial must show `ephemeral_1h_input_tokens` in a builder's transcript.
- Codex keeps its own cache rules. This report says nothing about them.
