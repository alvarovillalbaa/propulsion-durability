# Durability evidence

## Questions and order

1. Which histories can be compared on the same observation window?
2. How sensitive are conclusions to missing or censored observations?

## Hypotheses

Working interpretation of the [study scope](../../../docs/provenance/AE-05-propulsion-durability.md). Censoring may alter apparent differences between histories.

## Reasoning

An unobserved endpoint cannot be counted as a confirmed failure or success.

## Method

Separate synthetic fixtures from reported observations and compare only matched windows with explicit censoring. Use the [recorded method or acceptance criteria](../../../docs/references/acceptance.md). This outline leaves the original protocols and thresholds unchanged.

## Evidence and status

See the [study record](../../../README.md) and [supporting references](../../../REFERENCES.md) for existing results. The synthetic indices cannot establish component lifetime. The next review should check the first question against the recorded assumptions before extending the comparison.

## Reproducibility

[Source layout v2](../../../successors/source-layout-v2/README.md) tests whether the publication can be recovered from this checkout. See the [replay procedure](../../runbooks/frozen-replay.md) before running historical commands.
