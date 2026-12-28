# Fatigue intervals that account for all equally good fits

For S355, all training-optimal coefficient pairs provide two-sided
bounds on the same 42 of 140 withheld failures. The interval
enclosing every fit contains **41 of those 42 lives**, compared
with **35** for the selected pair. Its multiplicative width is
**5.52 times** the selected interval's at the median. On
7075-T651, the enclosing interval contains **81 of 99** lives
compared with **66**, and widens by a median factor of **1.45**.
The model uses only training tests and withheld stress coordinates
to construct intervals. [Opole fatigue workbook](https://data.mendeley.com/datasets/spcvbphfdn/2) ·
[Training-optimal weight analysis](opole-optimal-weight-sensitivity-findings.md)

| Material | Observed failures | Finite enclosing intervals | Lives inside enclosing / selected interval on that set | Nonempty agreement intervals | Lives inside agreement / selected interval on that set |
|---|---:|---:|---:|---:|---:|
| 7075-T651 | 146 | 99 | 81 / 66 | 83 | 44 / 61 |
| S355 | 140 | 42 | 41 / 35 | 27 | 21 / 24 |

Width is upper life divided by lower life. The reported medians
are calculated from per-test ratios of this width. The largest
envelope-to-selected width ratios are 61.38 in aluminum and
114.26 in S355. Taking the intersection instead leaves **16 of
99** aluminum and **15 of 42** steel cases with two-sided
support but no agreed life. The agreement rule issues an
interval only when all fits have both bounds and their
intersection is nonempty.

The unions are connected on this archive. In S355 worksheet
row 2, the strongest lower bound is about 533,830 cycles and
the strongest upper bound is about 216,108 cycles, so the
intersection is empty. The union still spans about 40,977 to
728,171 cycles. These endpoints use the same fitted
discrepancy factor. The same two aluminum runouts are excluded
by all fits and no S355 stop is excluded by all fits.
[Exact paired anchors and interval sets](../../../../successors/opole-optimal-intervals-v1/results/study.json)

The audit parsed all 300 tests independently and reconstructed
223,818 admissible coefficient cells. The count includes
both anchor directions even for withheld runouts, to make
the interval construction independent of the test outcome.
The Python 3.11 replay matched the first result and the Python
3.12 audit verified the paired anchors and endpoint partitions
without network access. The 17 native tests, frozen replay,
analysis, Decimal accounting and FND-01 validation passed.
[Frozen method](../../../../successors/opole-optimal-intervals-v1/README.md) ·
[Verification](opole-optimal-intervals-verification.json)

The results quantify the effect of coefficient ambiguity on
the workbook's 20% stiffness-loss endpoint. Calibration on
independent material lots and transfer to installed components
remain unverified.

## Reproduce the audit

```sh
python3.12 -B successors/opole-optimal-intervals-v1/run_optimal_intervals.py audit \
  --freeze-sha256 b65429f40b91244745f689eb281dcf3025ed482eb1ec20bbbd99cfae5b203556 \
  --study-sha256 442c8bfd4c43854d5d9bd1d9c0d83497ab99d7e8f4f988be3de3a7417630f36e
```
