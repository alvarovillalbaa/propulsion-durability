# Use one reading for each shared crack coordinate

Each target increment is the difference between consecutive cumulative
ordinates. The earlier sensitivity allowed individual increments to
move independently within their marginal intervals. This supplementary
calculation uses one value per ordinate in every increment that
touches it. The fit and forecast values are inherited without refitting.
[Parent study](../delamination-history-clock-v1/README.md) ·
[Protocol](protocol.json)

The paired MAE contrast is continuous and piecewise affine over the
reading box. Within a linear region its extreme is attained at a
vertex. Active breakpoints connect consecutive ordinates by a fixed
increment equal to either prediction. At a vertex each connected
component has an ordinate fixed at a box endpoint. Otherwise that
component could be translated by a small common shift. It follows
that possible vertex ordinates can be found by propagating each
endpoint along the predictions. A forward recurrence over the finite
candidate sets returns the smallest and largest paired error with
attaining readings. A backward recurrence independently checks them.

```sh
python3.12 -B joint.py
```
