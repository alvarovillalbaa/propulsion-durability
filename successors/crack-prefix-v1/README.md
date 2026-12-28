# Two-event crack timing comparison

The [protocol](protocol.json) and [derivation](reference.md) define a conditional
descriptive comparison on the already exposed [source intake](../reported-crack-growth-v1/README.md).
Both mathematical baselines receive only the reported0.1/0.2mm reach cycles.
All43rows,two arms and three later targets remain, including missing prefixes,
fracture-before-reach and lost outcomes. No native predictor is changed.

Arithmetic error bounds do not resolve the intake's independent-transcription,
acquisition-chronology or physical uncertainty gates. Later mechanism tags,
failure life and source fits never enter predictions. Source-exposed reuse is
not an untouched holdout or a qualified material/inspection-life model.

```sh
python3.11 -B study.py capture --freeze-sha256 FREEZE
python3.11 -B audit.py capture --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

All phases are offline and standard-library only. First results are exclusive;
scientific corrections require a successor version and deviation. No source
copy,installation,hardware,publication or operating authority is implied.
