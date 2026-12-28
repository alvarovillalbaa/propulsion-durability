# Fatigue-life order frontiers with mandatory runouts

This retrospective calculation uses the [verified Opole workbook](../opole-multiaxial-order-v1/README.md)
and the same two-component amplitude order, with or without the two signed
mean stresses. It preserves the 0.01 MPa axial zero band, exact source cycle
values and all 300 specimen records, including 14 right-censored tests.
The recorded event is a 20% loss of stiffness in a coupon test.
[Publisher data](https://data.mendeley.com/datasets/spcvbphfdn/2) ·
[Experimental method](https://www.mdpi.com/1996-1944/13/7/1587#sec4-materials-13-01587)

For every real factor `r >= 1`, ask for the largest subset admitting a
life curve that is nonincreasing under componentwise load dominance.
An event at `N` supplies the interval `[N/r, rN]` in every arm. For a
right-censored stop at `S`, compare these treatments.

| Treatment | Required model life at the runout | Mandatory rows |
|---|---|---|
| Optional runouts | At least `S/r` | None |
| Mandatory runouts with allowance | At least `S/r` | All runouts |
| Mandatory runouts at recorded stops | At least `S` | All runouts |

The first arm recovers the earlier minimax and the two fixed-factor
counts. The second isolates the effect of retaining runouts in every
subset. The last requires the modeled life itself to reach each stop.
A stop remains a lower bound with no failure time assigned.

## Exact frontier and proof

A conflict exists when the life lower limit of a specimen at greater
load exceeds the upper limit of an event specimen at lower load.
Every such conflict must be absent in an admitted subset. The condition
is sufficient because assigning each admitted coordinate the maximum
lower endpoint among admitted dominating coordinates satisfies all
life intervals and all order relations. Equal coordinates take the
same value. In a mandatory arm, any event conflicting with a runout
is forced out. The remaining conflict relation is transitive, using
load dominance and the strict inequalities between life intervals.

Set `s = r²`. An event pair, or a runout with allowance opposed to
an event, changes its conflict status at `s = N_high/N_low`. A runout at
its recorded stop opposed to an event changes status at `s = (S/N_low)²`.
Each conflict clears at equality. All upper endpoints are those of
failures, so two runouts cannot conflict. The finite set of rational
changes covers the entire continuous factor axis. The computation
locates every increase in the largest compatible subset. For every
plateau it records a compatible subset at its first factor, then a
chain partition of the remaining conflicts just below its next factor.
Each nontrivial chain can contribute at most one row. Forced omissions
and the chain bound certify optimality throughout the plateau.

An independent XML reader reconstructs source stresses, all pair
thresholds and every certificate. The archived records are retained
even when a mathematical witness uses a subset. Subset compatibility
measures sensitivity of a deterministic order within this campaign.
Population coverage, service-load transfer, and material qualification
require separate evidence.
