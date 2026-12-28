# A planned cycle histogram can omit first-fracture information

In this dimensionless crack-growth benchmark, eight of 84 matched-histogram
groups change whether first fracture occurs before the planned end when the
same three blocks are permuted. Three groups also change the untruncated
endpoint because of threshold activation. All 504 cases remain, including
338 event-free-by-end results, 144 entry events and 22 during-block events.
These are model events, not observed material failures or dimensional life.

The [inputs](../../../../successors/crack-sequence-v1/inputs.json),
[registered protocol](../../../../successors/crack-sequence-v1/protocol.json),
[derivation and sorting argument](../../../../successors/crack-sequence-v1/reference.md),
[first study](../../../../successors/crack-sequence-v1/results/study.json) and
[independent audit](../../../../successors/crack-sequence-v1/results/audit.json)
own the scientific evidence. The [analysis](crack-sequence-analysis.json) and
[verification receipt](crack-sequence-verification.json) bind all tables and
preserved sources. This local freeze precedes the new matrix, not external
preregistration or a new empirical holdout.

## What is modeled and what remains null

The authored model uses normalized crack size x=a/a_ref, exposure
tau=C*Kc²*N/a_ref and reference-crack maximum intensity u. At fixed stress
ratio R, q=(1-R)*u and the selected m=2 growth rate is q²*x above the hard
threshold q²*x>=eta², zero below. First fracture occurs at u²*x>=1, including
the entry to a higher-load block. The sharp threshold and barrier are idealized
mechanisms, not a calibrated fatigue law or physical near-fracture extrapolation.

All six permutations share the same **planned** load/duration histogram within
each group. Attained exposure stops at first fracture; 198 subsequent block
rows are explicitly `UNEXECUTED`, with null states and durations. Event-free
by planned end is not assigned a failure label. Untruncated growth remains a
separate counterfactual composition diagnostic whenever fracture has occurred.

No material C, Kc, a_ref, geometry, dimensional cycles-per-tau, qualified fatigue
curve, physical damage or remaining life is supplied. Prior 6061 coupon/lifetime
values and AE03 nominal cycles are not fitted to this law. Cycle-reduction
output order is not repurposed as chronological loading. Native proxy estimators,
censored units and their negative conclusions remain separate.

## Complete matrix

Each row below contains seven initial sizes crossed with all six block orders:
42 cases. The three u levels are 1/4, 1/2 and 3/4. Equal exposures give one
normalized unit per block. The matched-dose card gives durations 4, 1 and 4/9,
so the ungated growth doses of its three blocks are equal at fixed R.

| eta | R | Exposure card | No event by end | Entry event | Growth event | Groups with endpoint order effect | Groups with event-presence order effect |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | equal | 24 | 12 | 6 | 0 | 2 |
| 0 | 0 | matched_dose | 28 | 12 | 2 | 0 | 1 |
| 0 | 1/2 | equal | 30 | 12 | 0 | 0 | 0 |
| 0 | 1/2 | matched_dose | 30 | 12 | 0 | 0 | 0 |
| 1/8 | 0 | equal | 24 | 12 | 6 | 0 | 2 |
| 1/8 | 0 | matched_dose | 28 | 12 | 2 | 0 | 1 |
| 1/8 | 1/2 | equal | 30 | 12 | 0 | 0 | 0 |
| 1/8 | 1/2 | matched_dose | 30 | 12 | 0 | 0 | 0 |
| 1/4 | 0 | equal | 26 | 12 | 4 | 2 | 1 |
| 1/4 | 0 | matched_dose | 28 | 12 | 2 | 1 | 1 |
| 1/4 | 1/2 | equal | 30 | 12 | 0 | 0 | 0 |
| 1/4 | 1/2 | matched_dose | 30 | 12 | 0 | 0 | 0 |

Without a threshold, all 168 untruncated endpoints in 28 groups match the
analytic composition x0*exp(sum(q²*d)); histogram-preserving permutations
commute. This is a contrary control: an ungated separable law does not acquire
physical overload memory merely because loads are rearranged.

With the hard threshold, descending u maximizes and ascending u minimizes
untruncated growth under the stated model. The adjacent-swap derivation is
written before the matrix; 504 exact active-dose comparisons and an independent
endpoint reconstruction check every registered permutation. Identical active
doses prove equal endpoints; distinct rational doses prove different endpoints.
This mathematical ordering does not rank first-fracture times or qualify a
most-dangerous physical service history. Closure and overload retardation
are absent and can change physical sequence effects.

The [504-case table](crack-sequence-cases.csv),
[1,512 attained-block rows](crack-sequence-attained-blocks.csv),
[84 groups](crack-sequence-groups.csv) and
[12-row summary](crack-sequence-summary.csv) retain all denominators and outcomes.

## Two worked mechanisms

For x0=1, eta=0, R=0 and equal block durations, ascending `LMH` and descending
`HML` have identical untruncated active dose 7/8 and endpoint enclosed by
[2.398875, 2.398876]. Yet `LMH` first reaches the high-load barrier during H,
at normalized exposure [2.467314, 2.467315], with crack size 16/9.
`HML` completes the planned exposure 3 without an event: its high block ends
below its own barrier before later lower-load growth. Its final crack would
already exceed the high-load entry barrier if that load were reapplied.
The single-pass result is therefore not indefinite survival or an approved
repeatable operating cycle.

For x0=1/2, eta=1/4, R=0 and equal durations, both orders finish without an
event. `LMH` has active dose 13/16 and endpoint [1.126767, 1.126768]. `HML`
activates the low block after earlier growth, giving dose 7/8 and endpoint
[1.199437, 1.199438]. This isolates threshold-induced growth ordering from
the previous first-passage effect. Displayed bounds are rounded outward;
the exact dyadic/rational records remain in the study.

## Verification and source limits

The primary uses exact rational Taylor/atanh tails and outward 96-bit dyadic
rounding. A separate Decimal110 implementation imports no primary growth or
interval modules. It reconstructs all 1,512 untruncated blocks, 1,314 executed
attained blocks, 198 unexecuted blocks, all 166 first events and 8,978 dyadic
enclosure pairs. It checks every histogram, all threshold/entry/growth branches,
28 zero-threshold groups and 504 sorting predicates. The written law and
authored inputs are shared; this is not a formal proof assistant or material
validation. Numerical gates are unchanged after capture.

Twenty-seven exposed controls pass in each existing Python 3.11/3.12 runtime.
Four byte-exact primary/audit replays pass. Twelve complete-report numerical
forgeries and 18 FND envelope mutations are refused; six new artifact envelopes
pass structural/raw-integrity checks. FND does not validate crack physics.

Native checks pass: 17 units in each runtime; Python 3.12 pilot/main replay,
policy v2, both analyses, export readback, full verifier, 15 original FND
envelopes, the closed-cycle consumer and the NIST descriptive analysis.
The original strict Python 3.11 stored-energy replay failure remains historical;
new successor replay does not relabel that native failure as passed. Original
hybrid/coverage/policy negatives, missing coupons, NIST source-byte limitations
and all source-stress ambiguities remain intact.

External method context was limited to normalized primary-publisher search
excerpts; full handbook opens timed out or were inaccessible. The
[source review](../../../../successors/crack-sequence-v1/source-review.json)
records that boundary. No empirical crack campaign, published material
coefficient or handbook implementation was acquired or reproduced.

Storage Guard reports 12.2 GiB free against 34 GiB required at start. Existing
stdlib runtimes and bounded in-place evidence were used. Source export and
fresh installation remain unexecuted; no new environment, archive or source-tree
copy was made. Recovered laptop data remains uninspected and unmerged.

Next evidence needs are identified crack geometry and growth/threshold/toughness
measurements under the relevant R, environment and load history, followed by
independent variable-amplitude/closure checks. Neither cycle histograms nor
these authored coefficients provide dimensional fatigue, inspection or
replacement limits. Physical damage, remaining life and operating authority
remain absent.
