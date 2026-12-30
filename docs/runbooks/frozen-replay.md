# Replay frozen studies

## Current checkout

From the repository root, use Python 3.11 or later with the standard library. The [v2 study](../../successors/source-layout-v2/README.md) checks the full published inventory. The stage command verifies it again while writing a new directory. No Git history, credentials or network access are needed for this step.

~~~sh
python3 -B successors/source-layout-v2/study.py replay
python3 -B successors/source-layout-v2/test_controls.py
work=$(mktemp -d)
python3 -B successors/source-layout-v2/study.py stage "$work/propulsion-durability" && cd "$work/propulsion-durability"
~~~

Use the [original commands](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/README.md) inside the export. Stop on any error. Keep outputs separate from archived results. A frozen command that reads Git history needs a separate clone at [the original revision](https://github.com/alvarovillalbaa/propulsion-durability/tree/50136499fece3cafe69a03ee9a246b0f94915d47) with tree `0703946bc8824114a9ac00efbf9557b032b290d5`. Supply any authorized sibling repositories or original owner records at their specified revisions. A public projection cannot replace an original.

## Bound inputs

The [complete mapping](../../successors/source-layout-v2/bindings.json) also covers earlier publication moves and exact snapshots of edited files. Each row below opens the original and the corresponding input in this revision. Update the [live source register](../../SOURCES.md) separately.

| Published name | Current input |
| --- | --- |
| [AGENTS.md](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/AGENTS.md) | [successors/source-layout-v2/originals/AGENTS.md.snapshot](../../successors/source-layout-v2/originals/AGENTS.md.snapshot) |
| [docs/sources/01-research-method.md](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/docs/sources/01-research-method.md) | [docs/provenance/01-research-method.md](../../docs/provenance/01-research-method.md) |
| [docs/sources/02-interface-contracts.md](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/docs/sources/02-interface-contracts.md) | [docs/provenance/02-interface-contracts.md](../../docs/provenance/02-interface-contracts.md) |
| [docs/sources/03-execution-plan.md](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/docs/sources/03-execution-plan.md) | [docs/provenance/03-execution-plan.md](../../docs/provenance/03-execution-plan.md) |
| [docs/sources/AE-05-propulsion-durability.md](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/docs/sources/AE-05-propulsion-durability.md) | [docs/provenance/AE-05-propulsion-durability.md](../../docs/provenance/AE-05-propulsion-durability.md) |
| [docs/sources/registry.json](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/docs/sources/registry.json) | [docs/provenance/registry.json](../../docs/provenance/registry.json) |
| [docs/sources/zip-digests.json](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/docs/sources/zip-digests.json) | [docs/provenance/zip-digests.json](../../docs/provenance/zip-digests.json) |
| [successors/reported-coupon-fatigue-v1/source-audit.md](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/successors/reported-coupon-fatigue-v1/source-audit.md) | [successors/source-layout-v2/originals/successors/reported-coupon-fatigue-v1/source-audit.md.snapshot](../../successors/source-layout-v2/originals/successors/reported-coupon-fatigue-v1/source-audit.md.snapshot) |
