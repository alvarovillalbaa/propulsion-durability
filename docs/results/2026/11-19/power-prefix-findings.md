# An additional surface-growth exponent worsens the matched comparison

The three-event power candidate underperforms the fixed logarithmic baseline
at the same reported 0.5 mm cutoff: it meets the authored 10% remaining-cycle
error diagnostic in 26 of 78 observed targets, versus 31 for logarithmic timing.
Mean remaining-cycle absolute relative error is [104.604991, 104.604992]% versus
[32.796710, 32.796711]%. Adding a shape parameter is not supported as an
improvement in this exposed-table comparison. No exponent clipping, row removal
or model repair followed outcome inspection.

The [frozen successor](../../../../successors/surface-power-prefix-v1/README.md)
retains all 43 rows, three arms and two future targets: 258 slots. Forty-one
rows supply all three prefix events, yielding 246 numerical predictions:
234 observed targets and 12 fracture-before-reach cases. The other 12 slots
abstain for missing prefixes. The life-lower-bound row lacks all prefix events;
the equipment-loss row lacks its 0.5 mm event. Missing prefix takes scoring
precedence, while original lost/unreported future statuses remain in the table.
Loss is never converted into failure or an imputed target.

## Common information and complete outcomes

All arms receive only reported surface-coordinate events at 0.1, 0.2 and 0.5 mm,
their cycle counts, units and schema. The common cutoff is the third event.
Fixed linear/logarithmic baselines use the final 0.2–0.5 mm interval; the
candidate uses the first interval to fit an exponent in `dc/dN=A*c^p`.
Targets are fixed at 1 and 2.5 mm. Identity, stress, R, mechanism, source B fit,
penetration, failure life and later reaches never enter prediction.

The [feature table](power-prefix-features.csv) preserves all anonymous inputs,
missing causes and numerical exponent bounds. These are surface-shape fits,
not material Paris exponents, identified stress-intensity laws or crack-depth
parameters. A mathematical unbounded-coordinate time is not fracture life.
The source's one-assessor transcription, specimen mapping, metrology and
physical acquisition chronology remain unverified. Software isolation does not
establish that the events were available to an actual online system. All source
outcomes were already exposed; there is no untouched holdout or prospective
selection claim.

Each arm has 86 slots: 78 observed, four fracture-before-reach and four
missing-prefix abstentions. Brackets below round outward to six decimal places
and enclose numerical arithmetic only, not physical uncertainty or confidence.

| Arm | Scorable targets | Remaining-time ≤10% | Total-cycle ≤10% | Total pass, remaining fail | Mean remaining-time error % | Mean total-cycle error % |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| last_interval_linear | 78 | 3 | 44 | 41 | [215.431673, 215.431674] | [21.426080, 21.426081] |
| last_interval_log | 78 | 31 | 74 | 43 | [32.796710, 32.796711] | [2.884196, 2.884197] |
| three_event_power | 78 | 26 | 68 | 42 | [104.604991, 104.604992] | [12.289296, 12.289297] |

There are no unresolved pairwise arithmetic orderings. Mean differences below
are candidate-minus-baseline error in percentage points, not percentage
relative improvements. Repeated targets share source rows; these are descriptive
equal-target means without IID population confidence or prediction coverage.

| Matched baseline | Scheduled pairs | Observed pairs | Candidate smaller | Baseline smaller | Mean error difference, percentage points |
| --- | ---: | ---: | ---: | ---: | --- |
| last_interval_linear | 86 | 78 | 62 | 16 | [-110.826682, -110.826681] |
| last_interval_log | 86 | 78 | 26 | 52 | [71.808281, 71.808282] |

The older two-event study has a 0.2 mm cutoff, different targets and a different
denominator. Its 59/119 logarithmic diagnostic is not a matched comparator
for 31/78 here. Both studies retain their own inputs and outcomes unchanged.

All 12 fracture-before-reach slots remain unscored counterfactual continuations.
Both fixed baselines place their four hypothetical reaches after fracture.
The candidate has three after-fracture continuations and one prediction before
reported fracture despite the target not being reached. That conflict is
retained; it is neither a correct fracture prediction nor an imputed observation.
The [case table](power-prefix-cases.csv) preserves every forecast and status.

## Mathematical and implementation evidence

Writing `s=1-p` makes the ratio of prefix increments
`H(s)=(5^s-2^s)/(2^s-1)`, with its logarithmic limit at zero. The derivative
of log H is the difference of weighted mean log coordinates on ordered
intervals (2,5) and (1,2), so H increases strictly from zero to infinity.
Every positive ratio has one mathematical root. The future integral ratio is
also monotone, giving outward timing bounds from root endpoints. The
[derivation](../../../../successors/surface-power-prefix-v1/reference.md)
records the assumptions and applicability limits.

Primary directed Decimal100 arithmetic enlarges correctly rounded ln/exp
endpoints and uses exact integer powers. The official
[Python Decimal reference](https://docs.python.org/3.11/library/decimal.html)
documents these semantics; noninteger Decimal power is avoided because its C
implementation has a weaker rounding guarantee. Root width ≤2^-90 and
prediction width ≤1e-18 cycles are arithmetic gates, not physical error bounds.

The separate audit checks all 41 roots, 82 linear, 82 logarithmic and 82 power
predictions from raw CSV tokens, exact identities and Decimal160 integrals.
All 234 observed scores are rebuilt through the immutable earlier independent
score function. The audit imports no new model, numeric or study code.
Both paths share Decimal transcendental primitives, provenance and equations;
inherited audit scoring is explicitly reused. There is no independent
arithmetic-library or formal-proof verification claim.

Eight future-metadata mutations per source row preserve 2,064 output slots:
344 mutations, 1,968 numerical comparisons and 96 abstentions. The 0.5 mm event
is now an input and is not mutated as future data. The independent audit checks
the inventory without reexecuting these primary mutations. Strict input
controls reject future features and altered units/coordinates.

Twenty authored controls pass per runtime. Four exact phase replays pass on
Python 3.11.16 and 3.12.14. Twelve whole-report corruptions are refused; five
derived FND artifacts refuse 15 structured hash/producer/unit changes. Identity
validation does not authenticate scientific validity. All 13 native checks
pass: 17 native tests per runtime, pinned Python 3.12 pilot/main replay,
15 native envelopes and 100,467 Decimal balance intervals. The historical
strict native Python 3.11 replay failure remains unchanged.

Four CSVs retain [features](power-prefix-features.csv),
[cases](power-prefix-cases.csv), [metrics](power-prefix-metrics.csv) and
[matched pairs](power-prefix-pairs.csv): 476 rows. The
[analysis](power-prefix-analysis.json) and [verification receipt](power-prefix-verification.json)
bind exact values, outward displays, runtime observations and preservation.

## Evidence still needed

The [NASA fracture-mechanics guideline](https://extapps.ksc.nasa.gov/reliability/Documents/Preferred_Practices/2304.pdf)
distinguishes crack geometry and stress range in a Paris-law formulation;
only its first two pages and geometry passage were inspected as context here.
No physical coefficient or lifetime rule is transferred.

Independent source/transcription review, matched specimens, observable history,
measurement uncertainty and separated prospective evaluation remain necessary
before physical prognosis. This negative result does not identify its physical
cause or justify selecting a new exponent range after inspection. No native
predictor training, material law, component life, inspection limit, hardware
or operating authority follows. Earlier sources, failures and outcomes remain
unchanged. No source acquisition/copy, environment, dependency, publication or
recovered-laptop merge occurred. Export and fresh installation remain
storage-gated; the full research goal remains active.
