# Raw image motion in the DEM_02 fatigue archive

This study acquires nine original grayscale photographs of the
50 N·m GFRP demonstrator. The eight fatigue checkpoints match
the processed fronts in the
[lateral-rate study](../crack-front-lateral-speed-v1/README.md).
The additional reference is the publisher's zero-cycle image.
[CC BY 4.0 data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

The article describes registration using a reference pattern
attached to the specimen. In the raw images we identify the
27 dark squares of that pattern through connected components.
The same crop, area screen and gray thresholds are applied to
every frame. The design used visual location and component-count
checks before calculating any displacements. Marker identity
follows checker rows and alternating columns.
[Experimental method](https://doi.org/10.1016/j.compositesb.2023.110529)

For every adjacent fatigue pair and every reference-to-fatigue pair,
report the raw image x and y motions of corresponding squares.
Fit a coordinatewise median translation on six checker rows. Fit a
two-coordinate affine displacement from the same training rows.
The three remaining rows report the maximum absolute component error
for each fitted model. Report the direct bounds across all 27 square
centroid differences, including the critical cycle pair 682 to 932.
The gray thresholds describe segmentation sensitivity on the same
pixels.

All displacements are in raw image pixels. The checkerboard measures
relative projected motion near the pattern, including motion or
deformation of the specimen. Residual error in the publisher's
registered crack coordinates, the specimen-plane scale and motion
away from the pattern need additional measurements. The earlier
millimetre sensitivity bound remains a calculation on processed
coordinates.
