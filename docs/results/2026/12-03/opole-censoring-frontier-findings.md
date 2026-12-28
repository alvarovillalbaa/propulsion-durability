# Observed runouts change the fatigue-life order frontier

For S355, with both stress amplitudes and both mean stresses represented,
fitting every recorded test requires a **2.999×** life factor when the band
also relaxes the runout lower bound. Requiring life to reach every measured
stop raises the factor to **8.994×**. At a fixed factor of 3, two S355
failures must be omitted from any compatible subset under the recorded-stop
rule. For 7075-T651 with both mean stresses, the complete subset frontier
is identical under all three censoring rules. Its all-record factor is
**1.648×**. [Exact frontier and specimen certificates](../../../../successors/opole-censoring-frontier-v1/results/study.json)

## Minimum omissions and all-record factors

Each omission is a mathematical requirement for the specified ordering
and factor. The archived source retains all 300 records, including 14
runouts. Under either mandatory rule, only failures can be omitted from
the compatible subset. Factors in the last column multiply and divide a
failure's reported cycle count. Values are rounded for display.

| Material | Load coordinates | Runout rule | Omissions at 2× | Omissions at 3× | Smallest all-record factor |
|---|---|---|---:|---:|---:|
| S355 | Amplitudes | Optional, with allowance | 19 | 8 | 7.179 |
| S355 | Amplitudes | Mandatory, with allowance | 26 | 13 | 7.179 |
| S355 | Amplitudes | Mandatory, at recorded stops | 28 | 19 | 51.545 |
| S355 | Amplitudes and means | Optional, with allowance | 2 | 0 | 2.999 |
| S355 | Amplitudes and means | Mandatory, with allowance | 3 | 0 | 2.999 |
| S355 | Amplitudes and means | Mandatory, at recorded stops | 3 | 2 | 8.994 |
| 7075-T651 | Amplitudes | Optional, with allowance | 18 | 11 | 8.549 |
| 7075-T651 | Amplitudes | Mandatory, with allowance | 20 | 13 | 8.549 |
| 7075-T651 | Amplitudes | Mandatory, at recorded stops | 20 | 16 | 30.439 |
| 7075-T651 | Amplitudes and means | Optional, with allowance | 0 | 0 | 1.648 |
| 7075-T651 | Amplitudes and means | Mandatory, with allowance | 0 | 0 | 1.648 |
| 7075-T651 | Amplitudes and means | Mandatory, at recorded stops | 0 | 0 | 1.648 |

## What sets the steel limit

S355 worksheet row 88 has higher axial and shear amplitudes than row 87,
with both mean stresses zero in each test. The greater-load specimen
survived to its 10,000,000-cycle stop. The lower-load specimen reached the
stiffness-loss criterion at 1,111,792 cycles. With the stop imposed,
the order requires at least 10,000,000 modeled cycles at the lower load.
That failure is compatible only when its upper endpoint reaches the stop,
at a life factor of at least `10,000,000 / 1,111,792`. With allowance on
the runout, the required factor for the pair is the square root of the
same ratio. The full-record certificate attains both bounds.

At 3×, the mandatory recorded stop forces out rows 79 and 87. The
other 143 steel records have a joint life assignment under the full
four-coordinate order. A single omission still needs a factor of
4.393×. Two omissions need 2.140×. These results cover the entire factor
axis, including exact transition points and the original 2× and 3×
comparisons. [Method](../../../../successors/opole-censoring-frontier-v1/README.md)

The independent implementation reconstructed 90,100 ordered source-pair
checks and verified 729 exact plateaus and 20,179 conflict-chain edges.
Python 3.11 reproduced the frozen result byte for byte and Python 3.12
passed the separate audit in a network-denied Gitless export.
[Verification](opole-censoring-frontier-verification.json)

The native source export passed the synthetic replay, analysis, unit
suite and independent ledger verification. The existing FND-01
validator also checked all 15 native envelopes, their linked bundle
and three tamper refusals.

These are coupon results from a single campaign. The failure label is a
20% stiffness loss. The archived stops bound observed survival, and the
specimen's eventual failure remains unobserved. Scatter distributions,
independent campaign transfer and installed-part fatigue life remain
unverified. [Publisher dataset](https://data.mendeley.com/datasets/spcvbphfdn/2) ·
[Experimental method](https://www.mdpi.com/1996-1944/13/7/1587#sec4-materials-13-01587)
