# Nominal-width check on the GFRP checker scale

The [held-out fiducial study](../gfrp-fiducial-transfer-v1/README.md)
measured local paired residuals in checker-square pitches. Here the
150 mm design width in Carreras et al., §3.2 and Fig. 5, provides a
conditional physical scale. Use the same four original photos and all
their frozen affine and projective maps. The benchmark does not give a
surveyed width for each image or a measured square pitch.
[Article](https://doi.org/10.1016/j.compositesb.2023.110529)

The registered narrow windows contain the visible plate edges below
the checker. Four raw scanlines are retained across the same strip in
each photograph. The windows and scanlines were selected by inspecting
edge contrast before doing any width conversion. A lower scanline was
left out at design time because a background feature competed for the
right edge of the DEM_03 reference. The three horizontal averaging
stencils use five raw rows around each scanline. Select the strongest
positive transition on the left and strongest negative transition on
the right, using the midpoint of tied maxima. Crops preserve the
original image bytes at those locations.
[Publisher images, CC BY 4.0](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

Map both edge polylines into checker units and interpolate at the
three registered fractions of their overlapping axial extent. At one
such row the horizontal gap is D. If the measured right edge has a
maximum absolute slope M in checker coordinates, the Euclidean
distance to that polyline lies between D divided by sqrt(1+M²) and D.
The lower inequality follows from the Lipschitz bound in the vertical
coordinate and Cauchy–Schwarz. This encloses the orthogonal width
estimated from the projected edges without forcing them to be
parallel. Divide the nominal width by those bounds and round outwards
to the registered precision. Retain the full observed sensitivity
range across frames, fits, thresholds, scanline sections and stencils.

Multiply the inherited maximum paired projective row residual by the
whole nominal-width pitch range for the corresponding specimen. The
converted quantity concerns the local checker. A physical comparison
to the crack-front threshold requires the thickness and planarity
assumptions of the rectification, the nominal width, and alignment
between the checker row axis and the propagation direction. The
experiment supplies no direct residual measured on the crack front.
