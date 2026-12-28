# Local cubic coefficients for the temporal drift witness

The [first spline study](../gfrp-optical-drift-spline-v1/README.md)
retains two numerical infeasibility reports. The successor uses local
polynomials on a 0.5 mm grid at the same two shifts. Equality constraints
match value, slope and curvature at neighboring interval endpoints.
The third-derivative rate bound uses each local cubic coefficient and
the elapsed cycles. This is a new finite template and numerical
parameterization on the same archived data.

The solver's numerical continuity is used only to propose the initial
quadratic and interval third derivatives. The exact evaluator integrates
those derivatives into a continuous value, slope and curvature, then
checks the full-strip residual bands for all ten pairs. A failed
numerical report supplies neither a physical exclusion nor a global
optimum. The previous attained full-strip witness stays available.
