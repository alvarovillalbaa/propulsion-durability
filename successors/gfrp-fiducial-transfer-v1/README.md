# Held-out optical registration for the threshold-setting GFRP frames

The [exported-grid study](../gfrp-exported-grid-v1/README.md)
identifies two late frames that bound the common growth-law
fit. This study uses those four photographs, counting each
specimen's own reference image, from Carreras et al.'s
Appendix B archive. DEM_03 uses cycle 0 and 600,366.
DEM_04 uses cycle 465 and 670,578. Publisher hashes verify
the four native images and lossless 8-bit checkerboard crops
are retained. The classification crops and thresholds were
selected by checking complete component detection before any
registration residuals were calculated.
[Publisher data, CC BY 4.0](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

For each retained gray threshold, map the 27 dark-square
centroids to their nominal checker positions. Fit an affine
map or a projective map independently for each photograph.
The projective fit minimizes algebraic least-squares residual
with its bottom-right matrix coefficient set to one. The
reported residuals use the actual projective division.
Use either three interleaved rows or the last three rows as
holdout, with the other six rows for fitting. The second split
tests extrapolation within the checker pattern. Report absolute
holdout residuals relative to the nominal checker and the
change in each marker's residual between the two frames.

Units are checker-square pitches. Column errors are transverse
and row errors approximately axial in these raw views. The
paired row residual can be compared dimensionally with the
earlier processed-coordinate threshold only if the physical
square pitch and axial alignment are known. The calculation
records the physical pitch at which the largest paired row
residual would equal that threshold. The check is local to
the reference pattern. It does not bound residuals on the
crack front or re-estimate the publisher's optical correction.
[Experimental method](https://doi.org/10.1016/j.compositesb.2023.110529)

The offline study uses the cropped pixels. To regenerate the
exact cropped bytes from publisher PNGs, place them in folders
named `DEM_03` and `DEM_04` under a supplied directory and run
`extract_crops.py` with that directory and an empty output
directory. It verifies the full image hashes before cropping.
