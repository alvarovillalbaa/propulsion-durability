# Exact common-scale minimum for the DEM_02 crack fronts

The minimum common axial scale deviation is **73.2471569%**,
rounded, for both the 163–452 cycle interval and the simultaneous
five-frame fit. An exact lower certificate now matches the previous
feasible registration in both problems. The earlier enclosure was
72.725–73.248%. This comparison retains independent ±5 mm transverse
shifts, separate axial tilts and offsets, and ±25 µm reading error
per frame on the published 50 N·m record.
[Protocol](../../../../successors/gfrp-relative-strip-v1/README.md) ·
[Earlier enclosure](gfrp-common-scale-shifts-findings.md)

The original strip is 50–100 mm. In the first image's coordinates,
every admissible registration contains 55–95 mm. On that common
strip the geometry depends on the late shift minus the early shift.
Two affine-canceling contrasts certify the minimum width across
29 intervals covering the full relative shift range of −10 to
+10 mm. The tight lower width is 0.8497541718 mm, rounded, against
an allowed width of 0.2273334 mm. The original feasible registration
attains this width on the full pair strip, so its restriction also
attains the bound on the common strip. The archived midpoint-only
projection upper bound remains recorded in the capture.
[Exact rational certificates](../../../../successors/gfrp-relative-strip-v1/results/study.json)

The simultaneous witness uses one scale factor of about 0.267528431,
with a −1.640625 mm transverse shift for the first image and
−1.171875 mm for each later image. The exact deviation from unit
scale is `68945940535064331148/94127804297791738625`. The two-frame
lower bound applies to the five-frame fit because it contains the
same first interval.
[Archived joint witness](../../../../successors/gfrp-common-scale-shifts-v1.0.1/results/study.json)

The independent audit verified all 1,295 affine contrast pieces,
58 strip fits, and the original five-frame witness at 3,067 knots.
The capture replayed byte for byte in a read-only Gitless export.
The native unit, pilot/main, policy, balance and contract checks
also passed.
[Verification](gfrp-relative-strip-verification.json)

The result resolves the minimum for the stated geometric correction
model and coupon rate band on the archived specimen. Physical camera
calibration, local fracture energy and transfer to other specimens
remain open.

## Reproduce the verification

```sh
python3.12 -B tools/verify_relative_strip_export.py \
  --freeze-sha256 d3d62aad60aceae67c7e4b45af311c44e383382dce84e7854191369ed49524c1 \
  --study-sha256 b95b6b6c08bd14561333e7024a5518dd153ad592ec85eefbd73dd44aaca5232b \
  --replay-python python3.11 --audit-python python3.12
```
