# GLW4 all livestock in livestock units, 2015: agent guide

Read the [catalog agent guide](../AGENTS.md) first: items, nodata, CRS and the country join are there.

- No items and no `items.parquet`: the COG is the collection's `data` asset.
- Values are LSU/km², nodata -9999. FAO publishes no weights for the units, so do not convert back to animals.
- To compare with the species, use their density items; summing the eight number layers gives animals, not livestock units.
