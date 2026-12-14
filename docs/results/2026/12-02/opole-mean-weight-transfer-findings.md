# Fitted mean-stress weights across withheld loading programmes

Putting mean stress inside each load coordinate gives **215 of
286** withheld failures two-sided life bounds. The corresponding
counts are **161** for amplitudes alone and **21** when amplitude
and mean stress are ordered separately. With the new rule,
154 of the 215 bounds include the recorded life. Each programme
is withheld in full and the common mean-stress weight is chosen
using other programmes of the same material.
[Publisher workbook](https://data.mendeley.com/datasets/spcvbphfdn/2) ·
[Earlier programme comparison](opole-censored-program-transfer-findings.md)

| Training order | 7075-T651 failures bounded | Lives inside | S355 failures bounded | Lives inside |
|---|---:|---:|---:|---:|
| Amplitudes | 92 | 64 | 69 | 50 |
| Amplitudes and means as separate coordinates | 18 | 18 | 3 | 3 |
| Mean weight with training runouts | 113 | 75 | 102 | 79 |
| Mean weight with training failures only | 113 | 79 | 101 | 77 |

Against amplitudes alone, the new rule with runouts adds
two-sided support for 70 failures and loses it for 16. The
same **145** failures have bounds under both rules. On those
failures, the new rule covers **105** observed lives versus
**106** with amplitudes. The ratio of upper to lower life
bound is smaller for **126** and larger for 19. The higher
pooled number of lives contained therefore comes with a
change in which tests are bounded, and almost unchanged
coverage on the matching cases.

The fit conserves all 14 runouts and uses only their observed
lower bounds. Removing training runouts changes the selected
coefficient in 20 of 23 programmes. Across all coefficients
that attain the same training optimum, 199 failure tests
remain two-sided with runouts included and 125 are contained
at every optimum. With failures-only training, the analogous
counts are 207 and 136. These are sensitivity results for
the training tie rule and censoring treatment.

The independent audit rebuilt 11,487 ordered-pair intervals,
checked 46 training roles, 1,200 forecasts and 3,386 support
cells, and verified 1,737 toy cases. Python 3.11 reproduced
the result byte for byte and Python 3.12 audited it in a
network-denied Gitless export. The native tests, frozen
replays, analyses, Decimal accounting, FND-01 validation
and native source export passed as well.

The first capture failed at JSON serialization of the exact
fractions. Version 1.0.1 preserves that failure and writes
the calculated values as rational strings. Both versions use
the same frozen calculation and archive. These are retrospective
results for the workbook’s 20% stiffness-loss endpoint. The
chosen coefficients and life bounds require validation on
additional lots and installed components.
[First capture failure](../../../../successors/opole-mean-weight-transfer-v1/results/capture-failure.json) ·
[Corrected capture](../../../../successors/opole-mean-weight-transfer-v1.0.1/results/study.json) ·
[Verification](opole-mean-weight-transfer-verification.json)

## Reproduce the verification

```sh
python3.12 -B tools/verify_opole_mean_weight_export.py \
  --freeze-sha256 2ea4b8944a87f9e319c31fe63d202bb615890fff23042a20e34ccee0c403067f \
  --study-sha256 ba4c9dd9e31ec92a661d51300ddf6d6dd6538a5b2b807eb700ff9c1dc574e2aa \
  --replay-python python3.11 --audit-python python3.12
```
