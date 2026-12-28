# Corrected audit of the GFRP tilt study

This successor fixes the audit reader of the static-tilt study. The reader
now splits case keys into three fields and retains fractions such as `1/4`
in the tilt field. It reproduces the original scientific capture byte for
byte. The sealed inputs, chronological orders, mathematical model and
reported objective are inherited from the original capture. The first
audit failure remains recorded in its original study directory.

A supplementary lower certificate uses the two published crossing pairs
indicated by the simultaneous optimum. It checks all four combinations
of putting one frame first or second in each pair. The source difference
of either pair is nonaffine, so even after arbitrary tilt and uniform
translation the two frames cannot represent tied times. Each of the four
strict-order combinations excludes a translation radius at or below the
original shared optimum. This gives the same lower bound even with
independent phase clocks and arbitrary temporal orders. The existing
simultaneous witness also attains any larger radius sufficiently close
to the open boundary. Its exact constructed radius is one nanometre above
the infimum.
