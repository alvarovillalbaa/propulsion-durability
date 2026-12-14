# Whole-history surface timing discrepancy

The [successor protocol](../../../../successors/whole-history-fit-v1.0.1/protocol.json)
and [derivation](../../../../successors/whole-history-fit-v1.0.1/reference.md)
enclose the minimum uniform cycle-coordinate adjustment for the same five-event
constant surface-power timing family. This is retrospective reuse of already
exposed NASA TN D-8224 Table I histories, not prediction or new confirmation.

All **43 source rows remain**. The **38 complete histories require a positive
adjustment** to fit this family; all 38 infimum brackets have numerical gaps
below one cycle, with the largest gap below 0.962301 cycle. The five incomplete
histories abstain. No source field, missing outcome or final life is imputed.

| Reported history | Adjustment lower, cycles | Adjustment upper, cycles | Fraction of reported end-to-end span, lower | Fraction, upper |
| --- | ---: | ---: | ---: | ---: |
| p21 row14, smallest adjustment | 1.468750 | 1.505818 | 0.000524 | 0.000538 |
| p21 row20, largest adjustment | 4406.125000 | 4407.019482 | 0.035108 | 0.035116 |
| p21 row6, largest relative adjustment | 873.109375 | 873.807072 | 0.053238 | 0.053281 |

Printed bounds round outward. Relative adjustments divide by the reported
0.1-to-2.5 mm cycle span, never final failure life. Exact rational bounds for
every row are in the [43-row case table](whole-history-repair-cases.csv).
The [215-event table](whole-history-repair-events.csv) preserves 203 reported
values, four fracture-before-reach markers, three measurement losses and five
unreported fields. Forty-two reported final lives and one lower-bound status
remain distinct; none of their numeric values enters fitting.

The [first study](../../../../successors/whole-history-fit-v1.0.1/results/study.json)
has 38 finite-shape upper witnesses. The
[separate audit](../../../../successors/whole-history-fit-v1.0.1/results/audit.json)
checks all 190 predicted event intervals and 38 complete parameter covers,
containing 802 exact linear infeasibility duals. Every cover excludes all finite
parameters at its lower budget. No oracle call is unresolved. The
[compressed lower proofs](../../../../successors/whole-history-fit-v1.0.1/results/lower-proofs.json.gz)
and [cover table](whole-history-repair-exclusions.csv.gz) retain every leaf.

The original frozen version failed at exact-rational serialization after
exceeding Python's 4,300-digit integer conversion limit. Its
[failure](../../../../successors/whole-history-fit-v1/results/first-failure-primary-capture.json)
and [execution receipt](whole-history-first.json) remain. The explicit
[deviation](../../../../successors/whole-history-fit-v1.0.1/deviation.md) uses
1/64-cycle trial-budget quantization to bound denominator growth. The family,
one-cycle stopping gap, source cohort and interpreter guard are unchanged.
No failed result was overwritten or reclassified as a successful replication.

Thirty-one source-free controls pass on Python 3.11 and 3.12, followed by four
exact successor phase replays and four parent phase replays. Twelve complete
report/proof forgeries and 18 tampered FND bindings are rejected; six derived
artifact envelopes are validated without claiming a new dataset. Analysis
tables replay exactly on both runtimes. Python 3.11 lacks jsonschema, so FND
validation uses the existing Python 3.12 environment without installation;
the [runtime refusal](whole-history-repair-fnd-runtime-refusal.json) remains.

The current native checks retain 17 unit controls per runtime, pilot/main and
policy-v2 replay, 100,467 independent Decimal accounting intervals, source
handoff checks and earlier blade-cycle/NIST analysis. Native strict replay
still pins Python 3.12; its old Python 3.11 failure is not weakened. The
[owner receipt](whole-history-repair-verification.json) and
[workspace receipt](../../../../../docs/results/2026/11-20/whole-history-repair-verification.json)
bind current checks and preservation of the prior portfolio.

A positive bound excludes exact compatibility with serialized integer centers
under this family. Publisher rounding intervals, metrology and physical error
are unauthenticated, so this is not a rejection of a physical crack-growth law.
The audit shares source transcription, written theory and Decimal primitives;
no independent source assessor or formal proof is claimed. It identifies no
material coefficient, Paris exponent, uncertainty coverage, native predictor,
blade damage, lifetime or inspection limit. Source export/fresh installation
remain storage-gated. No hardware, publication, operating authority or recovered
laptop-data merge occurred. Next: authenticate specimen history, crack geometry,
load/environment and measurement uncertainty before a physical family test.
