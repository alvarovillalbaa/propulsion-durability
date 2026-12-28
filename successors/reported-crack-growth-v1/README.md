# Reported 2024-T3 crack-coordinate intake

This separate, source-exposed intake retains all 43 rows of NASA TN D-8224
Table I. Read the [protocol](protocol.json), [definitions](reference.md),
[normalized complete table](table-I.csv) and [retained source](source/NASA-TN-D-8224.pdf).
The [source acquisition](source/acquisition.json) binds the single direct GET.

All 215 reach slots and 172 adjacent intervals stay explicit, including fracture
before a reach, equipment data loss and unavailable observations. Reported life
lower bounds remain distinct from failure. Derived surface-coordinate secants
and retrospective life fractions do not fit a fatigue law or predict remaining
life. Source mechanism flags remain posthoc metadata, without causal feature
authority. No native predictor training, material/blade transfer or physical
qualification occurs.

```sh
python3.11 -B study.py capture --freeze-sha256 FREEZE
python3.11 -B audit.py capture --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

Scientific phases are offline and standard-library only. First outputs are
exclusive; corrections require successor versions. The two source transcriptions
share one visual assessor. The audit supplies separate arithmetic, not independent
physical source validation. Source export/fresh installation remain storage-gated.
