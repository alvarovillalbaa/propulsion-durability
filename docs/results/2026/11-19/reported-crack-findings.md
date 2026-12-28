# AE05: reported crack histories retain distinct observation limits

The new [source intake](../../../../successors/reported-crack-growth-v1/README.md)
retains all 43 rows of NASA TN D-8224 Table I. There are 42 reported failure
lives and one life lower bound, not 43 point failures. Of 215 surface-length
reach slots, 203 have reported cycle values, four explicitly failed before the
length was reached, three lost measurement data and five are unreported.
All 172 adjacent interval slots remain; 161 supply surface-coordinate secants.

This adds a published crack-coordinate source to the independent repository.
It does not fit a fatigue law, train the native predictor or identify material
growth constants. The [protocol](../../../../successors/reported-crack-growth-v1/protocol.json)
and [definitions](../../../../successors/reported-crack-growth-v1/reference.md)
were frozen before the complete derived intake, after source exposure and
manual transcription. There is no untouched empirical holdout.

## Source, transcription and missingness

The retained [NASA report](../../../../successors/reported-crack-growth-v1/source/NASA-TN-D-8224.pdf)
and [source review](../../../../successors/reported-crack-growth-v1/source-review.json)
locate Table I on PDF pages 20-21, printed pages 18-19. One exact direct GET
retained 1,403,587 bytes with HTTP 200/curl 0, without redirects, retries or
substitutes. The source SHA-256 is
`853f74c49f638639acf663774e0cb933308c535d4a153e3e27538895edbd75ee`.
Acquisition, selected headers, PDF metadata and the incomplete text-layer view
remain bound in the [acquisition record](../../../../successors/reported-crack-growth-v1/source/acquisition.json).

The study concerns notched 2024-T3 sheet and reports maximum nominal net-section
stress and minimum/maximum stress ratio R. Its surface coordinate c starts at
the hole edge. It is not crack depth or a current propeller crack geometry.
No 2024-T3 to 6061 material equivalence, actual blade application, per-row
frequency/environment or specimen serial mapping is established.

Both complete table pages and all four footnotes were visually inspected from
Poppler renders. The [normalized table](../../../../successors/reported-crack-growth-v1/table-I.csv)
removes thousands separators, normalizes leading zeros/scientific notation and
expands spanning R/stress cells. Flags and inequality signs remain separate.
These are normalized factual entries, not original PDF glyphs or precision
claims. The text layer omits rows and corrupts symbols, so it is not treated
as a complete automatic extraction.

A second cycle/type entry was checked against the renders by the same assessor.
The arithmetic audit compares all 258 cycle/life tokens against that entry.
This is a second pass, without independent human source validation. A retained
hash establishes byte integrity; it cannot prove that a transcription is free
of semantic errors. Row locators identify source positions, not authenticated
physical serials or independent population samples.

| Source situation | Retained interpretation |
|---|---|
| Nf >10,000,000, one row | Life lower bound; no observed fracture or exact authenticated test-stop count |
| Footnote b, four reach slots | Reported fracture before that length; no reach assigned at Nf |
| Footnote d, three reach slots | Equipment data loss; no invented reach or failure |
| Unreported, five reach slots | Unknown observation, without a zero or negative outcome |
| Footnotes a/c | Interaction/altered corner-growth annotations retained |

The five unreported reaches belong to the life-lower-bound row. The equipment
loss affects three later lengths in a different row whose failure life and
first two reach cycles are reported. These two situations cannot be merged as
one generic censored crack history. The [typed records](reported-crack-records.csv)
and [reach slots](reported-crack-thresholds.csv) preserve every case.

## Retrospective fractions and surface-coordinate secants

The source contains 22 corner rows without an a flag, nine corner rows with
an a flag, eleven surface-first rows and one unreported mechanism. Ten rows
carry a surface-interaction a flag, including one surface-first row. These
mechanisms use post-test or later source observations; they are not authorized
early prediction features or a prospective cohort selection rule.

The 0.1 mm coordinate is the source's initiation convention for corner cracks.
Surface-first cracks were initially hidden: reaching 0.1 mm on the sheet surface
does not identify their physical initiation time. Only the 31 reported corner
rows enter the following retrospective initiation-fraction descriptor.

| R | All source rows | Corner fraction rows | Printed Nc(0.1mm)/Nf range %, outward | Corner rows at or above 90% |
|---|---|---|---|---|
| 1/2 | 10 | 6 | 76.602282–99.096218 | 1 |
| 0 | 12 | 7 | 67.849223–98.995188 | 2 |
| -1/2 | 12 | 10 | 36.585365–94.864106 | 3 |
| -1 | 9 | 8 | 31.948881–94.426690 | 1 |

These ranges pool different reported stresses and include the nine interacting
corner rows. They are not a controlled effect of R, a population confidence
interval or a comparison with the report's grouped/approximate summaries.
Seven of 31 meet the exact printed-coordinate 90% comparison; that fraction
is not a forecast-coverage estimate. The [ratio table](reported-crack-ratios.csv)
retains exact numerators/denominators. Nf is used only as a retrospective outcome,
never as an early feature or a normalization supplied to the native predictor.

For two adjacent observed lengths, the derived secant is Delta c/Delta N in
mm/cycle. There are 161 computed, four fracture-before-reach, three lost-data
and four unreported interval slots. All appear in the
[secant table](reported-crack-secants.csv). A secant average of surface distance
does not identify instantaneous depth growth, stress intensity or a Paris
coefficient. No interpolation fills a missing reach and no crack continues
beyond a reported fracture in these calculations.

## Checks and next evidence

Separate token/row reconstruction and integer/rational accounting reproduce
602 normalized source-column cells, all 215 reaches, 172 intervals and 31
corner fractions. This arithmetic audit imports no primary model/study code;
the visual source assessment remains shared. Four byte-exact study/audit phase
replays pass in Python 3.11 and 3.12. Sixteen exposed missingness/accounting
controls pass per runtime; twelve complete-report corruptions are refused.
Nine FND artifacts and one dataset manifest bind 43 locators, with 30 structured
tamper refusals. Their unit declarations preserve mm, MPa and cycle boundaries.

All thirteen native checks pass, including 17 unit tests per runtime, original
pilot/main exact replay on pinned Python 3.12, policy/analysis/export checks,
15 FND envelopes and 100,467 independently accounted Decimal intervals. The
historical strict native Python 3.11 replay failure and earlier negative
forecast, coverage, coupon and sequence results remain unchanged. New successor
portability does not waive that old failure. See the
[verification receipt](reported-crack-verification.json).

Next, independently verify source transcription, specimen identities, metrology
and acquisition histories, then define prospective observable prefixes before
testing a growth model on genuinely separated outcomes. Source mechanism tags,
future reach times and full failure life must remain unavailable at prediction
cutoffs unless independently justified. Material-specific growth, geometry,
environment, variable-amplitude/closure and uncertainty evidence remain open.
There is no component life, inspection interval, hardware or operating authority.
Storage Guard still gates source-tree copies and fresh installation. No dependency,
publication or recovered-laptop merge occurred; the global goal remains active.
