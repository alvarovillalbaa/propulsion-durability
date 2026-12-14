# Transverse registration in the processed DEM_02 photographs

The publisher supplies eight RGB photographs with a red line drawn
over the detected fronts. This successor links each photograph to
its same-cycle coordinate file and to the prior raw-image study.
[Publisher archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Raw photographs](../crack-front-raw-registration-v1/README.md)

The processed images have one raster row per transverse observation.
Derive the nominal row spacing in millimetres from the two endpoints
of each CSV. Measure the departure from a uniform grid. Read every red
run and compare its midpoint with the tabulated axial extension at that
row. Estimate one horizontal intercept per image using the median
pointwise intercept, using the transverse scale for axial plotting as a
testable rendering assumption. Calculate both row orientations.

For the critical pair from cycle 682 to 932, use a fixed 4-by-5 grid
of texture windows to the left of the drawn front. Require grayscale
over the full tested search region. Try every integer displacement
within ±12 columns and ±24 rows, in both frame orders. Each window uses
two disjoint sampling lattices. Measure squared positive Pearson
correlation, retaining every translation at or above 0.90 and within
0.02 of the best score. The earlier modeled threshold is converted to
processed raster rows using the CSV scale. An empty candidate set
remains unresolved.

This study measures local texture agreement across the two processed
photographs in the sampled regions. Periodic features, illumination,
deformation and the fixed translation family affect the match.
The nominal row scale describes the publisher's plotted coordinates.
The match does not establish an error bound on the physical crack
front, the image transformation away from these windows or the
remaining uncertainty in red-line extraction. Format review used the
image dimensions, one rendered overlay and the literal CSV grid before
freezing the numeric comparison.
