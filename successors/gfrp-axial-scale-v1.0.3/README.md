# Audit fractional shift coordinates in the axial-scale capture

The [complete numerical capture](../gfrp-axial-scale-v1.0.2/results/study.json)
and its basis certificates remain the source of every result. The first
independent audit refused some probe identifiers because their slash
separates coordinates and also appears in fractions.

Version 1.0.3 accepts a coordinate decoding only if it is canonical
and unique on the registered dyadic shift grid. It then runs the
original independent primal, dual and cover checks on those coordinates.
This is a correction to the audit reader. No fits or rectangles are
selected again.
