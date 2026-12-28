# Separate axial and shear mean-stress weights

In the pinned [common-weight comparison](../opole-mean-weight-transfer-v1/README.md),
axial and shear mean stress enter their own load coordinates with the same
coefficient. This successor allows separate weights in `[0, 1]`, fits within
each material and holds out the same complete loading programmes. Observed
stops enter as lower bounds. All 300 tests come from the [Opole workbook](https://data.mendeley.com/datasets/spcvbphfdn/2).

A training pair orders its two stresses on a closed rectangle in the weight
square. If the more heavily loaded test has a longer observed life or stop
than the less heavily loaded failure, the ratio of those two lives is the
squared discrepancy factor required on that rectangle. For any proposed
factor, the training fit is possible on exactly the complement of the
rectangles imposing a higher ratio. The finite set of ratios and exact
point and interval checks, including where stresses are equal, give the
minimum. A separate worksheet parser and rectangle-coverage calculation
verify the square and the selected point.

The fit retains the previous coefficient on both axes if that point is
already optimal. A strict improvement uses the midpoint of the largest-area
feasible rectangle in the axial partition defined by adverse rectangle edges.
Each knot is checked separately from the gaps beside it. Ties use the sum
of widths and then the lowest axial and shear lower edges. This selection
uses only training tests. The forecast stage uses the training life anchors
at that selected point and receives withheld life or censoring only for
scoring. Its interval describes the archive's specimen endpoint. Independent
lots and component-level fatigue remain outside the observed domain.
