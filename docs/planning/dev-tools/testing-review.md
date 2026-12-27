---
status: accepted
owner: maintainer
---
# testing-review: scope from the answers on #714

Scope note of 2026-12-26 for T-1341 ([#714](https://github.com/kimgranlund/nonoun-work/issues/714)). The skill reviews all checks of a project together and says which are worth their cost. Four projects answered on the first day. The maintainer decided the same evening to build now. The issue stays open until 9 January 2027, and later answers become follow-ups.

Contents: [Who answered](#who-answered) · [Answers](#answers) · [Where they differ](#where-they-differ) · [Decided](#decided) · [Left out](#left-out) · [Not known](#not-known)

## Who answered

| | Project | Kind |
|---|---|---|
| A | TypeScript UI across several hosts with offline exports | K1 |
| B | UI library and guide, JavaScript with a small strict TypeScript part, Python browser tests | K1, K4 |
| C | static website, mostly Python, written and checked by agents | K5, K4 |
| D | text lookup command line tool; answered Q7 and Q8 only | K3 |

A, B and C come from the same account. We did not check their findings in their code. No project with a server and a database (K2) answered, so nothing here is proven where a mistake damages stored data.

## Answers

| Finding | Rests on |
|---|---|
| No project reports a deleted test | C says so and B kept all 138 of its guide tests, seen; A names none |
| No test was found needless because of a stricter type or setting | B, seen; A gives it as its own judgement; C has few types to tighten |
| Repeated setup was the cost: nine export calls became one; shared browser processes halved a stage from 386 to 173 and 197 s | A and B, seen |
| A slow suite that runs only when its files change: the normal run went from about 19 to 4 s | C, seen; A's selector does the same and runs everything for an unknown path |
| A snapshot recorded counts where it needed patterns: it changed 7 times in a week, and nearly half of its checker worked around the counting | C, seen |
| Real mistakes that no check looked for: conflict markers and two menus with one name, on the main branch with green checks | C, seen. A lost shared artwork and B answered a date question wrongly, but A could not say whether the tests were green, and B's never left the release candidate |
| Red CI was mostly process: at least 65 of 72 failed runs lacked an approval label | C, seen |
| A fresh reviewer found a blocker in each of three changes that passed their own tests | C, seen; B's independent review found two missed cases |
| Similar tests can protect different things: another entry point, another input, a wrong download target | A, B and D, seen |
| A new tool said "0 errors" because it had checked no files | C, seen; A found a test host outside the lint scope |

## Where they differ

- **Run less often.** C and A save the most by running a suite only when its inputs change. C's first condition was wrong: an earlier step rewrote a date, so it was true almost always. Both agree on the safe side: when it cannot tell, it runs.
- **The same suite three times.** The first plan calls this waste. C keeps all three, because each run is short and the last one uses main's own copy. So a repeat is a question, not a fault.
- **Types first.** The maintainer's prompt starts with types and lint. In these answers they closed gaps and removed no test.

## Decided

"Faster feedback first" (T-1346): one skill, `dev-tools:testing-review`, instructions and a report form. It starts by itself when a request fits. For this and for `model-gateway` the maintainer raised the size limit of the descriptions in `dev-tools` from 2,200 to 2,450 characters. It reads and reports, and changes nothing unless asked. In this order:

1. **Why is it red?** Sort the last failed runs into defect, process, flaky and environment, before looking at tests.
2. **List the checks with their cost:** what each protects, time, how often it runs, what it includes, last real finding, and which files it really looks at.
3. **Find repeated work:** setup that could be shared, a suite that could run only when its inputs change, a snapshot that records the wrong thing, the smallest safe rerun after a failure. Repeated setup is not the same as repeated checks.
4. **Find what no check looks at,** starting from mistakes that got through. Types, compiler options and lint are one answer among others.
5. **Recommend by value.** Each entry names the failure, the check that stays, and a proof both ways: a planted mistake turns the remaining check red, and a harmless everyday change passes.
6. **Say what must stay and why,** among them the tests that plant a mistake.

## Left out

- A script that plants mistakes. An agent can do it in a copy. It becomes a ticket when somebody misses it.
- A target number, a coverage goal, deleting tests.
- Flaky tests (`flaky-gates`) and making one check discriminate (`sdlc:checks-that-bite`): linked by name, not repeated.

## Not known

- Whether the advice holds for a server with a database.
- Whether the savings last. C's "after" numbers come from one day.
