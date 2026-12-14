# Bounded trial-budget correction

The [original frozen protocol](../whole-history-fit-v1/protocol.json) and
[first failure](../whole-history-fit-v1/results/first-failure-primary-capture.json)
remain unchanged. The full primary computation reached serialization but
Python refused an exact Fraction with more than 4,300 decimal digits. It wrote
no study or lower-proof payload. This is a failed computational outcome, not a
scientific acceptance or evidence that any source case was incompatible.

Version 1.0.1 changes only the trial error-budget schedule: round each proposed
budget down to an authored 1/64 cycle grid before calling the oracle. Without
this, every rational witness may contribute a new denominator to the next
bisection budget. The grid is finer than the unchanged one-cycle stopping gap
and prevents that recursive growth. Each lower bound still requires an actual
whole-domain exclusion, and every upper bound still requires a finite witness.
No source row, model family, tolerance, arithmetic precision, cap, censoring
rule or interpreter integer-string limit changes.

One additional source-free control checks a proposed budget containing a
5,001-digit denominator without stringifying it. The successor keeps the
original 30 controls, uses exclusive outcomes and pins every original frozen
file and the first failure. It is a correction after an executed matrix, with
the same exposed source cases; no fresh confirmation is claimed.
