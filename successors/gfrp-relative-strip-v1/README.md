# Relative-shift certificate for a common axial scale

The [preceding analysis](../gfrp-common-scale-shifts-v1.0.1/README.md)
used rectangles in the early and late transverse shifts to bound the
common scale deviation. This successor removes one search dimension
from the lower certificate using a smaller strip.

Let the original comparison strip be `[L, R]` and the two independent
shifts be `a, b ∈ [−h, h]`. In the early image's coordinates,
`y = x + a`, its strip is `[L+a, R+a]`. All these strips contain
`[L+h, R−h]`. Restricting comparison to that intersection relaxes
the fit. On it, the difference between the late and early front is
`late(y+d) − early(y)`, with `d = b−a ∈ [−2h, 2h]`.
The arbitrary relative axial offset and tilt still represent all
affine functions in the new coordinate. The allowable width from the
cycle increment and reading corrections remains the same.

A normalized three-point contrast is a lower bound for the minimum
strip width between parallel lines. Keep one contrast from the
archived attaining shift and select another from the exact convex
hulls at each dyadic midpoint. Each contrast is affine in relative
shift between the translated source knots at its three ordinates.
On each piece, the minimum of the larger of the two affine values
occurs at an endpoint or their intersection. Evaluating these exact
rational candidates certifies a lower bound for every relative shift.

The radius `max(0, 1−B/W)` is monotone in strip width `W` for the
positive permitted width `B`. The lower certificate on the common
strip therefore transfers to the original pair and to all five
frames. The original feasible registration and scale for the five
frames supply the full-strip upper bound. Equality of those bounds
would prove both minima without optimizing over a five-dimensional
shift box. The fixed substrip has a separate reported bracket so any
gap caused by discarding the strip edges remains visible.
