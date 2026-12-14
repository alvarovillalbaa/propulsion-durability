# Shared registration narrows peak advance bounds from three readings

On the held-out 50 N·m GFRP demonstrator, shared axial offset and
transverse tilt narrowed the peak-advance interval for all seven
consecutive checkpoint pairs. The mean width fell from **15.580 mm**
with independently changing affine registration to **14.896 mm**
with shared registration. All seven archived peak changes lay inside
both intervals. Only **three of seven** intervals established strictly
positive advance, under either assumption. [Directional parent study](crack-front-directional-findings.md)

| Registration model | Mean width at 50 N·m (mm) | Archived changes included | Positive lower bounds |
| --- | ---: | ---: | ---: |
| Independent ±0.25 mm per reading | 15.696 | 7/7 | 3/7 |
| Offset and tilt free to change between images | 15.580 | 7/7 | 3/7 |
| Offset shared, tilt free to change | 15.180 | 7/7 | 3/7 |
| Offset and tilt shared | 14.896 | 7/7 | 3/7 |

The three affine models use the same ±0.10 mm offset, ±0.20 mm
edge-to-edge tilt and ±0.05 mm residual per reading. Sharing only the
offset removes 0.400 mm from every width because the two offset terms
cancel in peak advance. At 50 N·m, sharing the tilt removes a further
0.284 mm on every pair. For the last pair, the lower bound rises from
0.120 to 0.462 mm. The four smaller archived advances still have
intervals that include zero.

Across the two 40 N·m repeat directions, sharing both terms reduced
mean widths from 15.165 to 14.564 mm and from 14.652 to 14.015 mm.
All six archived changes remained covered. Three of those pairs
contain a full front that violates the fitted shape class. Their
nominal peak coverage is retained, together with the shape failures.
[Exact intervals](../../../../successors/crack-front-registration-v1/results/study.json)

An independent exact calculation clipped the joint tilt and position
regions and reproduced 52 intervals across 13 pairs. The directional
shape class accounts for most of the remaining interval width. These
are calculations on processed optical traces under modeled error bounds.
Registration stability, between-checkpoint behavior and transfer to
independent specimens remain unmeasured. [Published data](https://data.mendeley.com/datasets/vbs8kbv9wt/2) · [Verification](crack-front-registration-verification.json)
