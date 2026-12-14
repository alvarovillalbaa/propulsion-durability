# Placement error in three-point delamination-front readings

Can a three-site design fitted on one fatigue load schedule still capture
the leading crack extension on the other schedule when its readings move
laterally? Use the same 24 processed Appendix B GFRP profiles and specimen
groups as the [nominal placement study](../crack-front-probes-v1/README.md).
These are optical measurements from three demonstrators.
[Carreras et al., dataset version 2, CC BY 4.0](https://doi.org/10.17632/vbs8kbv9wt.2).

The allowed displacement radius is 0, 1, 2.5 or 5 mm. The primary
comparison uses half the 5 mm candidate pitch. Every layout keeps the
nominal center site. Admit only grid sites whose entire largest
displacement interval lies in the common 0–145 mm span. Three arms use
fixed fractional sites, the previous nominal donor fit, or a new robust
donor fit at the stated radius. The robust fit uses only its donor fronts
and inherits the exact maximum-miss, then mean-miss and coordinate
tie-breaks. Score all arms on whole held-out schedule groups.

The reference peak is the maximum of the processed piecewise-affine
profile over the established span. Under independently movable sites, the
smallest attainable maximum reading is the largest of the three site
minima. All three minima can be attained together by selecting an offset
for each site. Audit each site minimum over the continuous displacement
interval using its endpoints and every interior source knot. Optimize this
criterion by enumerating the anchored layouts and verify the optimum by
threshold coverage. The cases can choose their worst offsets separately.

Under a common alignment offset, all three sites move by the same signed
distance. On a segment between consecutive shifted source knots, the
maximum reading is the upper envelope of three affine functions. Its
minimum occurs at a segment endpoint or a pairwise line intersection.
The audit checks the attaining offset and rules out a common offset
where all three readings are strictly lower. Both calculations cover a
continuous interval of offsets and use exact rational arithmetic.

A known uniform additive reading-error bound of ±e mm along the extension
direction increases each arm's worst under-reading by exactly e, by allowing
all three readings to drop by e. Include the example e = 0.1 mm at the
primary radius. The reference peak is held fixed. These millimetre allowances
are sensitivity inputs. The model leaves errors in the reference optical
profile, real mounting tolerances, correlation of displacement across
checkpoints and performance on new specimens open.

```sh
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```
