# Repeated upsteps require a state beyond the two load labels

In the published glass-fibre-reinforced polymer cycle-mix tests,
the same nominal low-to-high transition produces different crack
extensions at the same number of cycles into the high block. The
earlier predictor uses just the two nominal loads and elapsed
cycles to produce one increment. The external traces give a
positive worst-error bound for that entire class, even if its
common prediction is chosen retrospectively at each query.
[Jensen et al. (2021), Table 1 and Figures 12a and 16a](https://doi.org/10.1016/j.compositesb.2021.109296) ·
[Frozen protocol](../../../../successors/repeated-upstep-v1/protocol.json)

The values below are minimum possible worst errors in millimetres.
Each reading permits ±0.02 mm around the vector line. The wider
reading also permits each curve to be read anywhere within ten
cycles of the nominal query.

| Published series | Cycle into high block | Represented blocks | All blocks, nominal cycle | Later blocks, nominal cycle | Later blocks, ±10 cycles |
| --- | ---: | ---: | ---: | ---: | ---: |
| CM-100 [b] | 75 | 8 | 0.402 | 0.192 | 0.066 |
| CM-200 | 75 | 6 | 0.219 | 0.062 | 0.000 |
| CM-200 | 175 | 6 | 0.392 | 0.125 | 0.049 |

Both longer-cycle and shorter-cycle schedules therefore contain
later blocks for which the reported curves remain separated under
the wider reading. At 75 cycles the CM-200 later traces admit a
common prediction with the wider reading. The minimum worst error
is zero at that query. No cross-specimen pooling enters these bounds.
[Exact rational bounds and attaining predictions](../../../../successors/repeated-upstep-v1/results/study.json)

The nominal low and high maximum bending moments were 10 and
15 N·m. The repeated high blocks lasted 100 cycles in CM-100
and 200 in CM-200, with nominal preceding low blocks of 10,000
and 20,000 cycles after the first transition. Removing block 1
reduces dependence on the different initial conditioning. The
result constrains the inputs a predictor needs for these plotted
trials. Which additional state best explains the divergence
remains open.

The observation is the published vector curve, digitized against
its own axis ticks. The ±0.02 mm and ±10 cycles are reading
sensitivities. The six CM-200 traces reappear in Figure 16a and
agree within 0.00021 mm at the registered queries. They count once
as observations. There are 14 distinct plotted traces from two
specimens. The audit reconstructs 96 reading intervals and 30
minimax results using exact affine segments and pairwise bounds.
The underlying measurement time series, independent lab transfer
and component lifetime remain unverified.
[Digitized traces](../../../../successors/repeated-upstep-v1/results/traces.json) ·
[Audit](../../../../successors/repeated-upstep-v1/results/audit.json) ·
[Verification](repeated-upstep-verification.json)
