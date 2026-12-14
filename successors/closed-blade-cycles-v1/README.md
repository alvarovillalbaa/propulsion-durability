# Closed fixed-point blade cycle exposure

This additive data-only consumer counts full range/mean cycles in an explicitly closed, authored, signed nominal blade-surface stress block. It consumes an exact caller-pinned JSON exchange from the [AE03 producer](../../../propulsion-architectures/successors/blade-stress-history-v1/README.md), with no AE03 package import. Original AE05 proxy damage, censored observations, failed life hypotheses and frozen studies remain separate.

`consume_file(path,expected_pin)` verifies raw bytes, producer/source versions, dimensions, complete supported knots, fixed configuration and physical-point identity. It reconstructs outboard centrifugal force and flap moment independently from every segment's exchanged density and linear distributed load, then checks `N/A+z*M*h/(2I)` at the fixed section side/surface. Its2e-12 relative tolerance checks equilibrium arithmetic; it never filters stress reversals. Unsupported/missing knots reject the whole block. The caller must obtain the expected pin from a registered handoff: computing a pin from an arbitrary packet does not authenticate its provenance or establish physical measurements.

Material admission supports exact authored isotropic rho/E declarations within their declared temperature interval, and **only288.15K** for the pinned partial NASA6061 reference. At59°F the source's two English knots imply authored linear values`.09741lbm/in³` and`10.0384millionpsi`; independent rational SI conversion, the exact reference-record digest and declared Decimal context must agree. Other NASA temperatures explicitly refuse in this consumer. The [source parameterization](../../../propulsion-architectures/successors/nasa6061-reference-v1/README.md) gives no measured uncertainty, qualified strength or fatigue curve. Supplied resolved properties cannot silently contradict the fixed declaration.

`rainflow_closed(stresses)` requires an exact repeated endpoint. It collapses circular plateaus, takes strict circular extrema, reorders the already closed path at a maximum signed peak, and closes the previous adjacent range when the newest range is at least as large. It returns individual full-cycle range, half-range amplitude and signed mean; no binning, threshold, forced closure or residual half-cycle policy is introduced. Output order is algorithm reduction order, not a chronology of damage events. Maximum signed anchoring makes additive mean shifts transparent; the circular seam is not counted as an extra reversal.

The adjacent-range method and closed-start/end restriction are supported by [NASA-CR-181941, AppendixB](https://ntrs.nasa.gov/api/citations/19900006978/downloads/19900006978.pdf), printedB-6/B-7(PDFpages71–72), [NASA metadata](https://ntrs.nasa.gov/citations/19900006978). We persist only independently authored fixtures, not its ASTM-attributed example/table. Independent cyclic minimum-pair removal, phase/offset/sign/repetition invariances and`2*sum(count*range)=closed total variation` test the implementation.

The public numeric domain is finite binary64 stresses±1e15Pa with2..4096samples; the exchange admits2..1024source knots and8MB maximum raw bytes. Unrepresentable nonzero half-ranges/means explicitly refuse. Binary64 precision is neither physical resolution nor a validated noise threshold. Real measured data would require a separate sampling/noise/closure/uncertainty protocol; this consumer accepts no measured-history evidence class.

Steady material-frame stress at constant RPM/load counts zero cycles. RPM is not converted to cycles. Histories are assumed quasi-static prescribed snapshots; timing cannot establish neglected dynamics. Nominal uniaxial free-surface stress is not the local notch/retention or multiaxial history needed for fatigue life. **Qualified fatigue curve, physical Miner damage and remaining life stay null**; no Goodman correction, hypothetical curve, material qualification or maintenance authority exists here.

From this repository:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=successors/closed-blade-cycles-v1 python3.12 -m unittest discover -s successors/closed-blade-cycles-v1/tests
PYTHONDONTWRITEBYTECODE=1 python3.12 successors/closed-blade-cycles-v1/study.py freeze
PYTHONDONTWRITEBYTECODE=1 python3.12 successors/closed-blade-cycles-v1/study.py record --handoff ../propulsion-architectures/successors/blade-stress-history-v1/results/handoff/manifest.json --handoff-sha256 EXACT_REGISTERED_RAW_SHA256
PYTHONDONTWRITEBYTECODE=1 python3.12 successors/closed-blade-cycles-v1/study.py check
```

The registered six-case diagnostic answers one equal-peak exposure question and retains all slot failures. Freeze the full producer/consumer source and authored matrix before first main capture. `freeze` and`record` are exclusive one-time actions; replay uses recorded exact pins. Source freezes are hash inventories, not copied exports. The test JSON is a pre-freeze authored software fixture, not a main outcome or observation. No dependency environment, physical validation or fatigue-life accuracy is implied.
