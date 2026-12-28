# Source, conventions and interpretation

Last updated: 2026-11-20

The primary paper is Jensen, Carreras, Bak, Lequesne and Lindgaard (2023),
[DOI 10.1016/j.ijfatigue.2023.107595](https://doi.org/10.1016/j.ijfatigue.2023.107595).
Selected sections of the [public author preprint](https://www.researchgate.net/publication/369075852_A_crack_growth_rate_model_with_load_history_effects_for_mode_I_fatigue-driven_delamination_under_multi-level_block_loading)
were inspected on 2026-11-20: sections 3.1-3.5, 4.1 and Appendix A.2.
The dataset has four listed contributors; the article has five authors.

Sections 3.1/3.5 print plateau toughness as 1359 J/m² and 1.36 kJ/m²,
respectively. Section 3.5 defines R = Mmin/Mmax = 0.2. Equation 7 makes G
proportional to M², hence Gmin/Gmax = 0.04. Table A.1 specifies nominal
10-cycle DEM imaging. Section 3.4 reports 0.05 mm width-average resolution,
centred per-block fits and at least 20 mm pre-extension before the gauge region.
Section 4.1 attributes DEM02's early stop to a fixture wire. Geometry and the
26-block schedule are transcribed separately with section/table locators.

These statements are manuscript reports. The two printed toughness values
are not uncertainty endpoints. Resolution alone gives neither a deterministic
error bound nor a noise distribution. Nominal 10-cycle acquisition does not
prove every expected image is present in the admitted text. A reported fixture
failure does not supply a component-fracture outcome or its exact cycle.

For an authored integer offset d, source cycle N and nominal block (s,e],
the condition s < N-d <= e is equivalent to N-e <= d <= N-s-1. Intersect
these integer boxes without fitting or changing the source clock. A nonempty
box establishes consistency of this convention only. We retain zero-offset
violations and missing nominal-grid points even when another offset exists.

For a signed nondecreasing latent path z, |zi-ai| <= epsilon requires
2 epsilon >= ai-aj for every i<j. Conversely, zi=max(k<=i)(ak-epsilon)
attains the bound at epsilon*=max(0,max(i<j)(ai-aj))/2. A separate suffix-minimum
calculation and forward reachable boxes audit this result. Complete future-
containing scopes make these retrospective paths. Comparing epsilon* with
0.025/0.05/0.1 mm is an authored sensitivity screen, not a metrology calibration.

Access evidence: the public ResearchGate HTML/text extraction was readable,
including preprint page labels. Its PDF download returned a cache miss; no
PDF body was acquired. The Aalborg `/files/536328443/1_s2.0_S0142112323000968_main.pdf`
route returned 403 once this turn and was not retried. Earlier publisher/author
403s remain in the frozen parent review. No authentication or CAPTCHA was
bypassed. The displayed CC BY 4.0 attribution is retained. Typed metadata/table
hashes bind our representation; they do not authenticate publisher body bytes.
Ambiguous OCR values (areal weight and fixture polynomial) are excluded.

No full-article or publisher-version review is claimed. Future source/image
review and recovered laptop work can supersede this record additively; neither
should overwrite these bytes or relabel the exposed cases as new confirmation.
