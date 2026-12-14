# Leave-one-specimen-out transfer of GFRP coupon growth rates

The five measured double-cantilever-beam coupon histories accompany
Figure 7 of Carreras et al. The owner retains the exact public files
and the two author scripts for provenance. Pre-study review inspected
the source header, first rows, energy support and author settings
without scoring any specimen holdout. [Publisher archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Experimental method](https://doi.org/10.1016/j.compositesb.2023.110529)

Convert the reported plane-stress energy release rate from N/mm to
plane-strain J/m² with the archived script's multiplier
`1000 * (1 - 0.33²)`. Between 150 and 400 J/m², aggregate into
5 J/m² bins. Their left edges are inclusive and their right edges
exclusive except for the final upper endpoint. The common cohort
requires at least five measured rows per bin in every specimen.
This condition uses energy and row counts. Take the signed median
of the reported rates within each supported specimen/bin. Record
the nonpositive measurements and allow only positive medians in
logarithmic fits and scoring. Retain unsupported comparisons.

Use the bin center as the energy coordinate. Leave out each entire
specimen in turn. Fit a log-linear Paris-style power law to the
remaining bins with equal total weight per donor and with weight
proportional to the observed median rate. Compare both with the
median donor log rate in the corresponding bin. These arms use
the reported rate columns and the stated binning. The authors'
smoothed interpolation and plotted fit are distinct provenance.

Score absolute and signed log10 error, the largest multiplicative
error and the count within a factor of two. The pooled error is
the mean of whole-specimen errors. Also compare the held-out
observed rates against the donor range and calculate the smallest
multiplicative halfwidth containing all five positive medians at
a bin center. For a common prediction it is the square root of
the maximum-to-minimum rate ratio.

The analysis tests archived coupon transfer on the registered
energy support. The plotted output depends on the reported rate
extraction and the retrospective binning. Independent batches,
fiber bridging and geometry-specific transfer to the demonstrator
remain open. [Acquisition](acquisition.json)
