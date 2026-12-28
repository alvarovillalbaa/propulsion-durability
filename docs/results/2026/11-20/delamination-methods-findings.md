# Delamination methods: loads agree, exact nominal timing does not

Last updated: 2026-11-20

The [versioned review](../../../../successors/delamination-methods-v1/README.md)
adds selected public author-preprint methods to the two existing glass/epoxy
records. All 16,777 rows, 100,662 numeric cells and 46 observed blocks remain.
The 26-block plan is retained for each record, including six absent DEM02 slots.
Earlier source reviews and scientific outcomes are unchanged.

The [method transcription](../../../../successors/delamination-methods-v1/methods.json)
records section/table locators. The [public author preprint](https://www.researchgate.net/publication/369075852_A_crack_growth_rate_model_with_load_history_effects_for_mode_I_fatigue-driven_delamination_under_multi-level_block_loading)
reports moment ratio R=0.2, nominal 10-cycle imaging, width-average resolution
0.05 mm and DEM02 stopping after a fixture-wire failure. Its toughness is printed
as 1359 J/m² and 1.36 kJ/m² at different precisions. Both representations remain;
neither is treated as an uncertainty endpoint. Nominal geometry is transcribed,
while physical serial, absolute coordinate origin and calibration stay open.

Every source loading value agrees exactly with its rounded tabulated target.
The squared moment relation gives nominal Gmin/Gmax=0.04, distinct from R=0.2.
The [52 block cards](delamination-methods-blocks.csv) retain both nominal energy
conversions, planned duration, observed support and absent slots. These cards
do not supply actual load traces or operating commands.

Under the declared consecutive (start,end] nominal schedule, both records require
an integer cycle offset d>=20 and d<=9 simultaneously. This is an incompatibility
of the exact nominal schedule convention, not a diagnosed physical clock error.

| Record | Rows | Observed / planned blocks | Rows outside nominal block | Missing nominal grid points | Whole monotone allowance |
| --- | ---: | ---: | ---: | ---: | ---: |
| T11 DEM01 | 9,424 | 26 / 26 | 20 | 1,611 | 0.06305 mm |
| T12 DEM02 | 7,353 | 20 / 26 | 11 | 3,673 | 0.06030 mm |

Sharp clock-conflict witnesses are T11 block 9 at N=55,720 and T12 block 18 at
N=83,520 for the lower bound; both records have block 2 at N=20,010 for the
upper bound. See the [record cards](delamination-methods-records.csv),
[31 outside rows](delamination-methods-outside.csv) and
[44 transition gaps](delamination-methods-transitions.csv). All observations
lie on the nominal 10-cycle grid. The 5,284 absent nominal grid points include
initial unsupported ranges and six later absent blocks; they do not establish
camera acquisition failures. No source cycles or block labels are corrected.

Across [48 scopes](delamination-methods-scopes.csv), 126 of 144 authored
0.025/0.05/0.1 mm allowance screens permit a nondecreasing latent path and 18
do not. Both whole records fail the first two allowances and permit 0.1 mm.
The [complete report](../../../../successors/delamination-methods-v1/results/study.json)
carries all 33,554 path coordinates. Resolution alone does not justify any of
these error budgets. No physical healing, sensor fault or material law is inferred.

Sixteen analytic controls per runtime, separate all-cell parsing/clock boxes/
suffix minima/path recovery, four exact phase replays on Python 3.11/3.12,
12 complete-report corruption refusals, three derived FND envelopes with nine
tamper refusals and all 177 CSV rows / 2,085 cells pass. Thirteen owner-required
checks also pass, preserving native negatives and the historical strict Python
3.11 replay failure. Root checks and preservation are in the
[owner receipt](delamination-methods-verification.json) and
[workspace receipt](../../../../../docs/results/2026/11-20/delamination-methods-verification.json).

One assessor read selected preprint text. No local article body was authenticated;
publisher-version comparison, independent source review and raw-image audit
remain pending. The reported wire stop creates no specimen-failure or RUL label.
Next evidence is synchronized image/load/event provenance and calibrated error,
before fitting a physical load-history law or admitting a predictor. No hardware,
publication, new measurement or recovered-laptop merge occurred. Storage Guard
still prevents installation and a fresh source export.
