# One smooth correction and reading function per DEM_02 frame

The five frames are compared on the full 50–100 mm strip, at unit
axial scale. The predecessor's four-point lower certificate is
applied to all ten frame pairs at their own cycle separations.
Every joint fit must satisfy all of these pair exclusions.

For an upper witness, write `F_i` for the transversely shifted
frame and `S` for the common triple-box smoothing operator.
Its linear endpoint continuation also commutes with differences.
The image corrections may be `S(F_i) - G - c_i`, where `G` is a
common gauge and `c_i` a constant. Choose `G'''` as the pointwise
midpoint of the maximum and minimum of the five `S(F_i)'''` and
integrate three times with zero initial conditions. The largest
per-image third derivative is then half the largest pair difference.
It is certified on the entire strip.

Let `R_i = F_i - S(F_i)`. For every earlier/later pair, compute
an envelope `[l_ij, u_ij]` for `R_j - R_i`. Let `B` be the
coupon rate width, `e` the reading allowance, and `n_i` the
cycle count. Constants satisfying

```text
-2e - l_ij <= c_j - c_i <= (n_j - n_i) B + 2e - u_ij
```

permit one corrected reading per frame at each transverse
position. To see this, write `Y_i=R_i+c_i+G` and take

```text
Z_i = max_j(Y_j - e + min(0, (n_i - n_j) B)).
```

The pair inequalities place each `Z_i` within `e` of `Y_i`.
Each term in the maximum is nondecreasing with slope between
zero and `B` in cycle count, so successive differences of the
maxima obey the same limits. The lower coupon rate can be added
back as an affine function of cycle count, as in the predecessor.
This construction reuses the same `Z_i` in both adjacent intervals.

The graph solver either supplies constants or gives a negative
cycle. A negative cycle using exact sampled extrema excludes
that template on the continuous strip. One using conservative
full-strip envelopes leaves that candidate unresolved. The
independent audit checks the retained cycle or all ten witness
inequalities. The fit allows independent axial correction functions
in the five images, with no measured lens calibration.

Run `run_joint.py seal` and then `capture` with the printed
freeze digest. Pass the study digest too for `replay` and `audit`.
