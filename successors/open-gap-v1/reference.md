# Strictly interior intersample transitions

This successor keeps the four accepted closed-gap ordered nominal-gamma
models and all their source points. It changes only the switch domain from
`[NL,NR]` to `(NL,NR)`, independently for each observed gap. It does not
restore the earlier integer or joint minimum-duration constraints.

For fitted endpoint coordinates YL,YR and rates vL,vR, write D=NR-NL>0.
Continuity requires `D min(vL,vR) <= YR-YL <= D max(vL,vR)`.
The two bridge slacks L,U are nonnegative and
`L+U=D abs(vR-vL)`. If rates differ, an interior switch is equivalent to
L>0 and U>0. If rates coincide, continuity gives L=U=0 and every interior
switch works. This exception prevents falsely rejecting equal-rate gaps.

Assign each sharing scope's sorted distinct gamma groups the positive
internal rates R=1,2,..., where v=R/1000. Set each record's first fitted
coordinate to zero and integrate each block and midpoint bridge. Let Es
be the exact maximum absolute residual over all source observations.
With z=beta+Es-yfirst, every LP variable is nonnegative. Distinct gamma
groups have strictly ordered rates and both gap slacks are positive.
Equal-gamma gaps have equal rates and permit a midpoint switch.

Let x* be any accepted closed optimum, with E*. For 0<epsilon<=1,
`x(epsilon)=(1-epsilon)x*+epsilon xs` is feasible in the original linear
observation corridors and rate-order cone. Bridge slacks are linear
because the gamma order fixes their orientation. Both become positive
on every distinct-gamma gap, and equal-gamma gaps remain continuous.
Its allowance is `E*+epsilon(Es-E*)`. Thus the open infimum equals E*.
For arbitrary delta>0 and Es>E*, choosing
`epsilon=min(1/2,delta/(Es-E*))` gives allowance at most E*+delta.
The finite epsilon grid illustrates this theorem; it does not replace it.

To decide attainment, use the accepted closed maximization LP
`max -E : Ax<=b, x>=0`, with dual y>=0, A^T y>=c and c_E=-1.
Every optimum has E=E*, every row with y_i>0 tight, and x_j=0 whenever
`(A^T y-c)_j>0`. These are exact equalities Gx=d on the entire optimal
face, not merely on the old selected primal.

Choose a bridge edge with positive y_i and its opposite row ell*x<=bq.
The stored certificate gives signed mu and nonnegative a such that
`ell=mu G-a`. Therefore its opposite slack is
`bq-ell*x=(bq-mu d)+a*x >= delta0`, with delta0>0.
One edge slack is zero and the opposite slack is positive at every closed
optimum. Hence their rates differ and the switch is necessarily an endpoint.
No strictly open fit attains E*. A single endpoint in one selected old
primal would not establish this result. Nonnegative variable terms a are
essential: the opposite slack need not be constant on the optimal face.

The independent auditor rebuilds each dual source row through the pinned
ancestor's lexical source reader, reconstructs the optimal-face equalities,
and checks the signed combination and its positive constant. It does not
run RREF, an optimizer or the new primary kernel. It separately reconstructs
all seven profiles at every original selected source row and every gap.
Exact replay additionally reproduces the primary certificate search.

Standard duality and complementary slackness are reviewed in
[MIT 6.854 Notes 12, section 6](https://courses.csail.mit.edu/6.854/21/Notes/n12-duality.html).
The density and bridge arguments above are local algebra. This is not a
claim of new physics, literature novelty, measured transition times,
material-law identification or empirical lifetime prediction.
