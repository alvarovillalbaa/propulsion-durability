# How much fatigue-life ambiguity comes from rare optimal fits?

Ignoring zero-area coefficient sets leaves the original life
envelope unchanged for **all 300 Opole tests**. Some individual
anchor pairs occur only on boundaries, in 43 aluminum and 76
steel tests. In every case the positive-area fits already reach
both extremes of the prior envelope. All 23 training optima
have positive area in the axial and shear coefficient square.
[Workbook](https://data.mendeley.com/datasets/spcvbphfdn/2) ·
[Earlier all-optima envelopes](opole-optimal-intervals-findings.md)

The table gives the effect of retaining at least 95% of the
optimal coefficient area, with up to 2.5% removed in each
endpoint tail. Width is upper life divided by lower life.
A reduction factor above 1 means the new interval is narrower.

| Material | Previously finite failures | Narrower among those failures | Median reduction factor | Largest reduction factor | Newly finite failures |
|---|---:|---:|---:|---:|---:|
| 7075-T651 | 99 | 16 | 1.00 | 2.39 | 1 |
| S355 | 42 | 12 | 1.00 | 2.23 | 3 |

On the previously finite set, the narrower envelopes preserve
the same 81 aluminum and 41 steel failures inside the bounds.
The four newly finite envelopes contain their observed lives.
Two aluminum failures with previously one-sided bounds move
outside the trimmed envelope. The same two aluminum runouts
remain incompatible with their upper bounds. At the 99% area
setting, only six previously finite failure intervals narrow,
four in aluminum and two in steel. All prior life-containment
decisions are preserved at that setting.
[Exact results by specimen](../../../../successors/opole-optimal-area-v1/results/study.json)

The two-dimensional measure is uniform in the stated weighting
coordinates. The retained percentage describes the fraction
of coefficient area whose entire fitted life interval lies
inside the reported envelope. The specimens were held out by
loading programme, and the same archive supplies all scores.
Population coverage and transfer to new lots remain unverified.

The independent audit rebuilt 57,420 positive-area cells and
2,171 per-test anchor-pair masses from the workbook. All 300
tests, including 14 censored runouts, reproduced in a Gitless
stage with network access disabled. The native 17 tests,
pilot and main replay, policy replay, analysis, Decimal
accounting and FND-01 validation passed.
[Frozen method](../../../../successors/opole-optimal-area-v1/README.md) ·
[Verification](opole-optimal-area-verification.json)
