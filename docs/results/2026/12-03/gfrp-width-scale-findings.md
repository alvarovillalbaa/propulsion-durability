# A nominal-width scale for the GFRP checker residuals

Using the published **150 mm design width**, the visible plate
edges imply a checker pitch of roughly **3 mm** in the four
photographs. Across the retained affine and projective maps,
scanlines and edge stencils, the converted worst local axial
residual stays below the earlier per-frame threshold allocation
for DEM_03 and above it for DEM_04.
[Design width, Carreras et al., §3.2 and Fig. 5](https://doi.org/10.1016/j.compositesb.2023.110529)

| Repeat | Nominal-width pitch, mm | Largest measured projective checker residual, converted to µm | Prior model allocation, µm |
|---|---:|---:|---:|
| DEM_03 | 2.9917–3.0589 | 16.52–16.90 | 24.131 |
| DEM_04 | 2.9558–3.0566 | 31.66–32.75 | 24.211 |

Ranges round outwards. The conversion uses the worst
observed paired residual from the earlier checker study.
The comparison applies the entire pitch range for the relevant
specimen. The prior allocation comes from a joint compatibility
calculation on the processed fronts.
[Checker residuals](gfrp-fiducial-transfer-findings.md) ·
[Compatibility threshold](gfrp-exported-grid-findings.md)

The width is a nominal anchor. The calculation assumes the visible
edges can be rectified in the checker plane. The converted quantity
is the change in fit residual at the checker, with the row axis
taken as the propagation direction. A surveyed square pitch and residual
checks on stable features near the crack front would test the
physical scale and its transfer to the measured front.

The independent audit checked 96 signed edge detections, 144 mapped
cases and 432 transverse sections. Each of the eight retained
edge crops matched a separate macOS decode of the original photo.
The first isolated run lacked inherited decoder imports. The
export now stages those pinned helpers and reproduces the sealed
outcome byte for byte without contacting the network.
[Method](../../../../successors/gfrp-width-scale-v1/README.md) ·
[Verification](gfrp-width-scale-verification.json)
