# GFRP checker-map sensitivity at the archived crack front

After aligning all six checker maps at the same 75 mm reference on each
front, their largest axial disagreement across the 50–100 mm sample is
145.33–161.16 µm in DEM_03 and 208.47–233.21 µm in DEM_04. The largest
disagreement is at the 100 mm sample in both frames. A constant axial shift
between maps therefore leaves substantial differences in the sampled front
shape under the registered assumptions.

| Late frame | Red overlay rows matched to profile | Largest withheld raw-coordinate discrepancy | Maximum axial spread, µm | Maximum spread after 75 mm alignment, µm |
| --- | ---: | ---: | ---: | ---: |
| DEM_03 | 1,800 | 0.62015 px | 590.16–610.19 | 145.33–161.16 |
| DEM_04 | 1,831 | 0.75959 px | 911.99–952.66 | 208.47–233.21 |

The red overlay and exported axial values agree to within 0.000076
processed-image pixels in every row after reversing the transverse order
and applying each image's constant axial origin. Matching native image
texture gives 24 correspondences per frame. The homography uses 16 and
the table reports the largest absolute discrepancy over both coordinates
among the other eight. The coarse feature search centres were chosen from
exploratory image matching. The raw and annotated images and exported
profiles are alternate records of the same experiment. [Carreras et al.](https://doi.org/10.1016/j.compositesb.2023.110529) · [Versioned archive, CC BY 4.0](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

Both spreads are maxima over 51 sampled locations per front. Each pair of
maps evaluates the same possible raw position within the two-pixel box at
each location. The calculation propagates the earlier nominal-width pitch
interval and rounds the resulting bounds outward. The initial frozen
analysis bounded the maps separately and left the aligned lower bounds at
zero. The successor encloses the difference directly and removes that
loss of precision without changing the registered locations or maps.
[Initial protocol and result](../../../../successors/gfrp-front-projection-v1/README.md) · [Shared-location method](../../../../successors/gfrp-front-projection-v1.0.1/README.md) · [Exact results](../../../../successors/gfrp-front-projection-v1.0.1/results/study.json)

The lower bounds exceed the approximately 24 µm axial allowances from the
earlier compatibility study. That comparison shows sensitivity to the
choice of checker map at these locations. The intervals enclose model
spread under the adopted correspondence boxes and conditional width
conversion. The available archive supplies neither independent crack
coordinates nor a measured uncertainty model for the front, so the
magnitude of the physical calibration error remains unresolved.
[Prior local checker and scale comparison](gfrp-width-scale-findings.md)

Both versions replayed byte for byte with Python 3.11 in linked, Gitless
exports. Python 3.12 independently checked 3,631 overlay rows, 16 withheld
texture points and all 1,530 sample-by-map-pair enclosures. The export
processes rejected altered pins and all six isolation probes per process.
[Initial verification](gfrp-front-projection-initial-verification.json) · [Successor verification](gfrp-front-projection-verification.json)
