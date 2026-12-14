# Verify the published overlay axes

The [per-frame scale study](../crack-front-processed-registration-v1.0.1/README.md)
preserves the original red runs from all eight processed images.
Its overlay comparison assumed a positive axial scale and showed
millimetre-scale mismatches. After observing those residuals we
tested whether both axes were reversed. This follow-up registers all
four combinations of row order and axial sign. It derives one
median axial intercept per image from the red-run midpoint, using
the image's CSV row pitch. A residual smaller than 0.00001 mm is
an arithmetic check of agreement between the two digital exports.
It has no physical calibration role.
[Publisher archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

If the reversed axes pass in all eight frames, re-express the first
study's retained texture shifts in table coordinates. The table's
origin is the bottom raster row. A sample at row y in the first
image and row y+dy in the second has a computed transverse displacement
of `(height-1-y-dy) * pitch_after - (height-1-y) * pitch_before`.
This uses the same frame-specific row pitches and unaltered candidate
sets from the earlier study. Empty support stays unresolved.

The retained matches describe repeat observations of local texture in a
fixed set of windows. Agreement between overlays and their coordinate
tables verifies the reported coordinate convention. It leaves the
physical residual of the publisher's crack-front detection and
registration unresolved.
