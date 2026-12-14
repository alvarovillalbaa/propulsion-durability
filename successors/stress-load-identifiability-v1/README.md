# Nominal force inversion and stress-label identifiability

The same18 exposed6061 fatigue rows now support a distinct mechanics question:
which force histories would their reported stress coordinates imply, and what
relative force-reading accuracy separates the declared hypotheses? No new
machine log, specimen outcome, fatigue curve or material allowable is supplied.
The source's explicit mean-stress context remains visible; alternative labels
are counterfactual diagnostics rather than equally supported interpretations.

The [registered protocol](protocol.json) fixes R=0.1,Figure3 nominal gauge/grip
areas,three coordinate definitions,two authored metrology/rounding scenarios
and four force-reading budgets. All216 force boxes,72 identification cases and
288 separation checks are retained. See the [derivation](reference.md) for the
strict10% and1/21 nominal discrimination limits and their assumptions.

The canonical [source report](../../docs/references/sources/NASA-TP-20260001601.pdf)
is unchanged. The parent fits and two missing specimen outcomes remain intact.
Without actual force extrema and finished gauge dimensions, this study selects
no physical stress meaning. Its finite alternatives are not an exhaustive
model of machine dynamics,stress concentration,plasticity or physical error.

Standard-library commands,using existing Python3.11/3.12 without installation:

```sh
python3.12 -B -m unittest discover -s successors/stress-load-identifiability-v1/tests/unit
python3.12 -B successors/stress-load-identifiability-v1/study.py seal
python3.12 -B successors/stress-load-identifiability-v1/study.py capture --freeze-sha256 FREEZE
python3.12 -B successors/stress-load-identifiability-v1/study.py audit --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B successors/stress-load-identifiability-v1/study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B successors/stress-load-identifiability-v1/study.py audit-replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

Capture and audit are exclusive and externally hash-bound. Exact rational
outputs describe conditional mechanics and observation ambiguity; numerical
PASS does not establish source-label correctness or physical transfer to blades.
