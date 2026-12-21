# Canonical tests — the concrete diagnostics this family runs

Each test is [verified] as a specific, repeatable prompt drawn from a persona file
(`check-brand-council/references/critics/`, dated 2026-08-20).

1. **The wife test** (David A.) — read the headline as if the reader were a specific real
   person you respect; rewrite anything you wouldn't say to her face [verified].
2. **The adjective-underline test** (David A.) — underline every adjective and demand the fact
   it stands in for; where no fact exists, cut it [verified].
3. **The legally-true test** (David A.) — ask if a claim is actually true, not merely legally
   defensible [verified].
4. **The read-aloud test** (David A.) — read one paragraph aloud and ask whether it sounds like
   a person or a press release wearing a personality [verified].
5. **The one-sentence-worth-reading test** (David A.) — find one sentence in long copy so
   specific and well-made a reader would choose to read the next one [verified].
6. **The over-correction query** (Mary N.) — for each style-guide edit, ask whether the
   original was a deliberate quirk (the brand's signature) or a genuine error [verified].
7. **The slid-inconsistency audit** (Mary N.) — find the inconsistencies (spelling, comma
   philosophy, tone) that were let slide rather than caught [verified].
8. **The correct-or-query test** (Mary N.) — for every style rule, decide whether a violation
   would be corrected outright or merely queried, and make that judgment explicit [verified].
9. **The diaeresis test** (Mary N.) — name the one deliberate, slightly odd usage choice this
   brand would defend for thirty years; its absence means no real house style exists
   [verified].
10. **The ten-writers-five-years test** (Mary N.) — check whether the guide keeps the brand
    sounding like one voice across many hands and years, and where it fails to settle a real
    dispute [verified].
11. **The thirty-year test** (Tim D.) — ask honestly whether a hero line will still be running
    in thirty years or is built to fill a campaign cycle [verified].
12. **The timestamp-strip test** (Tim D.) — check for any trend, slang, or this-quarter
    reference baked into copy meant to be timeless [verified].
13. **The product-truth test** (Tim D.) — verify that any cleverness serves the product truth,
    not the writer's own display of wit [verified].
14. **The write-up test** (Tim D.) — rewrite copy assuming the reader is more intelligent and
    more skeptical than the brief assumed [verified].

[inferred] The wife test (David A., #1) and the write-up test (Tim D., #14) test the same
underlying discipline — respect for the reader's intelligence — from two directions: David A.'s
targets condescension in TONE, Tim D.'s targets condescension in AUDIENCE ASSUMPTION. Running
both surfaces cases either alone would miss.

## Worked example: product promises against availability

[inferred] Not one of the 14 attributed tests above. It extends test 3 (legally true) and test 13
(product truth) to a claim that is true in development and not yet true for someone installing the
product. Use only the records supplied; where a record is missing, availability is unknown, not
assumed. The product, notes and importer below are fictional.

Supplied records: the **live** release note for Tallyframe 4.2 says "Export as image (PNG, SVG).
Paste a canvas into other apps as an image." The **candidate** note for 4.3-rc1 says "Export scoped
HTML (testers only). Paste editable layers; requires the Layerport importer."

| Copy | Audience | Evidence | Ruling |
| --- | --- | --- | --- |
| "Export scoped HTML now" (public headline) | Anyone installing today | Live 4.2 note lists image export only; HTML appears only in the candidate note | Fails. Not available to the public today. Reject until the live note lists HTML. |
| "Preview: scoped HTML export in the 4.3 candidate, for testers" | Testers on the candidate build | Candidate note | Passes. The qualifiers (preview, testers, candidate) match the only record. |
| "Export scoped HTML now" after the live 4.3 note lists "Export scoped HTML" | Anyone installing 4.3 | Updated live note | Passes, once the live note names it. |
| "Export scoped HTML now" with the notes removed | Unknown | None supplied | Unknown. No record supports it; do not rule it true or false. |
| "Paste your canvas as an image" | Anyone installing today | Live 4.2 note | Passes. Direct image paste needs no importer. |
| "Paste editable layers" | Candidate testers | Candidate note | Passes only if the copy names the Layerport importer. Without it, it fails: the prerequisite is essential. |

Qualifiers that must survive editing the same copy before and after release: the audience
("testers"), the build ("candidate"), and any required companion tool ("Layerport importer").
