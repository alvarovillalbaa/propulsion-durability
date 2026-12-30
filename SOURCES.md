# Study sources

## Study inputs

The [original specification](docs/provenance/AE-05-propulsion-durability.md) records the proposed scope. Use the [current research unit](docs/research/propulsion-durability/README.md) to distinguish proposed questions from measured outcomes.

- [01-research-method.md](docs/provenance/01-research-method.md)
- [02-interface-contracts.md](docs/provenance/02-interface-contracts.md)
- [03-execution-plan.md](docs/provenance/03-execution-plan.md)
- [registry.json](docs/provenance/registry.json)
- [zip-digests.json](docs/provenance/zip-digests.json)

## Publication evidence

The [publication review](docs/results/2026/12-14/publication.json) records the source comparison and its limits. The [portable records](docs/results/2026/12-14/portable/README.md) are derivatives for review. Keep the original inputs for replay.

## Portable verification records

These entries locate review copies in the published JSON. Match the source field to the original path below. The digest identifies the original file, before machine-specific paths were replaced.

### load-curvature-verification

- Source `docs/results/2026/11-24/load-curvature-verification.json`
- [Portable record](docs/results/2026/12-14/portable/11-24.json)
- Original SHA-256 `2e812fdf19ad732fdbf5da0486788794a45a2579d303092a636bd6f14cb58461`

## Frozen evidence

The [replay guide](docs/runbooks/frozen-replay.md) maps the original inputs to their current locations. Historical paths and hashes in receipts refer to the [published snapshot](https://github.com/alvarovillalbaa/propulsion-durability/tree/50136499fece3cafe69a03ee9a246b0f94915d47).

The [v2 input map](successors/source-layout-v2/bindings.json) binds the current files to the published names. The [frozen inventory](successors/source-layout-v2/inputs.sha256) lists the expected bytes for each entry.
