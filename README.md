# propulsion-durability

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Aerospace
<!-- project-family:end -->

Use the [source register](SOURCES.md) for new work. Run `python3 -B successors/source-layout-v2/study.py replay` to check the [version 2 study](successors/source-layout-v2/README.md). Before running historical commands below, [stage the published layout](docs/runbooks/frozen-replay.md). Commands that need Git use the pinned revision in the guide.

Last updated: 2026-12-04

With ±5 mm transverse shift and ±5% scale error per specimen,
the 50–100 mm strip requires at least 0.48779 mm of axial
mismatch. The two registration errors are fixed across loading.
[Findings](docs/results/2026/12-04/gfrp-front-transverse-scale-findings.md) ·
[Verification](docs/results/2026/12-04/gfrp-front-transverse-scale-verification.json)

With up to ±5 mm of time-stable transverse shift per GFRP specimen,
the 50–100 mm strip still requires 0.60974 mm of axial mismatch.
Explaining it needs at least 0.30487 mm of axial error per frame.
[Findings](docs/results/2026/12-04/gfrp-front-transverse-stability-findings.md) ·
[Verification](docs/results/2026/12-04/gfrp-front-transverse-stability-verification.json)

One unrestricted fixed axial distortion across both GFRP phases still
leaves 0.82955 mm of mismatch on the 50–100 mm strip. Explaining it by
bounded processed-frame errors needs at least ±0.41477 mm per frame.
[Findings](docs/results/2026/12-04/gfrp-front-stationary-bias-findings.md) ·
[Verification](docs/results/2026/12-04/gfrp-front-stationary-bias-verification.json)

One continuous, reversible clock attains the phase-endpoint residual
bound in both GFRP load phases. At 60 Nm on the 50–100 mm strip,
the minimum is 1.28408 mm and requires a reciprocal rate factor
of 1.02864184. The other three phase and strip comparisons attain
their minima at equal phase fractions.
[Findings](docs/results/2026/12-03/gfrp-front-coupling-findings.md) ·
[Verification](docs/results/2026/12-03/gfrp-front-coupling-verification.json)

At 60 Nm on the 50–100 mm strip, within-phase interpolation and
retiming leave 0.84678 mm of worst axial mismatch from DEM_03
to DEM_04 and 1.28408 mm in the reverse direction. Both optima
retain checkpoint order.
[Findings](docs/results/2026/12-03/gfrp-front-retiming-findings.md) ·
[Verification](docs/results/2026/12-03/gfrp-front-retiming-verification.json)

Across all eight paired GFRP checkpoints, one tilt for both phases
leaves 1.43309 mm of worst axial mismatch on the 50–100 mm strip.
One tilt per phase leaves 1.39983 mm, and a separate tilt per pair
leaves 1.31515 mm in the publisher's processed coordinates.
[Findings](docs/results/2026/12-03/gfrp-front-affine-history-findings.md) ·
[Verification](docs/results/2026/12-03/gfrp-front-affine-history-verification.json)

After centre alignment, the calibrated GFRP fronts cross for all
36 checker-map pairs, even with independent two-pixel raw boxes.
For affine agreement on the 21-point grid, independent offsets
of 0.75 pixels are insufficient and 1.288638 pixels suffice.
[Findings](docs/results/2026/12-03/gfrp-front-shape-findings.md) ·
[Verification](docs/results/2026/12-03/gfrp-front-affine-witness-verification.json)

After aligning six checker maps at 75 mm on each archived GFRP
front, the largest axial disagreement is 145.33–161.16 µm for
DEM_03 and 208.47–233.21 µm for DEM_04. Both maxima fall at the
100 mm sample under the registered image and nominal-width assumptions.
[Findings](docs/results/2026/12-03/gfrp-front-projection-findings.md) ·
[Verification](docs/results/2026/12-03/gfrp-front-projection-verification.json)

The nominal 150 mm plate width implies a checker pitch near
3 mm in the four decisive GFRP photos. This converts the
largest local axial residuals to 16.52–16.90 µm for DEM_03
and 31.66–32.75 µm for DEM_04.
[Findings](docs/results/2026/12-03/gfrp-width-scale-findings.md) ·
[Verification](docs/results/2026/12-03/gfrp-width-scale-verification.json)

In the original photos of the two decisive GFRP frames, the
largest paired projective axial residual on withheld checker
rows is 0.005524 square pitches for DEM_03 and 0.010711
for DEM_04. The checker scale and crack-front registration
remain separate metrology questions.
[Findings](docs/results/2026/12-03/gfrp-fiducial-transfer-findings.md) ·
[Verification](docs/results/2026/12-03/gfrp-fiducial-transfer-verification.json)

With one static quadratic correction, the GFRP repeats require
axial reading error strictly above an infimum of 0.29562 exported
pitch per image. A hypothetical half-pitch allowance admits
a strict fit through both load phases.
[Findings](docs/results/2026/12-03/gfrp-exported-grid-findings.md) ·
[Verification](docs/results/2026/12-03/gfrp-exported-grid-verification.json)

Within the ±4 mm bow range, a static quadratic GFRP registration needs
per-image axial translation strictly above an infimum of about
24.1664 µm. The affine edge-bow frontier extends from just above that
threshold to ±50 µm, and the lower certificate admits separate phase clocks.
[Findings](docs/results/2026/12-03/gfrp-autonomous-front-bow-threshold-findings.md) ·
[Verification](docs/results/2026/12-03/gfrp-autonomous-front-bow-threshold-verification.json) ·
[Previous frontier](docs/results/2026/12-03/gfrp-autonomous-front-bow-exact-findings.md)

Between GFRP load phases, the modeled relative edge-tilt change has an
open infimum of 0.385445 mm at zero translation and 0.249697 mm with
±25 µm of per-image translation. Two exact affine segments connect
the zero-translation case to the static-tilt threshold.
[Findings](docs/results/2026/12-03/gfrp-autonomous-front-tilt-drift-findings.md) ·
[Verification](docs/results/2026/12-03/gfrp-autonomous-front-tilt-drift-verification.json)

After one static relative tilt, the two GFRP load phases still require
axial translation per image above an open infimum of 0.071083 mm.
Separate tilts can fit each phase with zero translation. Two pairs of
fronts give the shared lower bound under independent phase clocks.
[Findings](docs/results/2026/12-03/gfrp-autonomous-front-tilt-findings.md) ·
[Verification](docs/results/2026/12-03/gfrp-autonomous-front-tilt-verification.json)

At the center reading, one position-dependent growth law per load phase
fits both GFRP repeats with zero correction. Across the 50–100 mm strip,
crossing fronts put the minimum correction halfwidths at open infima of
about 0.1300 and 0.4203 mm. Both bounds also hold with a relative clock-rate
factor between 0.5 and 2.
[Findings](docs/results/2026/12-03/gfrp-autonomous-front-findings.md) ·
[Verification](docs/results/2026/12-03/gfrp-autonomous-front-verification.json)

With both stress amplitudes and both mean stresses represented,
requiring life to reach the observed runouts raises the all-record
S355 fatigue-life factor from 2.999× to 8.994×. A 3× band then
requires omitting two steel failures. The 7075-T651 frontier is
identical across the three runout rules with this load order.
[Findings](docs/results/2026/12-03/opole-censoring-frontier-findings.md) ·
[Verification](docs/results/2026/12-03/opole-censoring-frontier-verification.json)

Across every possible pair of calibration programmes, two-sided
fatigue-life intervals both contain and exclude the observed life
for 63 failures in each material. Only 18 aluminum failures and
no steel failures have containing two-sided intervals in every assignment.
[Findings](docs/results/2026/12-03/opole-calibration-assignment-findings.md) ·
[Verification](docs/results/2026/12-03/opole-calibration-assignment-verification.json)

The 14 Opole runouts leave all calibrated lower fatigue-life
endpoints unchanged across the 23 programme holdouts. Fifteen
of 196 supported failures occur below the lower endpoint.
[Findings](docs/results/2026/12-03/opole-censored-lower-calibration-findings.md) ·
[Verification](docs/results/2026/12-03/opole-censored-lower-calibration-verification.json)

Separate lower and upper calibration factors narrow 98 of
105 comparable Opole fatigue-life intervals. The number of
observed lives inside the intervals falls from 93 to 77.
Admitting one-sided calibration failures adds one finite
interval and 88 evaluation failures with one-sided support.
[Findings](docs/results/2026/12-03/opole-directional-calibration-findings.md) ·
[Verification](docs/results/2026/12-03/opole-directional-calibration-verification.json)

Across complete Opole loading-programme holdouts, calibration
raises life containment from 68 to 93 on the same 105 failures.
The median upper-to-lower life ratio grows by factors of 3.45
for 7075-T651 and 7.02 for S355. Eight of 23 folds lack
calibration support.
[Findings](docs/results/2026/12-03/opole-programme-calibration-findings.md) ·
[Verification](docs/results/2026/12-03/opole-programme-calibration-verification.json)

The Opole life envelopes stay identical for all 300 tests when
zero-area coefficient sets are ignored. Retaining at least 95%
of optimal coefficient area narrows 16 of 99 previously finite
aluminum intervals and 12 of 42 steel intervals, with the
median width unchanged for both materials.
[Findings](docs/results/2026/12-03/opole-optimal-area-findings.md) ·
[Verification](docs/results/2026/12-03/opole-optimal-area-verification.json)

Across the 42 S355 failures with two-sided support at every
optimum, the enclosing interval contains 41 observed lives
versus 35 for the selected pair, with a median 5.52-fold
increase in multiplicative width. Fifteen of those tests
have no life inside every fitted interval.
[Findings](docs/results/2026/12-03/opole-optimal-intervals-findings.md) ·
[Verification](docs/results/2026/12-03/opole-optimal-intervals-verification.json)

Across equally good training fits, two-sided life bounds contain
25–103 withheld S355 failures, compared with 78 for the original
selected weights. The corresponding 7075-T651 range is 52–89.
Only 21 S355 and 44 aluminum lives are inside two-sided bounds
at every optimum.
[Findings](docs/results/2026/12-03/opole-optimal-weight-sensitivity-findings.md) ·
[Verification](docs/results/2026/12-03/opole-optimal-weight-sensitivity-verification.json)

Separate axial and shear mean-stress coefficients improve the training
fit in three of 23 loading-programme holdouts. The number of observed
lives inside the bounds stays the same on the failures bounded by
both models, within each material.
[Findings](docs/results/2026/12-03/opole-separate-mean-weights-findings.md) ·
[Verification](docs/results/2026/12-03/opole-separate-mean-weights-verification.json)

Transferring the mean-stress coefficient between 7075-T651 and
S355 worsens the training fit in all 23 programme holdouts. It
widens 84 of 94 shared intervals in aluminum, and reduces S355
coverage from 58 to 31 among 73 shared failures.
[Study](successors/opole-cross-material-weight-v1/README.md) ·
[Findings](docs/results/2026/12-03/opole-cross-material-weight-findings.md) ·
[Verification](docs/results/2026/12-03/opole-cross-material-weight-verification.json)

Weighting the two mean stresses within their respective load
coordinates gives two-sided bounds for 215 of 286 withheld
failures, up from 161 with amplitudes alone. On the 145 bounded
by both, life coverage is 105 versus 106 and the new interval
is narrower in multiplicative width on 126 tests.
[Study](successors/opole-mean-weight-transfer-v1/README.md) ·
[Findings](docs/results/2026/12-02/opole-mean-weight-transfer-findings.md) ·
[Verification](docs/results/2026/12-02/opole-mean-weight-transfer-verification.json)

Leaving out complete Opole loading programmes reduces two-sided
support from 161 to 21 recorded failures when both mean stresses
enter the order. On those same 21 tests, the fitted ranges contain
13 observed lives with amplitudes alone and 21 with the mean stresses.
[Study](successors/opole-censored-program-transfer-v1/README.md) ·
[Findings](docs/results/2026/12-02/opole-censored-program-transfer-findings.md) ·
[Verification](docs/results/2026/12-02/opole-censored-program-transfer-verification.json)

Across 155 archived 7075-T651 fatigue tests, representing both
mean stresses lowers the smallest attainable worst-case discrepancy
factor from 8.549 to 1.648. The analogous S355 factor falls from
7.179 to 2.999. The calculation retains all 14 recorded runouts.
[Findings](docs/results/2026/12-02/opole-multiaxial-order-findings.md) ·
[Verification](docs/results/2026/12-02/opole-multiaxial-order-verification.json)

Even with free per-frame quadratic corrections, the five DEM_02
images exclude a stationary correction through 0.0017822265625 mm⁻².
For pure temporal drift, the 0.005249939–0.016696360 mm⁻² per
1,000 cycles bracket includes a full-strip attaining correction
at the sufficient endpoint.
[Findings](docs/results/2026/12-02/gfrp-optical-drift-findings.md) ·
[Exclusion](docs/results/2026/12-02/gfrp-optical-drift-verification.json) ·
[Full-strip verification](docs/results/2026/12-02/gfrp-optical-drift-spline-verification.json)

Across every registered DEM_02 alignment, translated contrast
kernels exclude one stationary distortion through a cap of
0.001781368 mm⁻². At the independent-distortion reference cap,
the strengthened inequalities still require 1.095340746 mm
of total lateral shift span.
[Study](successors/gfrp-optical-shift-kernel-v1/README.md) ·
[Findings](docs/results/2026/12-02/gfrp-optical-shift-kernel-findings.md) ·
[Verification](docs/results/2026/12-02/gfrp-optical-shift-kernel-verification.json)

One stationary correction is excluded in nine cubic-spline trials
across three selected DEM_02 alignments and in two finer-grid trials.
A certificate independent of the spline grid requires at least
1.63280 mm⁻² of third-derivative capacity at the expanded alignment.
[Study](successors/gfrp-stationary-warp-v1/README.md) ·
[Findings](docs/results/2026/12-02/gfrp-stationary-warp-findings.md) ·
[Verification](docs/results/2026/12-02/gfrp-stationary-warp-verification.json)

One stationary distortion across all five DEM_02 frames is excluded
at nominal scale through a third-derivative cap of 0.0017578125 mm⁻².
At the prior independent-distortion witness cap the necessary
total lateral shift span is at least 1.095340 mm. Three equal-shift
pairs in the prior fit are incompatible with any shared distortion.
[Study](successors/gfrp-shared-optics-v1/README.md) ·
[Findings](docs/results/2026/12-02/gfrp-shared-optics-findings.md) ·
[Verification](docs/results/2026/12-02/gfrp-shared-optics-verification.json)

One smooth correction and one consistent reading function per
image fit all five DEM_02 frames at nominal scale. The common
third-derivative cap is bounded by 0.0005954346–0.010461342 mm⁻².
The strongest lower bound is still the first interval.
[Study](successors/gfrp-joint-smooth-registration-v1/README.md) ·
[Findings](docs/results/2026/12-02/gfrp-joint-smooth-registration-findings.md) ·
[Verification](docs/results/2026/12-02/gfrp-joint-smooth-registration-verification.json)

At nominal axial scale the first DEM_02 interval requires a per-image
third-derivative cap of at least 0.0005954346 mm⁻². An explicit
smooth correction fits under a cap of 0.008636510 mm⁻² with residual
width below 0.209839 mm. The lower bound also applies to five frames.
[Study](successors/gfrp-smooth-registration-v1/README.md) ·
[Findings](docs/results/2026/12-02/gfrp-smooth-registration-findings.md) ·
[Verification](docs/results/2026/12-02/gfrp-smooth-registration-verification.json)

Independent quadratic axial corrections lower the first DEM_02
interval's minimum common scale deviation to 67.158–71.239%.
The first interval also imposes the 67.158% lower bound on
the five-frame fit. The unit scale remains outside both bounds.
[Study](successors/gfrp-quadratic-registration-v1/README.md) ·
[Findings](docs/results/2026/12-02/gfrp-quadratic-registration-findings.md) ·
[Verification](docs/results/2026/12-02/gfrp-quadratic-registration-verification.json)

The exact common axial scale deviation for the archived DEM_02
pair and five-frame fit with affine corrections is 73.2471569%,
rounded. A fixed substrip and 29 relative-shift intervals certify
the lower bound. The archived full-strip fit attains it.
[Study](successors/gfrp-relative-strip-v1/README.md) ·
[Findings](docs/results/2026/12-02/gfrp-relative-strip-findings.md) ·
[Verification](docs/results/2026/12-02/gfrp-relative-strip-verification.json)

With one common axial scale, independent ±5 mm transverse shifts
and 25 µm of reading error, the first GFRP DEM_02 interval and the
simultaneous five-frame fit both require 72.725–73.248% scale
deviation. Two different shift configurations attain the upper
certificate within the same model.
[Study](successors/gfrp-common-scale-shifts-v1.0.1/README.md) ·
[Findings](docs/results/2026/12-02/gfrp-common-scale-shifts-findings.md) ·
[Verification](docs/results/2026/12-02/gfrp-common-scale-shifts-verification.json)

With independent ±5 mm transverse shifts and a 25 µm reading
allowance, the first GFRP DEM_02 interval requires between
47.100% and 70.142% axial scale deviation. Its lower bound also
applies to the simultaneous fit of all five pre-edge images.
[Study](successors/gfrp-shifted-scale-v1/README.md) ·
[Findings](docs/results/2026/11-28/gfrp-shifted-scale-findings.md) ·
[Verification](docs/results/2026/11-28/gfrp-shifted-scale-verification.json)

The joint nominal fit of the five GFRP DEM_02 fronts requires
at least 71.845% axial scale deviation in one image under the
25 µm reading allowance.
[Findings](docs/results/2026/11-28/gfrp-axial-scale-findings.md) ·
[Verification](docs/results/2026/11-28/gfrp-axial-scale-verification.json)

Allowing a separate coupon energy at every transverse position admits
rates from 0.770 to 44.830 mm per 100,000 cycles. All three early 50 N·m
intervals still exceed that entire width under independent ±5 mm
shifts and ±25 µm reading error per frame.
[Study](successors/gfrp-spatial-drive-span-v1/README.md) ·
[Findings](docs/results/2026/11-28/gfrp-spatial-drive-span-findings.md) ·
[Verification](docs/results/2026/11-28/gfrp-spatial-drive-span-verification.json)

The first three 50 N·m GFRP growth intervals exceed the widest
coupon-rate band after arbitrary axial tilt and offset, independent
±5 mm transverse shifts, and an additional ±25 µm axial reading
allowance. The fourth interval's sharp nominal corrected width is
14.947 mm per 100,000 cycles against the coupon maximum of 19.820.
[Study](successors/gfrp-affine-registration-v1/README.md) ·
[Findings](docs/results/2026/11-28/gfrp-affine-registration-findings.md) ·
[Verification](docs/results/2026/11-28/gfrp-affine-registration-verification.json)

At 50 N·m the four pre-edge GFRP intervals require a minimum
coupon-band widening of 201.396 mm per 100,000 cycles per side
at 5 mm of axial allowance. Independent transverse shifts
of ±5 mm raise that minimum to 342.811.
[Study](successors/gfrp-load-transfer-v1/README.md) ·
[Findings](docs/results/2026/11-28/gfrp-load-transfer-findings.md) ·
[Verification](docs/results/2026/11-28/gfrp-load-transfer-verification.json)

At ±5 mm of transverse uncertainty, the five GFRP coupons fit
both 40 N·m demonstrators at 227.5 J/m² with an axial allowance
of 1.822 mm for a common shift or 1.985 mm for independent
frame shifts. Without F 17 the shared infimum reaches 21.749 mm
at ±10 mm of independent shifts.
[Study](successors/gfrp-transverse-robustness-v1.0.1/README.md) ·
[Findings](docs/results/2026/11-28/gfrp-transverse-robustness-findings.md) ·
[Verification](docs/results/2026/11-28/gfrp-transverse-robustness-verification.json)

Both 40 N·m GFRP demonstrators fit one coupon energy coordinate
with 1.617812 mm of axial allowance per frame. Separate coordinates
need 0.874310 mm. Removing coupon F 17 raises the shared infimum
to 2.329072 mm, where the last DEM_04 front touches the edge.
[Study](successors/gfrp-shared-drive-v1/README.md) ·
[Findings](docs/results/2026/11-28/gfrp-shared-drive-findings.md) ·
[Verification](docs/results/2026/11-28/gfrp-shared-drive-verification.json)

Both pre-edge DEM_04 intervals fit the coupon envelope at 227.5 J/m²
with 0.874310 mm of axial allowance per frame. The same optimum
keeps every corrected front before the reinforcement edge.
[Study](successors/gfrp-axial-frame-drive-v1/README.md) ·
[Findings](docs/results/2026/11-28/gfrp-axial-frame-drive-findings.md) ·
[Verification](docs/results/2026/11-28/gfrp-axial-frame-drive-verification.json)

DEM_04's two pre-edge intervals fit disjoint whole-strip coupon drive
ranges. A joint fit inside the measured grid requires at least
17.612 mm per 100,000 cycles of shared upward rate correction.
[Study](successors/gfrp-strip-drive-v1/README.md) ·
[Findings](docs/results/2026/11-27/gfrp-strip-drive-findings.md) ·
[Verification](docs/results/2026/11-27/gfrp-strip-drive-verification.json)

With ±5 mm of independent transverse shift, all four successive-rate
comparisons still show slowdown at zero axial shift. The second
DEM_03 transition can lose that guarantee when a further 0.05766 mm
of uniform axial offset is allowed per frame.
[Study](successors/gfrp-slowdown-registration-v1/README.md) ·
[Findings](docs/results/2026/11-27/gfrp-slowdown-registration-findings.md) ·
[Verification](docs/results/2026/11-27/gfrp-slowdown-registration-verification.json)

Crack growth slows across the recorded width in both 40 N·m
demonstrators. In DEM_04, the first interval fits the coupon range
on 25.254 of the 50 mm strip. In the next interval the whole
strip lies below that range, with 8.027 mm maximum growth.
[Study](successors/gfrp-spatial-growth-v1/README.md) ·
[Findings](docs/results/2026/11-27/gfrp-spatial-growth-findings.md) ·
[Verification](docs/results/2026/11-27/gfrp-spatial-growth-verification.json)

At the published unreinforced reference of 310 J/m², the five GFRP
coupon medians bound the first recorded center growth of both 40 N·m
demonstrators. In DEM_04, the next interval advances 5.90 mm against
a lower coupon bound of 22.73 mm. Its endpoint lies 0.081 mm short of
the nominal reinforcement edge at the furthest point in the strip.
[Study](successors/gfrp-coupon-demonstrator-v1/README.md) ·
[Findings](docs/results/2026/11-27/gfrp-coupon-demonstrator-findings.md) ·
[Verification](docs/results/2026/11-27/gfrp-coupon-demonstrator-verification.json)

On five held-out GFRP coupons, the equal-specimen Paris-style
fit is within a factor of two in 122 of 135 comparisons.
Four bins require a common error factor greater than two
to cover all five specimen medians.
[Study](successors/gfrp-coupon-transfer-v1/README.md) ·
[Findings](docs/results/2026/11-27/gfrp-coupon-transfer-findings.md) ·
[Verification](docs/results/2026/11-27/gfrp-coupon-transfer-verification.json)

The processed DEM_02 overlays reproduce all 14,592 tabulated
front rows with both axes reversed and the pitch of each frame.
On cycles 682 and 932, the 37 texture searches with support at
the registered criterion give transverse shifts of at most
0.332 mm. The other 43 remain unresolved.
[Study](successors/crack-front-processed-registration-v1.0.3/README.md) ·
[Findings](docs/results/2026/11-27/crack-front-processed-registration-findings.md) ·
[Verification](docs/results/2026/11-27/crack-front-processed-registration-verification.json)

The nine original DEM_02 photos show less than 0.473 px of raw
horizontal reference-pattern motion at every square from cycles
682 to 932. This measures the calibration pattern before the
publisher's correction.
[Study](successors/crack-front-raw-registration-v1/README.md) ·
[Findings](docs/results/2026/11-27/crack-front-raw-registration-findings.md) ·
[Verification](docs/results/2026/11-27/crack-front-raw-registration-verification.json)

For the eight 50 N·m GFRP images, zero axial drift requires about
1.873934532 mm of total lateral variation and a peak lateral rate of
0.749573813 mm per 100 fatigue cycles. One decreasing path attains
both upper bounds. The exclusions allow arbitrary direction changes.
[Study](successors/crack-front-lateral-speed-v1/README.md) ·
[Findings](docs/results/2026/11-27/crack-front-lateral-speed-findings.md) ·
[Verification](docs/results/2026/11-27/crack-front-lateral-speed-verification.json)

For the eight 50 N·m GFRP images, a decreasing 2 mm lateral shift can
admit zero axial drift if all travel occurs between cycles 682 and 932.
At 100 times the reference rate, the exact decreasing 2 mm minimum
remains 46.65687 equivalent bow mm per 100,000 cycles.
[Study](successors/crack-front-monotone-lateral-v1/README.md) ·
[Findings](docs/results/2026/11-27/crack-front-monotone-lateral-findings.md) ·
[Verification](docs/results/2026/11-27/crack-front-monotone-lateral-verification.json)

The exact axial drift minimum for zero ordered reversal at 50 N·m is
51.81123 equivalent bow mm per 100,000 cycles with up to 10 mm of
constant-rate lateral travel. With a shared lateral shift it is 51.93064.
Exact adjacent contrast changes close all five registered enclosures.
[Study](successors/crack-front-joint-affine-v1/README.md) ·
[Findings](docs/results/2026/11-27/crack-front-joint-affine-findings.md) ·
[Verification](docs/results/2026/11-27/crack-front-joint-affine-verification.json)

At 50 N·m, every constant-rate lateral shift within ±5 mm still needs
at least 41.8535 equivalent mm of axial drift per 100,000 cycles to
admit zero ordered reversal. One feasible history needs 51.8150 or
less. The decreasing-shift search retains its wider enclosure.
[Study](successors/crack-front-affine-lateral-v1/README.md) ·
[Findings](docs/results/2026/11-27/crack-front-affine-lateral-findings.md) ·
[Verification](docs/results/2026/11-27/crack-front-affine-lateral-verification.json)

For the 50 N·m GFRP specimen with common axial bow, the
minimum lateral residual admitting zero ordered reversal lies in
(0.9368, 0.9375] mm per image. With a shared lateral shift, the
minimum axial drift lies in (51.9303, 51.9310] equivalent bow mm
per 100,000 cycles.
[Study](successors/crack-front-registration-threshold-v1/README.md) ·
[Findings](docs/results/2026/11-27/crack-front-registration-threshold-findings.md) ·
[Verification](docs/results/2026/11-27/crack-front-registration-threshold-verification.json)

The 50 N·m GFRP specimen has a positive reversal-rate bound
with a common lateral shift and common axial bow. A ±1.25 mm
lateral residual per image already admits zero ordered reversal.
The two 40 N·m repeats keep a positive bound in every arm.
[Study](successors/crack-front-shift-span-v1/README.md) ·
[Findings](docs/results/2026/11-27/crack-front-shift-span-findings.md) ·
[Verification](docs/results/2026/11-27/crack-front-shift-span-verification.json)

With independent ±5 mm transverse shifts, the two 40 N·m GFRP
repeats retain minimum reversal rates of 231.579 and 151.519
mm² per 100,000 cycles when axial bow is common across images.
The exact rate falls linearly with allowed bow drift until
it reaches the independent-bow floor in each repeat.
[Study](successors/crack-front-bow-drift-v1/continuous-v1/README.md) ·
[Findings](docs/results/2026/11-27/crack-front-bow-drift-findings.md) ·
[Verification](docs/results/2026/11-27/crack-front-bow-drift-verification.json)

At 4 mm of equivalent axial bow and independent ±5 mm shifts,
the 40 N·m GFRP histories retain ordered contrast margins of
37.581 and 36.922 mm². The cycle-normalized margins are 24.246
and 20.912 mm² per 100,000 cycles. Both are sharp under the
archived contrast model.
[Study](successors/crack-front-reversal-strength-v1/README.md) ·
[Findings](docs/results/2026/11-27/crack-front-reversal-strength-findings.md) ·
[Verification](docs/results/2026/11-27/crack-front-reversal-strength-verification.json)

At 4 mm of modeled axial bow and independent ±5 mm shifts, neither
40 N·m demonstrator has a definite adjacent growth sign. Both full
histories still require outer dominance followed by center dominance.
The sharp bows admitting histories without that order are about
5.670 and 5.441 mm.
[Study](successors/crack-front-curvature-v1/README.md) ·
[Findings](docs/results/2026/11-27/crack-front-curvature-findings.md) ·
[Verification](docs/results/2026/11-27/crack-front-curvature-verification.json)

Both 40 N·m GFRP demonstrators shift from outer-quarter to center-half
growth after the third interval. All fourteen signs survive modeled
independent ±5 mm camera shifts. The 50 N·m demonstrator retains four
outer-dominant intervals under the same model, with three unresolved.
[Study](successors/crack-front-band-growth-v1/README.md) ·
[Findings](docs/results/2026/11-26/crack-front-band-growth-findings.md) ·
[Verification](docs/results/2026/11-26/crack-front-band-growth-verification.json)

For the same fixed-rate camera trajectory, intermediate DEM_02
images leave all 301 compatible joint growth intervals unchanged.
At the two extreme drift rates, 42 long-prefix cases have empty
translation support.
[Study](successors/crack-front-joint-prefix-v1/README.md) ·
[Findings](docs/results/2026/11-26/crack-front-joint-prefix-findings.md) ·
[Verification](docs/results/2026/11-26/crack-front-joint-prefix-verification.json)

The DEM_02 pair-bound export records 588 exact projected area
intervals across all 28 pairs of the eight 50 N·m checkpoints.
Each pair uses drift and retreat bounds accumulated over its
transitions. The AE-07 consumer reads the pinned payload.
[Study](successors/crack-front-pair-bounds-v1/README.md) ·
[Verification](docs/results/2026/11-26/crack-front-pair-bounds-verification.json)

At 50 N·m and ±5 mm image shift, allowing 0.25 mm of local retreat
reduces shared-shift growth certificates from 53 to 30 of 70
matched adjacent injections. The accumulated first-to-last change
remains positive in all 50 independent-shift injections at 2 mm.
[Study](successors/crack-front-area-retreat-v1/README.md) ·
[Findings](docs/results/2026/11-26/crack-front-area-retreat-findings.md) ·
[Verification](docs/results/2026/11-26/crack-front-area-retreat-verification.json)

At 50 N·m and ±5 mm independent image shifts, pointwise advance
raises the mean area-growth lower bound by 53.58 mm². On the same
70 equal-shift injections, 30 certify growth with independent
shifts, 42 with 2.5 mm bounded drift and 53 with shared shift.
[Study](successors/crack-front-area-drift-v1/README.md) ·
[Findings](docs/results/2026/11-26/crack-front-area-drift-findings.md) ·
[Verification](docs/results/2026/11-26/crack-front-area-drift-verification.json)

At a ±5 mm shared transverse shift, imposing pointwise advance raises
the mean area-growth lower bound by 75.13 mm² at 50 N·m. Positive
growth is certified in 53 of 70 matched cases versus 10 with only
nonnegative total growth. Coverage is retained in all 70 cases.
[Study](successors/crack-front-area-order-v1/README.md) ·
[Findings](docs/results/2026/11-26/crack-front-area-order-findings.md) ·
[Verification](docs/results/2026/11-26/crack-front-area-order-verification.json)

At a 5 mm transverse radius, shared placement narrows the
area-change interval by 67.55 mm² relative to independent
translations on matched 50 N·m cases. All 70 shared cases
cover the source change. The shared uncertainty still adds
33.57 mm² on average to the seven nominal reports.
[Study](successors/crack-front-area-placement-v1/README.md) ·
[Findings](docs/results/2026/11-26/crack-front-area-placement-findings.md) ·
[Verification](docs/results/2026/11-26/crack-front-area-placement-verification.json)

Sharing the axial registration shift narrows all seven adjacent
50 N·m area-change intervals by 58.00 mm². Bounded drift retains
43.50 mm² of that reduction. Every archived change is covered,
with a positive lower end in one pair.
[Study](successors/crack-front-area-registration-v1/README.md) ·
[Findings](docs/results/2026/11-26/crack-front-area-registration-findings.md) ·
[Verification](docs/results/2026/11-26/crack-front-area-registration-verification.json)

Seven optimized optical positions retain the three-reading projected
area precision under one unidentified bad report. The 50 N·m sharp
width is 1,238.75 mm² and all 448 injected cases remain covered.
[Study](successors/crack-front-area-fault-v1/README.md) ·
[Findings](docs/results/2026/11-26/crack-front-area-fault-findings.md) ·
[Verification](docs/results/2026/11-26/crack-front-area-fault-verification.json)

Optimizing three optical readings for projected delamination area
reduces the sharp interval from 1,429.36 to 1,339.72 mm² at 50 N·m.
All eight archived areas remain covered with ±0.25 mm axial error.
[Study](successors/crack-front-area-v1/README.md) ·
[Findings](docs/results/2026/11-26/crack-front-area-findings.md) ·
[Verification](docs/results/2026/11-26/crack-front-area-verification.json)

One unidentified corrupt reading requires eleven fixed positions to
retain the 7.848 mm intact peak-width guarantee at 50 N·m. The old
seven-position layout for a known missing reading widens to 19.117 mm.
The eleven-position union retains all 704 injected high-moment peaks.
[Study](successors/crack-front-corrupt-v1/README.md) ·
[Findings](docs/results/2026/11-25/crack-front-corrupt-findings.md) ·
[Verification](docs/results/2026/11-25/crack-front-corrupt-verification.json)

With 5 mm minimum spacing, seven installed positions tolerate any
one missing crack-front reading and eleven tolerate any two while
retaining the intact three-reading width of 7.848 mm at 50 N·m.
The optimized layouts cover all 496 high-moment profile and omission
combinations at modeled ±0.25 mm axial error.
[Study](successors/crack-front-missing-v1/README.md) ·
[Findings](docs/results/2026/11-25/crack-front-missing-findings.md) ·
[Verification](docs/results/2026/11-25/crack-front-missing-verification.json)

Sharing the registration offset and tilt between consecutive images
reduces the mean peak-advance interval from 15.580 to 14.896 mm
when three readings are used per image at 50 N·m. All seven archived
changes remain covered and three intervals establish positive advance.
[Study](successors/crack-front-registration-v1/README.md) ·
[Findings](docs/results/2026/11-25/crack-front-registration-findings.md) ·
[Verification](docs/results/2026/11-25/crack-front-registration-verification.json)

Unequal rise and fall limits with shifted reading positions reduce
the sharp three-reading peak interval from 8.649 to 7.848 mm.
All eight reserved 50 N·m peaks remain covered at modeled ±0.25 mm
axial error. Three low-moment fronts exceed the fitted shape tube.
[Study](successors/crack-front-directional-v1/README.md) ·
[Findings](docs/results/2026/11-25/crack-front-directional-findings.md) ·
[Verification](docs/results/2026/11-25/crack-front-directional-verification.json)

A fitted slope with bounded local deviation reduces the sharp
three-reading leading interval width from 24.669 to 8.649 mm
under modeled ±0.25 mm axial error. All eight held-out 50 N·m
profiles satisfy the donor fit. One reverse 40 N·m transfer fails.
[Study](successors/crack-front-discrepancy-v1/README.md) ·
[Findings](docs/results/2026/11-25/crack-front-discrepancy-findings.md) ·
[Verification](docs/results/2026/11-25/crack-front-discrepancy-verification.json)

Three equally spaced readings at the centers of equal thirds reduce
the sharp conditional peak interval width from 36.753 to 24.669 mm
under modeled ±0.25 mm axial error. Five fitted transverse zones give
the same slope cap. All eight held-out leading values are covered,
while two complete profiles exceed the cap.
[Study](successors/crack-front-peak-bounds-v1/README.md) ·
[Findings](docs/results/2026/11-25/crack-front-peak-bounds-findings.md) ·
[Verification](docs/results/2026/11-25/crack-front-peak-bounds-verification.json)

Transferring from the 40 N·m programs to DEM_02 at 50 N·m lowered
width-MAE from 8.060 to 2.684 mm with the published fatigue-exponent
clock. The improvement holds in all 18 donor/query roles on common
support. Scaled local advance beats uniform advance in 13 roles.
[Study](successors/crack-front-moment-clock-v1.0.1/README.md) ·
[Findings](docs/results/2026/11-25/crack-front-moment-clock-findings.md) ·
[Verification](docs/results/2026/11-25/crack-front-moment-clock-verification.json)

For the same five query indices in each GFRP replicate direction,
the spatial forecast error rises from 0.859 to 1.694 mm when the
three readings come from three checkpoints earlier. The increase
in mean error remains positive under modeled ±0.25 mm axial
reading error. At the longest horizon, spatial advance beats
uniform advance in nine of ten cases under that error bound.
[Study](successors/crack-front-cadence-v1/README.md) ·
[Findings](docs/results/2026/11-25/crack-front-cadence-findings.md) ·
[Verification](docs/results/2026/11-25/crack-front-cadence-verification.json)

Using three fixed readings to correct the current donor front lowers
next-checkpoint width-MAE to 1.145 mm in each direction, compared
with 1.546 mm using the center alone and 1.096 mm with the full
previous profile. With modeled ±0.25 mm axial reading errors, the
local-advance arm still has lower pooled error than the uniform
arm in both directions when the starting front is corrected at
three sites.
[Study](successors/crack-front-sparse-forecast-v1/README.md) ·
[Findings](docs/results/2026/11-25/crack-front-sparse-forecast-findings.md) ·
[Verification](docs/results/2026/11-25/crack-front-sparse-forecast-verification.json)

Transferring the archived local crack advance lowers next-checkpoint
width-MAE from 1.541 to 1.096 mm and from 1.558 to 1.096 mm across
two nominal repeats. Both arms predict the same width-mean advance.
Past-only phase scaling improves the higher-load forecasts and
raises mean errors across the full sequence.
[Study](successors/crack-front-forecast-v1/README.md) ·
[Findings](docs/results/2026/11-25/crack-front-forecast-findings.md) ·
[Verification](docs/results/2026/11-25/crack-front-forecast-verification.json)

Across 84 checkpoint pairs, all three GFRP demonstrators show positive
advance across the entire 145 mm observed width. The smallest local
advance is 0.570 mm. Under ±0.25 mm independent axial perturbations
per image, all 21 consecutive comparisons preserve spatial order.
[Study](successors/crack-front-order-v1/README.md) ·
[Findings](docs/results/2026/11-25/crack-front-order-findings.md) ·
[Verification](docs/results/2026/11-25/crack-front-order-verification.json)

With modeled independent placement error of ±2.5 mm, the
center-anchored donor layouts kept maximum held-out misses below
1 mm in both directions. Refitting at that radius selected the
same sites. At ±5 mm the reverse-transfer refit improved the
maximum from 0.734 to 0.571 mm.
[Study](successors/crack-front-placement-v1/README.md) ·
[Findings](docs/results/2026/11-25/crack-front-placement-findings.md) ·
[Verification](docs/results/2026/11-25/crack-front-placement-verification.json)

Fitting two transverse crack-front readings while keeping the center
reduced the maximum held-out miss from 3.917 to 0.816 mm and from
3.099 to 0.245 mm across the two load-schedule directions. Free
three-point placement increased the maximum in one direction.
[Study](successors/crack-front-probes-v1/README.md) ·
[Findings](docs/results/2026/11-25/crack-front-probes-findings.md) ·
[Verification](docs/results/2026/11-25/crack-front-probes-verification.json)

Across 24 published demonstrator fronts, the observed leading
extension exceeds a center reading by up to 13.222 mm. Aligning
the preceding shape at the current center reduces spatial MAE in
17 of 21 consecutive comparisons.
[Study](successors/benchmark-crack-front-v1/README.md) ·
[Findings](docs/results/2026/11-25/benchmark-crack-front-findings.md) ·
[Verification](docs/results/2026/11-25/benchmark-crack-front-verification.json)

For CM-200 to CM-100 [a], the high-cycle clock has lower increment
error across the full donor and target reading boxes. A 39-subbox
cover bounds the contrast above by −0.000143 mm per 100-cycle increment.
[Study](successors/delamination-donor-box-v1/README.md) ·
[Findings](docs/results/2026/11-25/delamination-donor-box-findings.md) ·
[Verification](docs/results/2026/11-25/delamination-donor-box-verification.json)

Refitting the transfer clocks at all 16,512 donor reading corners
preserves the high-cycle advantage on the target centre readings.
With simultaneous target reading variation, attained reversals
occur in two of the three specimen transfers.
[Study](successors/delamination-donor-corners-v1.0.1/README.md) ·
[Findings](docs/results/2026/11-25/delamination-donor-corners-findings.md) ·
[Verification](docs/results/2026/11-25/delamination-donor-corners-verification.json)

Keeping the transient horizon in accumulated high-load cycles
reduces increment errors in all three transfers between the
published 100- and 200-cycle schedules. The ranking holds over
the joint target reading allowances for the fixed donor fits.
[Study](successors/delamination-history-clock-v1/README.md) ·
[Findings](docs/results/2026/11-25/delamination-history-clock-findings.md) ·
[Verification](docs/results/2026/11-25/delamination-history-clock-verification.json)

Two additional published cycle-mix tests bound predictions based
only on adjacent loads and elapsed cycles. After removing the first
upstep and allowing ±0.02 mm and ±10 cycles of reading variation,
the best common prediction still incurs worst errors of about
0.066 mm at 75 cycles in CM-100 [b] and 0.049 mm at 175 cycles in CM-200.
[Study](successors/repeated-upstep-v1/README.md) ·
[Findings](docs/results/2026/11-25/repeated-upstep-findings.md) ·
[Verification](docs/results/2026/11-25/repeated-upstep-verification.json)

A transient proportional to a preceding drop in nominal load
lowers pooled equal-block error from 0.417 to 0.400 mm on 44
matched blocks and improves both specimen transfer directions.
In the six blocks after load pairs absent from training, equal-block
error rises from 0.401 to 0.432 mm.
[Study](successors/block-load-memory-v1/README.md) ·
[Findings](docs/results/2026/11-25/block-load-memory-findings.md) ·
[Verification](docs/results/2026/11-25/block-load-memory-verification.json)

Updating the crack coordinate at 100 elapsed cycles while keeping
the transferred rates lowers the equal-block mean absolute error
from 0.470 to 0.375 mm on 43 matched blocks. Fitting a multiplier
from the same early readings raises it to 0.818 mm. The ranking
holds at 50 and 200 cycles.
[Study](successors/block-prefix-update-v1/README.md) ·
[Findings](docs/results/2026/11-25/block-prefix-update-findings.md) ·
[Verification](docs/results/2026/11-25/block-prefix-update-verification.json)

The [block-age transfer study](successors/block-transient-transfer-v1/README.md)
fits early and late delamination rates on one specimen and predicts on
the other. With a breakpoint at 200 cycles, equal-block mean error
falls in both directions and the pooled error falls from 0.4173 to
0.4042 mm. Row-weighted error increases in one specimen.
[Findings](docs/results/2026/11-25/block-transient-transfer-findings.md) ·
[Verification](docs/results/2026/11-25/block-transient-transfer-verification.json)

The [affine rate-transfer study](successors/load-affine-transfer-v1/README.md)
adds one common rate offset to the multiplier. All 40 fits improve.
The ten affine-in-load cases match the independent target fit. The
remaining 30 retain positive penalties, including 0.001452–0.005997 mm
in the concave family.
[Findings](docs/results/2026/11-25/load-affine-transfer-findings.md) ·
[Verification](docs/results/2026/11-25/load-affine-transfer-verification.json)

The [common rate-scale study](successors/load-scale-v1/README.md)
finds that a single multiplier across the eight load levels improves
fit and leaves a positive penalty in all 40 comparisons. Even the
best training-optimal tie leaves 0.121–2.387 mm beyond the target-only
optimum.
[Findings](docs/results/2026/11-25/load-scale-findings.md) ·
[Verification](docs/results/2026/11-25/load-scale-verification.json)

The [cross-specimen rate-transfer study](successors/load-transfer-v1/README.md)
finds a transfer penalty in all 40 registered comparisons, even after
favorable selection over every training-optimal rate vector. The
held-out allowance rises by 0.960–2.666 mm relative to the separate
held-out optimum at the same shape and timing margin.
[Findings](docs/results/2026/11-24/load-transfer-findings.md) ·
[Verification](docs/results/2026/11-24/load-transfer-verification.json)

The [load-curvature successor](successors/load-curvature-v1/README.md)
certifies that convex, concave and affine nominal-load rate curves all
require additional coordinate allowance in both specimens and both pooled
scopes. The conclusion covers every common timing margin from 0% to 50%.
The separate comparator evaluates the published constant-amplitude power law.
[Findings](docs/results/2026/11-24/load-curvature-findings.md) ·
[Verification](SOURCES.md#load-curvature-verification)

The [rate-sharing frontier](successors/rate-sharing-v1.0.2/README.md)
gives the exact uniform coordinate allowance for every nonnegative
cross-record rate-gap cap at five fixed switch margins. It quantifies
how much nominal-load rate variation recovers half or all of the
fit penalty due to sharing. The source audit reopens both glass/epoxy
records and retains all six missed blocks and the DEM02 fixture-wire
censoring. [Findings](docs/results/2026/11-24/rate-sharing-findings.md)

The switch-margin study measures the coordinate allowance required to keep
every transition away from the recorded gap endpoints. All 16 registered
optima have exact certificates. A shared-rate fit with midpoint switches
requires 2.238666 mm, and the continuum bound proves a positive penalty at
every positive margin. Physical event-time and material calibration remain
open. [Findings](docs/results/2026/11-24/switch-margin-findings.md)

The [open-gap successor](successors/open-gap-v1/README.md) now proves that
all four ordered-rate infima stay unchanged when switches must lie strictly
inside source gaps, but none is attained. Its
[findings](docs/results/2026/11-21/open-gap-findings.md) retain exact certificates
on the entire optimal face and 24 explicit strictly interior profiles approaching
those limits. All 16,777 source rows and earlier timing classes remain.
These are conditional mathematical bounds, without physical event-time,
material-law, causal-life or native qualification.

The [continuous-growth successor](successors/continuous-growth-v1/README.md)
connects ordered-rate blocks through unknown closed-gap switches. Its
[findings](docs/results/2026/11-21/continuous-growth-findings.md) close four
global minima with full-source primal/dual certificates: about 1.666 mm DEM01,
0.766 mm DEM02 and 1.950 mm pooled shared rates. Sharing adds about 0.284 mm beyond
the independent-record pool. All 57 old cases/52 slots remain; 120 endpoint
switch witnesses belong only to the closed-real timing class. Physical
event times, material history and calibrated error remain unidentified.

The [nominal-load rate-law successor](successors/load-rate-law-v1/README.md)
now closes all 57 declared block/record/pooled cases with exact primal/dual
certificates. Its [findings](docs/results/2026/11-20/load-rate-law-findings.md)
show that equal-load rate sharing raises minimum coordinate allowances in both
records, while ordering by nominal gamma adds no further allowance. All 16,777
rows, 52 planned slots and six absent blocks remain. The 218 sharp rate ranges
are conditional minimax geometry; free block intercepts relax continuity and no
physical material law, memory mechanism or calibrated uncertainty is identified.

The [conditional block-timing successor](successors/block-timing-v1/README.md)
now bounds all44reported switches and46observed-window block occupancies.
Its [findings](docs/results/2026/11-20/block-timing-findings.md) show that both
records need an11cycle internal duration allowance;10is impossible,and only
adding delays cannot explain the decisive shortened-block constraints.
All190attaining path roles and four exact nominal-load functional domains
remain. Unknown full outer durations,six absent blocks,physical clocks,actual
loads,damage and material life are not inferred.

The [published-methods review](successors/delamination-methods-v1/README.md)
adds selected author-preprint loading, acquisition and termination context.
Its [findings](docs/results/2026/11-20/delamination-methods-findings.md) retain
all16,777rows and52planned block slots: loading targets agree everywhere,
but31rows violate the exact nominal block calendar and neither record admits
a single constant cycle offset. The reported0.05mmresolution is not an error
bound;DEM02's reported fixture-wire stop is not a specimen-failure label.
Publisher-version,raw-image,clock and calibrated metrology review remain open.

The [bounded-growth frontier](successors/rate-frontier-v1/README.md) now
closes the exact adjustment-versus-rate-cap curve on all48source scopes.
Its [findings](docs/results/2026/11-20/rate-frontier-findings.md) retain689finite
affine intervals,48constant rate-parameter tails and240inverse-budget roles:
147exact minimal caps with full paths and93impossibilities at any cap.
All339paths/203,712coordinate checks are carried and independently reconstructed.
These retrospective model requirements do not identify physical growth,
measurement error,a fatigue law,life or native predictor applicability.

The [coordinate-order successor](successors/coordinate-order-v1/README.md)
quantifies the exact uniform allowance needed for a nondecreasing latent
coordinate without altering source values. Its
[findings](docs/results/2026/11-20/coordinate-order-findings.md) retain48 scopes,
240 authored screens and27,181 sharp finite-average growth intervals. Whole-
record minima are0.06305/0.06030mm;T11 exceeds its worst independent block
by0.0125mm. These are retrospective mathematical requirements,without calibrated
metrology,physical healing/error attribution,material life or native admission.

The [whole-record chronology successor](successors/delamination-chronology-v1/README.md)
retains all16,777rows and adds5,573targets crossing reported load-block changes.
Its [findings](docs/results/2026/11-20/delamination-chronology-findings.md) show
that carrying the recent slope history lowers matched crossing errors but
raises overall errors versus resetting in both records. Once the current block
contains a full window,the two estimators coincide exactly. All192old subset
scores reproduce;these are exposed-coordinate diagnostics,without material-life
or prospective validation. Source metrology and loading details remain open.

The [delamination block-rate successor](successors/delamination-block-v1/README.md)
adds two published glass/epoxy repetitions with16,777reported coordinate rows,
46blocks and exact publisher-file hashes. Its
[findings](docs/results/2026/11-20/delamination-block-findings.md) compare strict
past-only rates with persistence on matching future targets;aggregate errors
fall in both records,but two scorable blocks favor persistence and27have no
target at the registered horizon. Centred/source derivatives stay retrospective
diagnostics. All signed/noisy coordinates and missing targets remain;no material
law,native predictor or physical life is admitted. Earlier studies stay intact.

The [whole-history timing successor](successors/whole-history-fit-v1.0.1/README.md)
now encloses the minimum uniform cycle-coordinate adjustment in all 38 complete
NASA histories, with positive lower bounds and gaps below one cycle. All 43
rows and five incomplete abstentions remain. Its
[findings](docs/results/2026/11-20/whole-history-repair-findings.md) retain the
original serialization failure and explicit successor, 38 finite witnesses and
802 interval exclusions. This diagnoses exact reported-coordinate mismatch
within one descriptive family; no material law, physical uncertainty or life
qualification follows. Source review and metrology remain open.

The [three-event surface-power comparison](successors/surface-power-prefix-v1/README.md)
retains a negative result at a common 0.5 mm observation cutoff. Its
[findings](docs/results/2026/11-19/power-prefix-findings.md) retain all 258 slots:
the fitted power candidate meets the authored remaining-time diagnostic in
26/78 observed targets versus 31/78 for matched logarithmic timing, and has
higher mean error. Separate root/timing checks and four exact phase replays
pass. Exponents are surface-shape fits, not material laws; source review,
physical chronology and prospective validation remain open.

The [two-event timing comparison](successors/crack-prefix-v1/README.md)
now evaluates two fixed surface-coordinate extrapolators across 258 source-bound
slots. Its [findings](docs/results/2026/11-19/crack-prefix-findings.md) retain 238
scorable targets, fracture/loss cases and missing-prefix abstentions. Logarithmic
remaining-time diagnostics pass in 59/119 targets versus 2/119 for linear timing;
total-cycle normalization hides 49 failures for each baseline. Anonymous inputs
exclude all future labels and source fits. Arithmetic/isolation checks do not
resolve the one-assessor source review, physical chronology or calibration gates.

The [reported crack-coordinate intake](successors/reported-crack-growth-v1/README.md)
now retains all 43 NASA TN D-8224 Table I rows: 42 reported failure lives and
one lower bound, with distinct fracture-before-reach, equipment-loss and missing
observations. Its [findings](docs/results/2026/11-19/reported-crack-findings.md)
retain 215 reach slots, 172 adjacent intervals and exact retrospective fractions.
Two transcriptions share one visual assessor; separate arithmetic and four exact
replays verify the retained representation. Source mechanism tags stay posthoc;
no native predictor admission, fatigue-law fit or 2024-T3-to-blade transfer follows.

The [NIST raw-source recovery](successors/nist-raw-reconciliation-v1.0.1/README.md)
now checks the official data and HTML bodies against all 101 earlier entries.
Its [findings](docs/results/2026/11-19/nist-raw-findings.md) preserve six tied-value
pairs and 64 compatible numeric matchings without inventing specimen identities.
The first missing-MIME admission refusal and its explicit ASCII successor remain;
no source is refetched or copied. Separate parsers/joins and four exact replays
pass. Old source cards, fits and physical-tail limitations remain unchanged.

The separate [crack-sequence benchmark](successors/crack-sequence-v1/README.md)
now compares all six orders of three planned load blocks in 84 dimensionless
groups. Its [504-case findings](docs/results/2026/11-19/crack-sequence-findings.md)
retain 338 event-free ends, 144 entry events and 22 growth events. Eight groups
change first-fracture presence with order; three change untruncated growth.
Post-fracture continuation is explicitly counterfactual and 198 later blocks
stay unexecuted. No material coefficient, dimensional cycle conversion, fatigue
damage, life or physical overload-retardation law is supplied. The
[verification receipt](docs/results/2026/11-19/crack-sequence-verification.json)
binds independent numerical checks and preserved prior evidence.

AE-05 condition-monitoring and prognostics workbench for **synthetic research**.
Five causal estimators compare remaining proxy lifetime under held-out unit and
duty regimes; conditional envelopes and matched derating simulations expose
completion, thermal and degradation trade-offs. This is not a physical motor
life model, maintenance authorization or certified operating envelope.

The separate [NIST fixed-stress tail study](successors/nist-fatigue-tail-v1/README.md)
now retains101 published curated lifetime entries at one reported maximum
stress. Its [findings](docs/results/2026/11-18/nist-fatigue-tail-findings.md)
show0.1% model-tail coordinates near269k versus524k cycles for two fixed
descriptive families. Under a hypothetical IID continuous model,101 entries
provide only9.61% sample-minimum coverage for that tail;95% would require2995.
Missing physical IDs,load ratio,rounding and sampling evidence block empirical
confidence,causal prognosis and material/component-life transfer. The source
in that frozen stage remains a normalized official web-table transcription after
raw HTTP failedDNS. The separate recovery above now retains matching raw bodies;
it does not retroactively change that stage or enter the native predictor corpus.

The [stress/load identifiability successor](successors/stress-load-identifiability-v1/README.md)
now derives 216 nominal force boxes and 72 inverse-identification cases from the
same 18 published 6061 rows and the source coupon drawing. Its
[findings](docs/results/2026/11-18/stress-load-identifiability-v1-findings.md)
give strict 10% and 1/21 relative force-reading limits for two declared finite
hypothesis families. These are conditional measurement-design results,not
observed forces or a resolved stress label. Actual coupon metrology,the two
missing outcomes,qualified fatigue data and blade-life transfer remain open.

New forecasts can use the separate [causal observation contract v2](successors/causal-observation-v2/README.md).
It checks full sampling cadence, units and supported configuration before
forecasting; incomplete or incompatible observations abstain. The original
estimators and frozen studies below keep their existing semantics.

A separate [closed blade-cycle consumer](successors/closed-blade-cycles-v1/README.md)
now accepts explicitly pinned AE-03 signed stress histories at one fixed nominal
material point. It independently checks section equilibrium and material
consistency, then counts full cycle ranges and signed means in authored closed
blocks. The six-case diagnostic and independent counting checks establish
conditional cycle exposure; qualified fatigue curves, physical damage and life
remain absent. This consumer imports no AE-03 package and does not turn RPM into
a cycle count or replace the original proxy estimators.
The [findings](docs/results/2026/11-16/blade-cycle-exposure-v1.md) and
[verification receipt](docs/results/2026/11-16/closed-blade-cycles-v1-verification.json)
retain the six first results, independent checks and the source-export gate.

A separate [published coupon-coordinate study](successors/reported-coupon-fatigue-v1/README.md)
now compares pooled and orientation-specific regressions of eighteen rounded
6061 stress/cycle records against twenty listed specimens. Its
[findings](docs/results/2026/11-17/reported-coupon-fatigue-v1-findings.md) retain
the effects of regression direction, unknown outcomes and unresolved stress
semantics. This exploratory reanalysis supplies no qualified fatigue curve,
blade damage or component life.

The [criterion influence audit](successors/coupon-criterion-audit-v1/README.md)
now retains the canonical NASA source and compares the reported 34 ksi at
240,000 cycle crossing. Regression response and one-row influence can change
which side of that coordinate target a pooled fit reaches; orientation fits
also differ. Its [findings](docs/results/2026/11-18/coupon-criterion-audit-v1-findings.md)
preserve all 114 evaluations and the two missing coupon outcomes. This remains
descriptive reuse of the same campaign, with no qualified material threshold.

Python 3.11+ for the API; reference replay pins Python 3.12.14. Standard library
only. The API and unit tests run in this checkout. For study replay and verification, start in the [frozen revision](docs/runbooks/frozen-replay.md). The source export command also needs Git history at that revision.

```sh
PYTHONPATH=src python3.12 -m propulsion_durability predict examples/model.json examples/observation.json
PYTHONPATH=src python3.12 -m propulsion_durability envelope examples/model.json examples/observation.json
PYTHONPATH=src python3.12 -m unittest discover -s tests/unit
python3.12 scripts/study.py replay pilot
python3.12 scripts/study.py replay main
python3.12 scripts/policy_v2.py --check
python3.12 scripts/analyze.py pilot --check
python3.12 scripts/analyze.py main --check
python3.12 scripts/analyze_v2.py --check
python3.12 scripts/export.py --check
python3.12 scripts/verify.py
python3.12 scripts/source_export.py --python python3.12
git diff --check
```

Source spec: [AE-05](docs/provenance/AE-05-propulsion-durability.md).
Inputs: [data card](data_cards/toy-v1.json), [protocols](experiments/),
[unit splits](splits/). Methods and limitations: [model](docs/references/model.md).
Authoritative conclusions: [thesis](reports/thesis.md),
[acceptance map](docs/references/acceptance.md),
[verification](docs/results/2026/11-05/verification.json),
[release status](docs/release-status.json).

The hybrid candidate failed the primary improvement criterion. Nominal-regime
coverage failed the 90% target; no model calibration claim is established.
The corrected interval policy reduced work completion as well as proxy wear.
Policy v1 is preserved but superseded by [policy v2](experiments/policy-v2-protocol.json).
Python 3.11 strict cross-interpreter replay failed on a small stored-energy
rounding difference; [the receipt](docs/results/2026/11-05/cross-interpreter-failure.json)
is retained. Exact replay/export proof uses 3.12.14.

Data and results are deterministic gzip JSON; use Python gzip/json to inspect.
Existing FND-01 installation is optional for validation:
`EXISTING_PYTHON scripts/check_contracts.py --contracts-repo PATH_TO_RESEARCH_CONTRACTS`.
It checks 15 envelopes, a linked bundle and three tamper rejections. No other
portfolio package is imported by the workbench.
No redistribution license has been assigned to this private release.

[References](REFERENCES.md) · [Sources](SOURCES.md) · [Evidence limits](GAPS.md)
