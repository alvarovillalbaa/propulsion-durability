# Published 6061 criterion crossing is formulation-sensitive

The same eighteen rounded coupon coordinates fall on different sides of the
source's 34 ksi / 240,000 cycle comparison under declared descriptive fitting
choices. This limits any claim that a pooled central curve establishes a robust
material threshold. It does not establish failure of an actual cryotank or blade.

The [protocol](../../../../successors/coupon-criterion-audit-v1/protocol.json),
[first result](../../../../successors/coupon-criterion-audit-v1/results/study.json),
[independent check](../../../../successors/coupon-criterion-audit-v1/results/independent.json)
and [verification](coupon-criterion-audit-v1-verification.json) retain this
exploratory successor. The original coupon study and synthetic prognostics are
unchanged. Source rows and earlier fitted outcomes were known before choosing
this audit; it is not independent confirmation or a prospective material test.

## Full-table comparison

Every fit uses x=ln(N/100000), y=ln(reported stress/1 ksi), with equal weight per
retained row. Shared slopes include separate orientation intercepts. Separate
slopes fit each orientation independently. The reverse-response model fits x
on y and then solves for the central y coordinate at the requested x; it is not
the algebraic inverse of the forward OLS fit or a conditional mean life model.

| Declared formulation | Reported ksi at 240,000 cycles | Central crossing cycles at 34 reported ksi | Coordinate relative to 34 |
|---|---:|---:|---|
| Pooled, log-stress response | 34.566 | 270,671 | Above |
| Pooled, log-cycles response inverted for stress | 33.779 | 230,584 | Below |
| Shared slope, axial | 36.215 | 385,243 | Above |
| Shared slope, circumferential | 32.865 | 186,063 | Below |
| Separate slope, axial | 36.739 | 458,977 | Above |
| Separate slope, circumferential | 32.275 | 172,690 | Below |

These are rounded displays of our arithmetic, not measurement precision or
recovered NASA coefficients. All target coordinates and central crossings lie
inside the retained orientation's coordinate ranges in this particular audit;
that support check does not establish interpolation accuracy or physical validity.
The full-table coefficients agree with the frozen parent regressions to a
maximum absolute difference of 1e-59. This is reuse of the same evidence.

## One-row influence

Eighteen deletions each retain seventeen rows and refit every formulation.
For an orientation-only fit, deleting a row from the other orientation leaves
its own fit unchanged. These are overlapping influence diagnostics, not eighteen
independent experiments, test sets or statistical replicates.

| Formulation | LOO reported-stress range at 240,000 cycles (ksi) | Deletions at or above 34 / 18 |
|---|---:|---:|
| Pooled, log-stress response | 33.826–35.133 | 17 |
| Pooled, log-cycles response inverted | 32.878–34.519 | 3 |
| Shared slope, axial | 35.549–36.958 | 18 |
| Shared slope, circumferential | 32.563–33.621 | 0 |
| Separate slope, axial | 36.345–37.697 | 18 |
| Separate slope, circumferential | 31.443–33.076 | 0 |

Removing `table2-p22-axial-04`, the reported 29.4 ksi / 1.8E6 cycle row,
moves the pooled log-stress result from 34.566 to 33.826 ksi. The row is retained
in the full result; this observation supplies no reason to exclude it. No
missing-coupon values are imputed, and these ranges do not bound the two unknown
outcomes, measurement rounding, campaign selection or population variability.

## Source reconciliation and evidence boundary

The [retained canonical NASA PDF](../../../references/sources/NASA-TP-20260001601.pdf)
matches the previously recorded SHA256. A current visual read of five relevant
pages confirms the eighteen ordered tuples, the 10+10 versus 10+8 discrepancy
and the absence of stars on the 6061 rows. Section 2.3/Table 1 explicitly declare
a mean-stress context, while Table 2/Figure 8 retain generic stress labels.
That declaration is preserved; machine load extrema and a row-specific
conversion remain unavailable. The report names the Basquin form but supplies
no numerical coefficients or regression objective/direction. Figure 8 displays
no numerical R-squared. Its wrought-series Goodman description is not a
conversion authorized for these flow-formed rows. See the
[source audit](../../../../successors/coupon-criterion-audit-v1/source-audit.md)
for exact printed and PDF page locators.

The report's cryotank candidacy comparison is an assumed stress/cycle target,
not a qualified allowable or a survival probability. This audit does not fit an
uncensored failure distribution, establish a material orientation effect or
transfer a curve to the closed blade-cycle consumer. Two absent outcomes,
mechanical stress verification, lot/process/finish/temperature matching,
population uncertainty, qualified fatigue curve, physical Miner damage,
component life and operating authority remain open.

## Verification

Twelve authored controls passed on Python 3.12.14 and 3.11.16 before the first
criterion capture. All 114 curve evaluations pass a separate Decimal80 raw
normal-equation check against Decimal60 centered arithmetic: 684 numerical,
114 threshold and 342 support comparisons; maximum numerical difference
5.509e-53, below the frozen 1e-45 tolerance. Both result files replay with exact
bytes on both interpreters. FND validates one derived-artifact envelope and
rejects three payload-integrity probes; this validates no fatigue semantics.

The required native checks also pass: 17 units, pilot/main and corrected policy
replay, analysis checks, 100,467 independent accounting intervals, and 15 FND
envelopes plus three native tamper refusals. The original failed hybrid target,
coverage result and historical strict 3.11 replay failure remain preserved.
An initial artifact-validation adapter used the host Python without jsonschema
and failed on import after writing the envelope. The
[development event](coupon-criterion-development-events.json) records that
failure and the successful rerun on the existing compatible interpreter; no
scientific result or frozen implementation changed.
Storage Guard reported 14.3 GiB free against 34 GiB required. No copied gitless
export, installation or fresh-install proof was attempted. The canonical source
PDF is retained; temporary page renders/text are regenerable and their hashes
are recorded. No commits, branches, publication or infrastructure changes occur.
