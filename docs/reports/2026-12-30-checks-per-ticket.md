---
doc-type: report
---

# Did rule proofs reduce the number of checks? 30 December 2026

No. Since 1.0.84 a builder must show for each new rule that a case fails without it (T-1271, #635). The rule finds real gaps in tests, but it did not save checks: the average rose from 1.12 to 1.70 per ticket. Recommendation: keep the rule, and stop failing a change for a line that is only missing in the report (T-1413, #804).

[V] The counts come from the run records of this machine with `ticket-costs.py --split v1.0.84`: 831 tickets, 823 of them with an independent check, 10 records unreadable. [V] The reasons come from the result of each failed first check, read one by one.

## Checks per ticket

| | Before 1.0.84 | Since 1.0.84 |
|---|---|---|
| Tickets with a check | 724 | 99 |
| Average number of checks | 1.12 | 1.70 |
| First check failed | 42 (6 %) | 38 (38 %) |
| Three checks or more | 15 (2 %) | 15 (15 %) |
| L1, average | 1.11 | 1.12 |
| L2, average | 1.11 | 1.78 |
| L3, average | 1.21 | 1.91 |

The rule is not the only difference. The checkers also read deeper and the tickets changed more of the landing itself, so the numbers do not prove that the rule alone caused the rise.

## Why the 38 first checks failed

| Reason | Tickets | Which |
|---|---|---|
| The change or the ticket was wrong | 20 | T-1289, T-1290, T-1291, T-1293, T-1297, T-1298, T-1305, T-1313, T-1320, T-1325, T-1337, T-1346, T-1348, T-1351, T-1372, T-1378, T-1383, T-1384, T-1399, T-1400 |
| The change was right, but a rule had no case that fails without it | 13 | T-1299, T-1300, T-1303, T-1321, T-1324, T-1326, T-1327, T-1336, T-1339, T-1347, T-1386, T-1387, T-1401 |
| The change and its cases were right, and only a line in the builder's report was missing | 5 | T-1333, T-1352, T-1371, T-1380, T-1385 |

- 18 of 38 first checks, almost half, failed on a rule proof and not on wrong behavior.
- Without those 18 the first check would have failed for 20 of 99 tickets.
- T-1348 and T-1401 fall in two groups. T-1348 also lacked a rule proof. In T-1401 some of the missing lines had a case and some had none. Each is counted once.

## Recommendation: change the rule

1. Keep it for a rule without a case. Those 13 gaps were real: a later change could have removed the rule without a red test.
2. A line that is only missing in the report is a note, not a fail, when the checker has seen the case fail itself. The checker writes the line. That would have saved five second checks, about $2.40 at list prices, and five waits for a builder.

Point 2 makes a refusal a note, so the maintainer decides it.

T-1409 has since added a command that finds rules without a case before the check. Too few tickets have used it to say whether it helps.
