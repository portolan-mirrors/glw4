# Gridded Livestock of the World v4 (GLW4), 2015: agent guide

Every claim here is quoted from FAO's metadata or measured from the files. Read a collection's guide for what differs there.

## Layout

One collection per species, plus `all-livestock`. A species collection has two items, `<collection>-2015-number` and `<collection>-2015-density`, and an `items.parquet` index. Every data href points at FAO's bucket (`https://storage.googleapis.com/fao-gismgr-glw4-data/...`, CORS `*`, range requests); overviews, styles and indexes are under `https://data.source.coop/portolan-mirrors/glw4/`.

All 16 species items at once (DuckDB cannot glob over HTTPS, so list the files):

```sql
SELECT collection, id, assets.data."file:size" AS bytes
FROM read_parquet([
  'https://data.source.coop/portolan-mirrors/glw4/cattle/items.parquet',
  'https://data.source.coop/portolan-mirrors/glw4/buffaloes/items.parquet',
  'https://data.source.coop/portolan-mirrors/glw4/sheep/items.parquet',
  'https://data.source.coop/portolan-mirrors/glw4/goats/items.parquet',
  'https://data.source.coop/portolan-mirrors/glw4/pigs/items.parquet',
  'https://data.source.coop/portolan-mirrors/glw4/chickens/items.parquet',
  'https://data.source.coop/portolan-mirrors/glw4/ducks/items.parquet',
  'https://data.source.coop/portolan-mirrors/glw4/horses/items.parquet'
])
ORDER BY collection, id;
```

## Grid and CRS

EPSG:4326, 4320 x 2160 pixels of 1/12 degree, from -180 to 180 and -90 to 90, the same grid in every file. A pixel's area shrinks with the cosine of its latitude, so a density map and a number map look different near the poles. Reproject only for display.

## Values

- `number` items (FAO mapset `N-DA-10KM`): animals per pixel, float32, nodata -3.3999999521443642e+38. Sum these for totals.
- `density` items (mapset `D-DA`, unit `head/km²`): animals per km², float32, nodata -9999.0. FAO's GISMGR description of this mapset repeats the "number of animal per pixel" sentence of the number mapset; the unit, not the sentence, is right. Measured by `tools/sync.py` on the cattle layers: density divided by (number / spherical pixel area in km²) has a median of 1.0035.
- Chickens and ducks count birds; FAO's colour map labels them birds/km².
- For cattle, buffaloes, sheep and goats the density layer leaves out pixels the number layer fills; each collection guide gives how many and how many animals.
- Read with `masked=True` (rasterio): the two nodata values differ.

## Read a region

A window read fetches only the tiles it needs. Cattle in the cattle thumbnail's frame over central and eastern Brazil, rounded out to whole degrees; set `parquet` and `box` for another collection:

```python
import duckdb, rasterio
from rasterio.windows import from_bounds
parquet = 'https://data.source.coop/portolan-mirrors/glw4/cattle/items.parquet'
box = (-72, -27, -32, 0)  # west, south, east, north in degrees
rows = duckdb.execute(f"""
    SELECT "glw4:measure", assets.data.href
    FROM read_parquet('{parquet}')""").fetchall()
href = dict(rows)['number']
with rasterio.open(href) as ds:
    win = from_bounds(*box, ds.transform)
    n = ds.read(1, window=win, masked=True)
print(f"{n.sum(dtype='float64') / 1e6:,.1f} million animals in lon {box[0]} to {box[2]}, "
      f"lat {box[1]} to {box[3]}")
```

## Join to countries

No file carries a country code. Rasterize boundaries onto the grid, as the [README](README.md#quick-start-cattle-per-country) does with Natural Earth.

## Provenance and sync

State: [https://data.source.coop/portolan-mirrors/glw4/sync/upstream.json](https://data.source.coop/portolan-mirrors/glw4/sync/upstream.json) holds FAO's listing (size, MD5, generation), the GISMGR records, each file's header and statistics, and the overview records. `file:checksum` is FAO's MD5 as a multihash. `updated` (catalog and collections only) is the last rebuild; `glw4:source_updated` (collections and items) is FAO's upload time. Licence: CC BY 4.0 (see the README for the Dataverse CC0 note).
