# GLW4 all livestock in livestock units, 2015

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/all-livestock/collection.json) · [Source repository](https://github.com/portolan-mirrors/glw4) · [Report a problem](https://github.com/portolan-mirrors/glw4/issues) · [Hosting repository](https://source.coop/portolan-mirrors/glw4)

FAO's GISMGR workspace for GLW4 holds one layer beside the eight species: `GLW4.D-DA.ALL-LU`, captioned "All LU". FAO's style for it labels its classes in LSU/km² (livestock standard units per km²). This collection links that COG in place, as a collection-level asset with no items.

The layer has 1,994,756 pixels with data, from 1.4e-09 to 3,117 LSU/km². FAO's [catalog record](https://data.apps.fao.org/catalog/iso/15f8c56c-5499-45d5-bd89-59ef6c026704) does not mention it, and FAO publishes neither the species it adds up nor the conversion factors. Treat it as a map layer, not as an input to an analysis that needs to know its weights.

## Quick start

Python, with `duckdb` and `rasterio`:

```python
import duckdb, rasterio
href = duckdb.execute("""
    SELECT assets.data.href
    FROM read_json_auto('https://data.source.coop/portolan-mirrors/glw4/all-livestock/collection.json')""").fetchone()[0]
with rasterio.open(href) as ds:
    lsu = ds.read(1, masked=True)
print(f"{lsu.count()} pixels with data, max {lsu.max():.0f} LSU/km2")
```

## Map

The default style paints the overview COG over a grey basemap, in FAO's `D-DA-ALL` colour map:

| Colour | Class |
|---|---|
| `#fff5d1` | above 0 to 1 LSU/km² |
| `#ffebd6` | above 1 to 5 LSU/km² |
| `#edbfa4` | above 5 to 10 LSU/km² |
| `#e69b65` | above 10 to 20 LSU/km² |
| `#db6c4d` | above 20 to 50 LSU/km² |
| `#d43b24` | above 50 to 100 LSU/km² |
| `#a80000` | above 100 to 250 LSU/km² |
| `#610000` | above 250 LSU/km² |

## Limitations

- The livestock-unit weights are undocumented; see above.
- FAO uploaded this layer on 2025-03-19 (`glw4:source_updated`); the species density layers on 2024-01-29 and the number layers on 2026-06-17. Whether it was recomputed from the current species layers is not stated.
- See the [catalog README](../README.md) for the licence question and the areal-weighted layers this mirror does not have.

## Licence and provenance

[Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/), as FAO's [catalog record](https://data.apps.fao.org/catalog/iso/15f8c56c-5499-45d5-bd89-59ef6c026704) states; credit FAO. The files come from FAO's bucket `fao-gismgr-glw4-data`, found through the [GISMGR API](https://data.apps.fao.org/gismgr/api/v2/catalog/workspaces/GLW4/mapsets). `tools/sync.py` reads the listing weekly; `glw4:source_updated` in [collection.json](collection.json) is FAO's upload time.

Agents: read [AGENTS.md](AGENTS.md).
