# GLW4 (Gridded Livestock of the World v4): Portolan mirror

The build tools and the tracked metadata of a [Portolan](https://www.portolan-sdi.org/)
catalog of FAO's [Gridded Livestock of the World v4](https://data.apps.fao.org/catalog/iso/15f8c56c-5499-45d5-bd89-59ef6c026704)
(GLW4), reference year 2015: modelled global distributions of cattle,
buffaloes, sheep, goats, pigs, chickens, ducks and horses at 5 arc minutes,
as animals per pixel and per km², plus FAO's all-livestock layer in livestock
units.

- Published catalog: <https://data.source.coop/portolan-mirrors/glw4/catalog.json>
  ([data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/catalog.json),
  [Source Cooperative](https://source.coop/portolan-mirrors/glw4))
- Source: FAO's GIS Manager workspace `GLW4`, whose GeoTIFFs sit in the
  public Google Cloud Storage bucket `fao-gismgr-glw4-data`
- Tracking issue: [portolan-data#156](https://github.com/portolan-sdi/portolan-data/issues/156)
- Contact: nissim@radiant.earth

## What it publishes

Nine collections: one per species, each with two items (`<species>-2015-number`,
FAO mapset `N-DA-10KM`, and `<species>-2015-density`, mapset `D-DA`), and
`all-livestock`, FAO's `ALL-LU` layer as one collection-level COG.

FAO's files are already cloud-optimized GeoTIFFs served with range requests
and CORS, so they are linked in place with FAO's size and MD5
(`file:checksum`), nodata, unit and valid-pixel statistics. Nothing of FAO's
is copied. This repository publishes the STAC tree, an `items.parquet`
(stac-geoparquet) per species, one RGBA overview COG per collection in FAO's
own colour map, a MapLibre style, a framed thumbnail, the docs, and the sync
state: about 7 MB in all.

Not mirrored: the areal-weighted (AW) layers and the Harvard Dataverse
deposits, which could not be read when this mirror was built (see the
[catalog README](catalog/README.md#gaps)).

## Licence

The data is FAO's. FAO's catalog record and its GISMGR workspace say CC BY 4.0;
the Harvard Dataverse deposits of the same species say CC0 1.0 in their
DataCite records. This mirror links FAO's files and applies CC BY 4.0, the
more restrictive of the two. The code here is under the [LICENSE](LICENSE).

## Build

Prerequisites: Python 3.12, the GDAL command-line tools (`gdalwarp`, for the
thumbnails; `apt install gdal-bin`), and Node.js for the STAC validator.

```bash
uv venv -p 3.12 .venv
uv pip install -p .venv -r requirements.txt 'rashid>=0.5.2,<0.6.0'
npm install --global stac-node-validator@2.0.0
source .venv/bin/activate          # puts rashid on PATH for the gates
python tools/sync.py               # list, download what changed, overviews, build
python tests/run_all.py            # gates on the full tree
DOCS_BASE=catalog python tests/test_doc_queries.py
```

A first run downloads FAO's 17 GeoTIFFs (about 170 MB, free) into
`work/cache/`. To rebuild the tree from the published state instead, with no
download: `python tools/build_catalog.py --from-published`.

| Tool | Does |
|---|---|
| `tools/upstream.py` | Lists FAO's bucket and reads the GISMGR raster records; downloads and describes a file |
| `tools/species.json` | The collections, FAO's species descriptions, FAO's colour maps, thumbnail frames |
| `tools/make_overview.py` | Builds a collection's RGBA overview COG from its density layer |
| `tools/make_thumbnail.py` | Renders the framed thumbnail over Esri World Light Gray |
| `tools/make_icon.py` | Draws the catalog icon (not an FAO logo) |
| `tools/build_catalog.py` | Writes every STAC object, index, README, agent guide and style |
| `tools/sync.py` | Runs the above for what changed |
| `tools/preflight.py` | Refuses a publish of an unbuilt tree, or a local file that does not match its metadata |
| `tools/publish.py`, `tools/publish_state.py` | Upload the catalog, then the state |
| `tools/compare_published.py` | Compares every tracked catalog file with its published copy |

## How this mirror stays current

`.github/workflows/sync.yml` runs every Wednesday with no agent or person in
the loop. GLW4 2015 is a finished release, but FAO replaces files in place
(the number layers on 2026-06-17, `ALL-LU` on 2025-03-19), so a weekly check
catches a replacement within a week.

1. It downloads the state the published catalog was built from
   (`sync/upstream.json` in the bucket).
2. It lists FAO's bucket (one call) and reads the two GISMGR raster lists.
3. Files whose size, MD5 and generation match the state are left alone. When
   nothing changed and no overview or thumbnail is stale, the run stops and
   publishes nothing.
4. A new or replaced file is downloaded, checked against the listing's MD5,
   and described (header and statistics). Only the collections whose density
   file changed get a new overview and thumbnail. The tree is regenerated.
5. The job gates the tree with the same tests as CI and publishes the
   catalog, then the state, so a failed run is retried the next week. A second
   job commits the tracked files that changed. A third, on every run, checks
   that the tree rebuilt from the published state equals main and runs the
   documented queries. A fourth opens an issue on failure (and closes it after
   a clean run), and leaves a notice when a run published a change.

Credentials come from the org's OIDC role
(`arn:aws:iam::939788573396:role/source-coop-portolan-mirrors`); the
repository stores no secret. `publish.yml` publishes main after every push to
it. `docs-check.yml` runs the documented queries weekly and compares the
publication with main.

GitHub disables a scheduled workflow after 60 days without repository
activity. Check the Actions tab when FAO announces a new GLW release.

## Citation

Each collection README gives its Harvard Dataverse dataset DOI (Gilbert,
Cinardi, Da Re, Wint, Wisser and Robinson, 2022). The method paper is
Gilbert, M. et al. (2018). Global distribution data for cattle, buffaloes,
horses, sheep, goats, pigs, chickens and ducks in 2010. Scientific Data 5,
180227. <https://doi.org/10.1038/sdata.2018.227>
