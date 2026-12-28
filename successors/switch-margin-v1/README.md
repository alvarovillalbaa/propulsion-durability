# AE05 switch margins in delamination records

Version `ae05/switch-margin/1.0.0` quantifies the minimum uniform coordinate
allowance at four positive fractional margins for every source sharing case.
It also bounds the excess allowance for the entire margin interval from zero
to the midpoint constraint. Both original records retain all source rows
and censored or absent roles. [Proof](reference.md) · [Protocol](protocol.json) ·
[Findings](../../docs/results/2026/11-24/switch-margin-findings.md)

Run with Python 3.11 or 3.12 from this directory.

```sh
python3 -B -m unittest discover -s tests/unit
python3 -B run.py replay study --freeze-sha256 c97a48b8aa9ea37a299f61f67092d4375b0c063330ed950970e4a6bb295db521 --study-sha256 e63a9f0e46dddb5a1d468f556bf9554c084c2c04d0517f7ecfe66dbfdd77f391
python3 -B run.py replay audit --freeze-sha256 c97a48b8aa9ea37a299f61f67092d4375b0c063330ed950970e4a6bb295db521 --study-sha256 e63a9f0e46dddb5a1d468f556bf9554c084c2c04d0517f7ecfe66dbfdd77f391 --audit-sha256 3a56cfe64b7cdc2da44a32302e0d2e2a004f81b3cc21c1b52610ec51d0100922
```

The fitted switches are conditional on the reported cycle coordinates and
nominal load groups. Calibrated timing, actual loads and physical material
behavior remain open. [Verification](../../docs/results/2026/11-24/switch-margin-verification.json)
