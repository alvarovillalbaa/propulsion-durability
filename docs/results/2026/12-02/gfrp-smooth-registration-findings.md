# Smooth axial distortion required at nominal scale on DEM_02

For the first archived DEM_02 growth interval, any unit-scale
fit in the registered observation model requires a common
per-image third-derivative cap of at least **0.0005954346 mm⁻²**.
A smooth correction attains unit scale for the first pair with a
cap below **0.008636510 mm⁻²** and a residual width below
**0.209839 mm**, inside the allowed **0.2273334 mm**. The first
pair's lower bound also applies to a simultaneous five-frame fit.
[Frozen bounds and witnesses](../../../../successors/gfrp-smooth-registration-v1/results/study.json)

The comparison uses cycles 163–452, the full 50–100 mm strip,
independent transverse shifts of up to 5 mm per frame, the
inherited coupon growth band, and the 25 µm reading allowance
per frame. The third derivative is that of an axial image
correction with respect to transverse position. Its bound is
shared as a ceiling across the two independent corrections.
[Method](../../../../successors/gfrp-smooth-registration-v1/README.md) ·
[Quadratic predecessor](gfrp-quadratic-registration-findings.md)

The lower certificate uses the fixed 55–95 mm substrip and
2,672 four-point stencils. The signed contrasts cancel
arbitrary quadratic corrections. Their contribution from
corrections with bounded third derivatives is limited by the
cubic moment of the stencil. The certificate covers all
relative shifts from −10 to +10 mm. The independent audit
checked 1,893 contrast pieces in 11 leaves and 108,606
cubic pieces across all 30 upper candidates.

The frozen two-average construction gave a feasible upper endpoint
of 0.093751 mm⁻² with residual width below 0.192633 mm. A post-capture
comparison added a third averaging pass to obtain smoother candidates.
It checked 33 trial corrections, of which 17 meet the residual
band. The best feasible candidate uses a box half-width of 1.75 mm
and transverse shifts of −1.640625 and −1.171875 mm. Two exact
implementations agree on the derivative and residual bounds across
its quartic pieces. Both constructions and the failed wider-box
candidates are retained in the verification receipt.

The lower endpoint is an exclusion certificate for the
stated observation model. The upper endpoint comes from
explicit smooth corrections checked between source knots.
The archive supplies no measured third-derivative limit for
the camera. Registration effects and physical crack-growth
mechanisms still require independent measurement.
[Verification](gfrp-smooth-registration-verification.json)

## Reproduce the verification

```sh
freeze=d96d2eeb84824ca23b7ff7325cca20ab9ac976eccd84008520a303fb2fc3493d
study=2a33ab45632acc68d6fc6f386005305e911beedf786a1e5c4478e4e51f97e60d
python3.12 -B tools/verify_smooth_registration_export.py --freeze-sha256 "$freeze" --study-sha256 "$study" \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
python3.12 -B tools/check_triple_box_registration.py --study-sha256 "$study"
```
