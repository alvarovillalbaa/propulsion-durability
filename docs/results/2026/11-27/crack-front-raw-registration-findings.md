# Reference-pattern motion in the original DEM_02 images

From cycle 682 to 932, the median horizontal motion of the
calibration squares is **+0.325 to +0.334 px** across the three
registered gray thresholds. Each of the 27 squares moves right
by between **0.190 and 0.472 px**, with endpoints rounded outward.
All vertical displacements lie between −0.136 and +0.168 px.
These ranges describe the reference pattern in the original
50 N·m specimen photographs. [Publisher archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Gray threshold | Median horizontal shift | Largest held-out translation error | Largest held-out affine error |
| --- | ---: | ---: | ---: |
| 36 | +0.334 px | 0.137 px | 0.151 px |
| 40 | +0.325 px | 0.152 px | 0.143 px |
| 44 | +0.327 px | 0.154 px | 0.178 px |

Each model uses the same six checker rows for fitting and the
same three rows for evaluation. The affine fit improves the
maximum held-out component error in 34 of 45 pair-threshold
comparisons. Across all comparisons, the largest held-out
component error is approximately 0.428 px for translation and
0.248 px for affine displacement. From the zero-cycle reference
to cycle 310,002, the median motion at threshold 40 is
**+11.13 px horizontally and +53.32 px vertically**.
[Pixel measurements](../../../../successors/crack-front-raw-registration-v1/results/study.json)

The audit recomputes component areas and centroids using independent
scanline unions and checks the exact affine normal equations.
The macOS system decoder independently returns identical pixels in all
nine checkerboard crops.
The authors report registering the images to a specimen-mounted
pattern. The raw marker motion measures local projected motion
before such correction. Its relation to the earlier modeled
1.874 mm threshold requires a specimen-plane scale, calibration
away from the pattern and an estimate of residual error in the
registered fronts. [Experimental method](https://doi.org/10.1016/j.compositesb.2023.110529) ·
[Earlier processed-coordinate bound](crack-front-lateral-speed-findings.md)

[Frozen method](../../../../successors/crack-front-raw-registration-v1/README.md) ·
[Original image provenance](../../../../successors/crack-front-raw-registration-v1/acquisition.json)
