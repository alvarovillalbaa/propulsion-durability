# Withheld loading programmes expose the limits of fatigue-life bounds

Adding both mean stresses to the load order reduces the number
of withheld failures with **two-sided life bounds from 161 to 21
of 286**. On those same 21 failures, an amplitudes-only order
contains **13** observed lives and the mean-stress order contains
**all 21**. Tightening in-sample fit and retaining predictive
support across loading programmes are separate outcomes.
[Opole publisher workbook](https://data.mendeley.com/datasets/spcvbphfdn/2) ·
[Pooled ordering study](opole-multiaxial-order-findings.md)

| Material | Order coordinates | Failures with two-sided bounds | Observed lives inside those bounds |
|---|---|---:|---:|
| 7075-T651 | Cyclic amplitudes | 92 of 146 | 64 of 92 |
| 7075-T651 | Amplitudes and both means | 18 of 146 | 18 of 18 |
| S355 | Cyclic amplitudes | 69 of 140 | 50 of 69 |
| S355 | Amplitudes and both means | 3 of 140 | 3 of 3 |

The folds withhold whole programmes defined by bending, torsion,
or a nominal combined-load ratio and the stress ratio. The
amplitude-only order has enough comparable training loads to
bound more lives on both sides. With both means, none of the
14 withheld runouts has a finite upper limit against which to
check its observed stop. Both rules preserve the runouts as
right-censored tests.

Runouts affect two parts of the training model. At the same
trained discrepancy factor, retaining them raises the lower
bound on **30** withheld tests in the amplitude-only order
and on **zero** with both means. In the latter order, however,
retaining them increases the fitted discrepancy factor in
**10 of 11 S355 programmes**. Across those ten folds the same
10-million-cycle runout anchors the factor at **2.999×**.
Refitting with failures alone gives **2.140×** in nine of those
folds and **1.666×** in the remaining fold.
[Exact directional anchors and fold factors](../../../../successors/opole-censored-program-transfer-v1/results/study.json)

The source contains 300 coupon tests, including 14 runouts.
The independent XML audit checked 23 withheld programmes,
1,800 test roles and 138 joint programme bounds. It also checked
the bound logic against 1,296 exhaustive small cases. The
reference capture reproduced byte for byte in a Gitless
environment and the verifier rejected incorrect method and
outcome hashes. The native unit, replay, ledger and FND-01
checks passed.
[Method](../../../../successors/opole-censored-program-transfer-v1/README.md) ·
[Verification](opole-censored-program-transfer-verification.json)

The experimental endpoint is a 20% stiffness loss. The
comparison is retrospective across programmes in one
workbook. Population survival, additional material lots and
installed component life remain open.
[Published experimental method](https://www.mdpi.com/1996-1944/13/7/1587#sec4-materials-13-01587)

## Reproduce the verification

```sh
python3.12 -B tools/verify_opole_program_transfer_export.py \
  --freeze-sha256 29fa57a80749dd9fc348fc6453db87e37c9e42adbfa8ece24b27f2f9b35cb8da \
  --study-sha256 0fd0bdc9b1a41564ae7d3629b92889081f39d9c4a05b1b999f864e2a70535eb1 \
  --replay-python python3.11 --audit-python python3.12
```
