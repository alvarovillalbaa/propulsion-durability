# Mean stress and fatigue-life ordering in the Opole coupon tests

Among the 155 archived 7075‑T651 tests, a model ordered by the
two stress amplitudes alone needs a worst-case life discrepancy of
**8.549×**. Admitting both mean-stress components lowers the
smallest attainable factor to **1.648×**. For 145 S355 tests the
same comparison is **7.179×** to **2.999×**. The factors multiply
or divide the recorded cycles. Each is exact before display rounding
and attained within its declared order model.
[Publisher dataset and license](https://data.mendeley.com/datasets/spcvbphfdn/2) ·
[Method](../../../../successors/opole-multiaxial-order-v1/README.md)

| Coordinates used to order the pooled tests | S355 factor | 7075‑T651 factor | Minimum incompatible rows at 2×, S355 / 7075‑T651 |
|---|---:|---:|---:|
| von Mises amplitude | 11.780 | 8.549 | 34 / 35 |
| Axial and shear amplitudes | 7.179 | 8.549 | 19 / 18 |
| Separate amplitudes and mean axial stress | 2.999 | 8.549 | 4 / 4 |
| Separate amplitudes and mean shear stress | 3.548 | 5.517 | 9 / 12 |
| Separate amplitudes and both means | 2.999 | 1.648 | 2 / 0 |

The largest aluminum amplitude-only conflict compares worksheet
rows 31 and 118. The nominal torsion amplitude is about 161 MPa
in the 511,593-cycle fully reversed test and 144 MPa in the
7,000-cycle test with about 144 MPa of mean shear stress. Sorting
by amplitude alone forces the predicted lives into the opposite
order. The 37 aluminum torsion tests need a factor of **1.210**
once allowed to depend on mean shear. The same change reduces
the 36 steel torsion tests from **2.352** to **1.530**.

The remaining S355 worst case compares rows 88 and 87, both
fully reversed. Both amplitudes are slightly higher in row 88,
which stopped at 10 million cycles without the recorded event.
Row 87 reached the stiffness-loss criterion at 1,111,792 cycles.
The runout acts as a lower bound and still forces a factor of
about 2.999. The accompanying chain and subset certificates
show that at least two S355 records conflict with the pooled
2× band even with both mean stresses represented. The numeric
results keep all five steel and nine aluminum runouts.
[Exact results by material and loading type](../../../../successors/opole-multiaxial-order-v1/results/study.json)

Keeping the magnitudes of 21 near-zero signed axial readings
instead of rounding them to zero gives the same pooled factors
and the same minimum incompatible counts. The original workbook
also contains one fractional cycle entry, which the reader
retains at the stored precision. The recorded failure
endpoint is a 20% stiffness loss. The results constrain
retrospective ordering rules and leave specimen variability,
causation and component-life transfer open.
[Published experimental method](https://www.mdpi.com/1996-1944/13/7/1587#sec4-materials-13-01587)

The source workbook matches the publisher's SHA-256. A separate
XML reader and certificate audit checked 300 rows, 116,991 ordered
pairs, 52 minimax certificates and 104 fixed-factor certificates.
The result replayed byte for byte under Python 3.11 in a read-only
Gitless stage and the audit passed under Python 3.12.
[Verification](opole-multiaxial-order-verification.json)

The repository's 17 unit tests, pilot and main replays, independent
Decimal ledger and native source export also passed. The existing
FND-01 validator checked 15 native envelopes, their linked bundle
and three tamper refusals.

```sh
python3.12 -B tools/verify_opole_multiaxial_export.py \
  --freeze-sha256 642a02eb92e4c5a349ad83c41668ab7bc5b10a429ab171d0eacfdaf7e55d5244 \
  --study-sha256 e051f22b6c577f5b4b6c70de89d28649ed353882fd791ae5ff91dd50ac49639b \
  --replay-python python3.11 --audit-python python3.12
```
