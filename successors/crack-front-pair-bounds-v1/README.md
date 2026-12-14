# Projected area-change bounds for all DEM_02 pairs

This extends the nominal [retreat study](../crack-front-area-retreat-v1/README.md)
to all 28 pairs of the same eight 50 N·m checkpoints. A pair spanning
n transitions allows n times the per-transition model retreat. Under
bounded drift it allows up to n times the successive camera drift, capped
by the overall box. The output contains exact rational interval endpoints
in mm², the applicable assumptions and the order of the checkpoints.
The producer uses the archive's exact projected areas for coverage checks.
The exchanged file contains the intervals and metadata.

Use the frozen protocol to replay or audit the evidence. A consumer
binds the receipt and payload hashes before deriving sequence inferences.
The pairwise hulls describe the stated optical model. Actual motion,
calibrated sensor accuracy and inspection decisions remain open.

```sh
python3.12 -B produce.py replay --freeze-sha256 <pin>
python3.12 -B audit_pairs.py --freeze-sha256 <pin>
```

[Protocol](protocol.json) · [Payload](results/pair-bounds.json) · [Verification](../../docs/results/2026/11-26/crack-front-pair-bounds-verification.json)
