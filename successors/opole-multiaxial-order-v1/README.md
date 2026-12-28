# Exact fatigue-life ordering in the Opole multiaxial tests

The study retains the original CC BY 4.0 workbook and checks its
SHA-256 against the publisher's version 2 file metadata. It uses
all 300 recorded test rows at their worksheet addresses, including
14 explicitly flagged runouts. Stress components are nominal MPa.
An event denotes the experimental stiffness-loss criterion of 20%.
The cells contain stored observations rather than formulas. A
pre-freeze reader check encountered fractional cycle entries.
The frozen method retains every cycle value as an exact decimal
rational, including those entries.
[Karolczuk, Kluger and Derda, dataset](https://data.mendeley.com/datasets/spcvbphfdn/2) ·
[Experimental protocol](https://www.mdpi.com/1996-1944/13/7/1587#sec4-materials-13-01587)

The five ordering rules use squared von Mises amplitude, the separate
axial and shear amplitudes, or those two separate amplitudes plus one
or both mean stresses. Increasing all included coordinates requires
the modeled life to stay constant or decrease. The separate coordinates
leave incomparable specimens unordered. The primary view regards
axial amplitude magnitudes at or below 0.01 MPa as zero, encompassing
21 tiny negative workbook entries on the aluminum nominal torsion
series. The pooled sensitivity keeps their absolute magnitudes.
The physical loading cohorts retain the primary zero convention.

For a symmetric factor r, a reported event at N admits model life in
[N/r, rN]. A runout at N admits [N/r, infinity), since the unknown
event may occur after the stop. Each ordered pair i, j with greater
load at i and an event at j requires r² at least Ni/Nj. These pair
conditions are sufficient on the observed coordinates. Assign each
row the maximum N of any row whose load dominates it, then divide
by r. This also supplies an attained whole-cohort certificate.

At factors two and three a conflict connects any pair violating the
corresponding bound. The directed conflict relation is transitive
because both load dominance and the strict life-ratio inequalities
are transitive. A disjoint chain decomposition proves an upper limit
on the number of rows that can coexist within the factor. A matching
antichain attains that limit. The result retains both certificates.
The minimum count of incompatible rows is a sensitivity measure.
Every row remains in the source and in the overall minimax calculation.

The order calculations are retrospective. They bound deterministic
curves on these reported tests. They do not measure probability of
failure or provide a qualified life prediction for a blade, motor
or mixed loading regime. Mean-stress comparisons retain differences
in specimen, frequency, input combinations and damage mechanism.
