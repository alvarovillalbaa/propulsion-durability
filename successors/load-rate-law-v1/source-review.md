# Source reuse and applicability

Both original numeric files are read in place from
`../delamination-block-v1/source/`: `ExpDataT11B05DEM01.txt` and
`ExpDataT12B02DEM02.txt`. The earlier acquisition and source review retain their
publisher-file identities. All 100,662 numeric cells are reparsed through two
different lexical paths. Every signed coordinate, printed cycle, nominal gamma,
block label and source derivative/ratio remains in the numeric digest.
Only cycle, nominal gamma, block label and coordinate enter the new fit; published
centred derivatives and normalized growth ratios are not fitting targets.

The [existing selected-methods representation](../delamination-methods-v1/methods.json)
and [typed Table A.2](../delamination-methods-v1/schedule.json) are reused. This
turn does not acquire or independently review a paper body. The one-assessor
author-preprint representation, incomplete publisher-version comparison and
raw-image/clock/load/physical-serial/metrology gates remain unchanged. Reported
coordinate resolution is not a calibrated hard-error bound. Reported controller
settling is a reason to distinguish nominal targets from actual transient load.

Both files contain all eight nominal gamma values. DEM01 has 26 observed blocks
and 9,424 rows; DEM02 has 20 blocks and 7,353 rows. The six absent DEM02 blocks
stay NOT_OBSERVED in the complete 52-slot ledger. No stop is converted to specimen
fracture or a life label, and no missing block outcome is supplied.

All source points and earlier outcomes were exposed before the local freeze.
Small synthetic controls precede the complete new law matrix. Results are a
descriptive mathematical challenge to declared constant-rate/shared-rate/order
families, not protected empirical confirmation, physical memory attribution,
fatigue-law identification or validation of a native prognostic estimator.
