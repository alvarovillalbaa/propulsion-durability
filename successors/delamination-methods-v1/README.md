# Published methods and retained observations

Last updated: 2026-11-20

This additive review reads selected methods and test-matrix sections of the
public author preprint associated with the admitted glass/epoxy data. It checks
the printed 26-block schedule against every numeric observation and compares
the reported image resolution with conditional coordinate-order requirements.
The earlier studies and their source-review limits remain frozen.

Read [protocol](protocol.json), [method transcription](methods.json),
[first schedule](schedule.json), [second typed schedule](schedule-second.tsv),
[reference and access limits](reference.md), [source binding](source-binding.json)
and [freeze](freeze.json). The [report](results/study.json) carries complete
paths and all planned/absent slots; the [audit](results/audit.json) reparses every
source cell. See [findings](../../docs/results/2026/11-20/delamination-methods-findings.md).

```sh
python3 -B -m unittest discover -s successors/delamination-methods-v1/tests/unit
python3 -B successors/delamination-methods-v1/study.py replay --freeze-sha256 HASH --study-sha256 HASH
python3 -B successors/delamination-methods-v1/audit.py replay --freeze-sha256 HASH --study-sha256 HASH --audit-sha256 HASH
```

One assessor read selected preprint text through the web extractor. There is
no locally authenticated PDF, publisher-version comparison, independent human
review or raw-image audit. Resolution is not a calibrated error bound. Nominal
load conversions and cycle-axis consistency do not identify actual loading,
physical switch times, fatigue laws or specimen life. The reported fixture-wire
stop of DEM02 creates no specimen-failure label or operating authority.
