# Do early and late delamination rates transfer between specimens?

The 200-cycle rate change lowered the mean of per-block absolute
errors in both specimen directions. Pooled with equal weight per
block, the error fell from **0.4173 to 0.4042 mm**. The model improved
24 of 46 blocks, worsened 20, and tied on two. The two-rate model
raised the row-weighted error in one of the two specimens.
[Original glass/epoxy measurements](https://data.mendeley.com/datasets/gj69dy4pcp/1) ·
[Frozen method](../../../../successors/block-transient-transfer-v1/README.md)

## Forecast errors

| Target specimen | Scored blocks | Constant-rate block MAE (mm) | Two-rate block MAE (mm) | Constant-rate row MAE (mm) | Two-rate row MAE (mm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| DEM02 | 20 | 0.3649 | 0.3489 | 0.3932 | 0.3696 |
| DEM01 | 26 | 0.4577 | 0.4467 | 0.4407 | 0.4510 |

The maximum error declined from **3.3325 to 3.1010 mm** over both
directions. With the registered 100- and 1,000-cycle sensitivities,
equal-block mean errors also decreased in both directions. Row-weighted
error still increased in DEM01. The separate persistence baseline had
1.5602 mm equal-block MAE. All scores compare identical coordinates
within each target specimen.

## What transferred

The first measured coordinate anchors each target block. The
coefficient fit uses just the other specimen. Later test coordinates
serve as scoring targets, and the models receive no smoothed
published rate or ratio. Elapsed cycles count from the first reported
row. There were 300 scored coordinates beyond the same-load
training span, of which 299 were in DEM01. All remain in the results.

At the 200-cycle breakpoint, the fitted rate increased in both
specimens at nominal load ratios 0.711 and 0.762 and decreased in
both at 0.457. The change had opposite signs at four other nominal
loads. Both records provided only 50 elapsed cycles at 0.915, so
the challenger used the constant-rate fallback for that load.
The forecast improvement supports a limited representation of
block age. The fitted change direction depends on the specimen.

## Verification and scope

The separate reader revisits 100,662 literal numeric fields,
certifies the 64 constrained training optima and reconstructs
83,655 errors on 16,731 later coordinates. The 46 start anchors
and six absent block slots are tracked separately. Both Python
versions and a separate network-disabled source export reproduce
the same study and audit bytes.

The two specimens belong to the same published block-loading
experiment. The records were exposed in earlier studies. The
comparison is a conditional forecast test on measured crack coordinates.
Physical mechanism, transfer to a new test campaign, fatigue life
and application to an aircraft component remain open.

[Exact study](../../../../successors/block-transient-transfer-v1/results/study.json) ·
[Independent audit](../../../../successors/block-transient-transfer-v1/results/audit.json) ·
[Verification](block-transient-transfer-verification.json)
