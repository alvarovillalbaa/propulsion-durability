# Mean stress as part of each loading coordinate

The [withheld-programme study](../opole-censored-program-transfer-v1/README.md)
keeps amplitude and mean stress separate. Here the two order
coordinates are axial amplitude plus `λ` times axial mean,
and shear amplitude plus `λ` times shear mean. On the admitted
nonnegative-mean rows, `λ` ranges from the original amplitudes
to the two component peaks. The same coefficient is used in
both modes inside a fold. The model preserves the original
axial near-zero convention and the same stress-only programme
roster. [Publisher workbook](https://data.mendeley.com/datasets/spcvbphfdn/2)

A pair changes order only at a root of a linear coordinate
difference. For each training pair where the higher-loaded
observation has a longer recorded life than a lower-loaded
failure, the two stresses are comparable on one closed
coefficient interval. The ratio of their recorded lives
is the required squared observation-discrepancy factor there.
Runouts provide lower bounds and can therefore occur on the
longer-life side. They supply no upper bounds.

For a candidate factor, merge all closed intervals whose
requirements exceed the candidate. Their complement is the
exact set of feasible coefficients. The minimum over the
finite observed ratios gives the training optimum. The
midpoint of the widest optimal interval is a deterministic
fit. The audit derives these intervals with a separate
counting sweep that distinguishes singleton knots from the
adjacent open regions. Both methods preserve equality at a
stress crossing.

The forecasts use only training lives and the withheld
stresses. The report scores the midpoint fit and also checks
whether every training-optimal coefficient gives two-sided
support or preserves observed-life and stop compatibility.
The latter checks use the held-out events only after fitting.
The estimate concerns the archive’s 20% stiffness-loss endpoint
under the tested in-phase bending and torsion loads.
[Published experimental method](https://www.mdpi.com/1996-1944/13/7/1587#sec4-materials-13-01587)
