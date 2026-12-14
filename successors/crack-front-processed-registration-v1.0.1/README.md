# Use the transverse scale of each processed DEM_02 frame

The [initial capture](../crack-front-processed-registration-v1/README.md)
stopped because it required the processed CSVs for cycles 682 and 932
to have an identical transverse pitch. The first output directory
retains its capture marker. The observed row spans differ by about
0.00614 mm. [First failure](first-failure.json)

This successor reruns the same eight overlays and the same two-frame
texture comparison with the literal pitch of each image. The CSVs
place row zero at zero in each frame. Under that common-origin
interpretation, a texture match displaced by dy rows goes from
`y * pitch_before` to `(y + dy) * pitch_after`. Report the sharp
range over all sampled rows and retained integer shifts for each
window. The modeled millimetre threshold can be expressed in either
frame's rows for context.

The audit independently checks every texture search score and
compares each row to its red line and source table. The numerical
results concern the measured texture in the tested windows, under
the registered candidate and coordinate assumptions. They leave
out-of-window registration, feature deformation and the uncertainty
of the front detector unresolved.
[Publisher archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2)
