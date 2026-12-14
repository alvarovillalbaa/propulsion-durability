# NASA source reconciliation, 2026-11-18

Primary source: [NASA/TP-20260001601](https://ntrs.nasa.gov/citations/20260001601),
*Fatigue Life of Flow-Formed Aluminum 2195 and 6061 Alloys*, March 2026,
DOI 10.64631/GJBM4158. The public canonical PDF is retained at
[docs/references/sources/NASA-TP-20260001601.pdf](../../docs/references/sources/NASA-TP-20260001601.pdf).
It has 29 pages, 1,746,502 bytes and SHA256
`9a74878a508f5431e855b6b024417ab4d04b2a43fc0135ca0384302bfd715545`.
The ordinary canonical HTTPS download matched the earlier recorded digest.
No authentication, alternate transport or header workaround was used.

The current assessor read the extracted relevant text and visually inspected
five complete Poppler page renders: PDF pages 11, 12, 16, 28 and 29 (zero-based
indices 10, 11, 15, 27 and 28; printed pages 4, 5, 9, 21 and 22). This is an
additional source review, not an additional experiment or independent laboratory
audit. All eighteen ordered stress/cycle tokens, orientations and absent stars
agree with the frozen transcription. Row locators still denote table positions.

| Question | What the inspected source establishes | Remaining limitation |
|---|---|---|
| Stress identity | Section 2.3 and Table 1 declare a mean-stress context, R=0.1 and 5 Hz. Table 2 and Figure 8 use a generic stress label. | No machine minimum/maximum load records or explicit Table 2 conversion are supplied. Preserve the reported coordinate and declared context; do not independently certify it as mechanical mean, maximum or amplitude. |
| Campaign denominator | Table 1 lists 10 coupons in each 6061 orientation; Table 2 contains 10 axial and 8 circumferential rows. | The two absent identities, outcomes and omission reasons are not supplied. They cannot be reconstructed from this source. |
| Runouts | Table 2 marks runouts with stars in the preceding 2195 section; none of the 18 6061 rows is starred. | This annotation does not supply independently verified specimen-level fracture records. Selected fractography cannot identify all rows. |
| Curve construction | Section 3.2 names the Basquin form S=B*N^(-m). Figure 8 pools the blue flow-formed series. | No numerical B/m, response direction, objective, weights or fitting software are given. No exact reproduction of the source curve is claimed. Figure 8 displays no numerical R-squared. |
| Wrought comparison | Section 3.2 attributes wrought 6061 data to Yahr and describes a linear Goodman mean-stress conversion. | Do not apply that conversion to the flow-formed rows or reconstruct it without its inputs. This study does not admit the wrought series. |
| Criterion | Section 3.2 uses 34 ksi and 60,000 cycles multiplied by four, giving 240,000 cycles, for a cryotank candidacy comparison. | This is a source-specific comparison, not a qualified material allowable, survival probability, component life or operating authorization. |

This successor makes the declared mean-stress context explicit while retaining
the earlier analysis's reported-coordinate boundary. It does not correct source
tokens, infer an error from unfamiliar stress magnitudes, resolve missing rows,
or substitute a synthetic confirmation. Numerical candidates below are our
declared regressions of rounded rows, not recovered NASA coefficients. Their
crossings cannot settle absolute fatigue transfer to the blade-cycle consumer.
The source campaign is flow-formed T6-context 6061 at nominal 70 F; matching an
alloy name does not match process, lot, temperature, geometry, finish or spectrum.
