# Replay frozen studies

Use the [current source register](../../SOURCES.md) for new work. A frozen verifier may also check old documentation paths, instructions or report hashes. The [pre-migration revision](https://github.com/alvarovillalbaa/propulsion-durability/tree/50136499fece3cafe69a03ee9a246b0f94915d47) preserves those names and bytes together. The original source references in JSON are relative to that revision.

## Current checkout

Keep the 8 files below byte-identical at their registered paths. For example, [this study record](../../successors/block-timing-v1/source-binding.json) pins [docs/sources/AE-05-propulsion-durability.md](../../docs/sources/AE-05-propulsion-durability.md). Only [SOURCES.md](../../SOURCES.md) tracks new sources. Treat the paths below as study inputs. A change to a bound file requires a separately versioned study.

- [AGENTS.md](../../AGENTS.md)
- [docs/sources/01-research-method.md](../../docs/sources/01-research-method.md)
- [docs/sources/02-interface-contracts.md](../../docs/sources/02-interface-contracts.md)
- [docs/sources/03-execution-plan.md](../../docs/sources/03-execution-plan.md)
- [docs/sources/AE-05-propulsion-durability.md](../../docs/sources/AE-05-propulsion-durability.md)
- [docs/sources/registry.json](../../docs/sources/registry.json)
- [docs/sources/zip-digests.json](../../docs/sources/zip-digests.json)
- [successors/reported-coupon-fatigue-v1/source-audit.md](../../successors/reported-coupon-fatigue-v1/source-audit.md)

The archive is useful for comparisons with the original publication. It cannot supply any owner files that were omitted from publication.

## Export the historical layout

From a clone containing the revision below, run this in a shell with pipeline error checking. Use a fresh directory with room for the export. For a shallow clone, fetch the revision first or use the [matching source archive](https://github.com/alvarovillalbaa/propulsion-durability/archive/50136499fece3cafe69a03ee9a246b0f94915d47.tar.gz).

~~~sh
set -eo pipefail
revision=50136499fece3cafe69a03ee9a246b0f94915d47
test "$(git rev-parse "$revision^{tree}")" = "0703946bc8824114a9ac00efbf9557b032b290d5"
stage=$(mktemp -d)
git archive --format=tar --prefix=propulsion-durability/ "$revision" | tar -xf - -C "$stage"
cd "$stage/propulsion-durability"
~~~

Use the [commands at that revision](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/README.md) inside the export. For commands requiring Git history, use a separate clone at the same revision. Supply only authorized sibling inputs at the revisions specified by the study. A published derivative cannot replace a required original. Stop on any missing input or digest mismatch. Keep new output separate from the archived receipts.

## Original verification

The original verifier reads the published source paths directly. Run it from inside the isolated export above. Use Python 3.12 with the standard library.

~~~sh
PYTHONPATH=src:. python3.12 -B scripts/verify.py
~~~

## Input locations

Each row identifies the original path, the current file and its SHA-256. The full Git archive was checked against all 3,051 tracked entries in the revision. The check covers the published tree only.

| Original | Current | SHA-256 |
| --- | --- | --- |
| [docs/sources/01-research-method.md](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/docs/sources/01-research-method.md) | [docs/sources/01-research-method.md](../../docs/sources/01-research-method.md) | 4b81599ed7548e9200e8efd3319737c00a8a6ad8f9478b28cfb0787c1cd59d8e |
| [docs/sources/02-interface-contracts.md](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/docs/sources/02-interface-contracts.md) | [docs/sources/02-interface-contracts.md](../../docs/sources/02-interface-contracts.md) | 0f63455ea2dc622dcb3ea37f90b3dc419acb79120f09c9a920577dc908d68499 |
| [docs/sources/03-execution-plan.md](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/docs/sources/03-execution-plan.md) | [docs/sources/03-execution-plan.md](../../docs/sources/03-execution-plan.md) | 53847ec5dfab0ce285f18b45ec6d4ddf0dfa150ff4a448a9abf910d7a1d08945 |
| [docs/sources/AE-05-propulsion-durability.md](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/docs/sources/AE-05-propulsion-durability.md) | [docs/sources/AE-05-propulsion-durability.md](../../docs/sources/AE-05-propulsion-durability.md) | e03e93387229a3e118fa4547cc5772a13d779fc0204f27cba5802d898ec4f346 |
| [docs/sources/registry.json](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/docs/sources/registry.json) | [docs/sources/registry.json](../../docs/sources/registry.json) | 3b2b491ccecb3c7d7ad8458997603c9ed8acbd41f2ca4d24b16bd81c843d095f |
| [docs/sources/zip-digests.json](https://github.com/alvarovillalbaa/propulsion-durability/blob/50136499fece3cafe69a03ee9a246b0f94915d47/docs/sources/zip-digests.json) | [docs/sources/zip-digests.json](../../docs/sources/zip-digests.json) | 094be3455c771a2bfcfd090d8bea3c9a0b00c607bad430813ff5b9c9cf4fc40e |
