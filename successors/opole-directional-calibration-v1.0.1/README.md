# Exact input decoding for directional life calibration

The [first version](../opole-directional-calibration-v1/README.md)
stopped at its first evaluation. In the pinned parent output,
recorded cycle counts and nonempty life anchors use rational
strings. The attempt passed those values directly into arithmetic.
[Preserved failure](../opole-directional-calibration-v1/results/capture-failure.json)

This version reads the three cycle-valued fields on each
calibration and evaluation row into exact fractions before
the calculation and the independent audit. Row identity,
event status, missing anchors and all three programme roles
retain their original meanings. The method retains the two
registered directional calibration arms, interval equations
and evaluation comparisons from the first freeze.
