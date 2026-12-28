# Registration sensitivity along the published GFRP crack front

The two threshold-setting frames appear as original photographs,
red-annotated processed images and numeric profiles in Carreras
et al.'s Appendix B archive. First verify the red trace against all
the corresponding exported profile rows. Use the full published
versioned PNGs and retain their original bytes.
[Publisher data, CC BY 4.0](https://data.mendeley.com/datasets/vbs8kbv9wt/2)
· [Experimental article](https://doi.org/10.1016/j.compositesb.2023.110529)

To locate the red pixels in the original photographs, match grayscale
texture at 24 registered locations per frame. The raw images are
rotated relative to the annotated view. Search a small native-pixel
window after that rotation using normalized cross-correlation. The
coarse search centers were selected by exploratory image matching
before the sensitivity calculation. Fit the annotated-to-raw
homography on 16 locations and test it on the other eight. If the
registered holdout criterion fails, preserve that result and leave
the crack-front comparison unresolved.

At each nominal transverse millimetre from 50 through 100 mm, use the
closest exported sample and its red center pixel. In the corresponding
raw neighbourhood, compare the six already frozen projective maps
for that photograph. The coordinate of each map in the axial
direction is linear-fractional. A positive denominator on the
two-pixel box around the location bounds that map by its four corner
values. Compare models there as well as after subtracting their
respective predictions at the 75 mm sample. The latter comparison
measures how much shape changes when a constant translation has
been removed. Convert these ranges with the previously retained
nominal-width checker scales.

The spread between registered maps measures sensitivity to the
calibration fits. The two-pixel box is a sensitivity around an
image correspondence. The red overlay and the exported profile
come from the same experiment and do not provide independent
crack truth. Model spread and the holdout discrepancies do not
give a physical error interval on the actual crack front.
