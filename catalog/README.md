# Gridded Livestock of the World v4 (GLW4), 2015

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/catalog.json) · [Source repository](https://github.com/portolan-mirrors/glw4) · [Report a problem](https://github.com/portolan-mirrors/glw4/issues) · [Hosting repository](https://source.coop/portolan-mirrors/glw4)

Where the world's cattle, buffaloes, sheep, goats, pigs, chickens, ducks and horses were kept in 2015, one global grid per species at 5 arc minutes (about 10 km at the equator). This is a Portolan mirror of the Gridded Livestock of the World, version 4 (GLW4), produced by the Food and Agriculture Organization of the United Nations (FAO) with the Université libre de Bruxelles and partners. The GeoTIFFs stay in FAO's public bucket and are linked in place; this catalog adds STAC items, stac-geoparquet indexes, overviews, styles and documentation.

## Collections

| Collection | Contents | Docs |
|---|---|---|
| [GLW4 cattle, 2015](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/cattle/collection.json) | cattle: number per pixel and density per km² | [README](cattle/README.md) · [guide](cattle/AGENTS.md) |
| [GLW4 buffaloes, 2015](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/buffaloes/collection.json) | buffaloes: number per pixel and density per km² | [README](buffaloes/README.md) · [guide](buffaloes/AGENTS.md) |
| [GLW4 sheep, 2015](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/sheep/collection.json) | sheep: number per pixel and density per km² | [README](sheep/README.md) · [guide](sheep/AGENTS.md) |
| [GLW4 goats, 2015](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/goats/collection.json) | goats: number per pixel and density per km² | [README](goats/README.md) · [guide](goats/AGENTS.md) |
| [GLW4 pigs, 2015](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/pigs/collection.json) | pigs: number per pixel and density per km² | [README](pigs/README.md) · [guide](pigs/AGENTS.md) |
| [GLW4 chickens, 2015](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/chickens/collection.json) | chickens: number per pixel and density per km² | [README](chickens/README.md) · [guide](chickens/AGENTS.md) |
| [GLW4 ducks, 2015](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/ducks/collection.json) | ducks: number per pixel and density per km² | [README](ducks/README.md) · [guide](ducks/AGENTS.md) |
| [GLW4 horses, 2015](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/horses/collection.json) | horses: number per pixel and density per km² | [README](horses/README.md) · [guide](horses/AGENTS.md) |
| [GLW4 all livestock in livestock units, 2015](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/all-livestock/collection.json) | all livestock, LSU per km², one COG | [README](all-livestock/README.md) · [guide](all-livestock/AGENTS.md) |

## Method

FAO's [catalog record](https://data.apps.fao.org/catalog/iso/15f8c56c-5499-45d5-bd89-59ef6c026704): "The layers contain the density of animals per pixel, with weight estimated by the Random Forest model." The Harvard Dataverse deposits add: "The processing was carried out at 0.0083333 (approx. 1 km at the equator) and aggregated at 0.083333 (approx. 10 km at the equator) for distribution to account for the very high heterogeneity in the average spatial resolution of the input data."

FAO's raster codes end in `DA`. In the GLW papers ([Gilbert et al. 2018](https://doi.org/10.1038/sdata.2018.227)), DA names the dasymetric product, which spreads each census unit's count over its pixels by Random Forest weights; the areal-weighted (AW) product spreads it evenly. FAO's bucket has DA layers only, so this mirror has no AW layer.

## Quick start: cattle per country

Join the cattle number layer to [Natural Earth countries](https://browser.portolan-sdi.org/#/external/parquetry.geomermaids.com/natural-earth/catalog/50m/ne_50m_admin_0_countries/collection.json) (1:50m, another Portolan catalog). Python with `duckdb`, `numpy` and `rasterio`:

```python
import json, duckdb, numpy as np, rasterio
from rasterio.features import rasterize
con = duckdb.connect()
con.sql('INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;')
href = con.execute("""SELECT assets.data.href
    FROM read_parquet('https://data.source.coop/portolan-mirrors/glw4/cattle/items.parquet')
    WHERE id = 'cattle-2015-number'""").fetchone()[0]
countries = con.execute("""SELECT NAME, ST_AsGeoJSON(geometry)
    FROM read_parquet('https://parquetry.geomermaids.com/natural-earth/v5.1.2/50m/admin_0_countries.parquet')""").fetchall()
with rasterio.open(href) as ds:
    head = ds.read(1, masked=True).filled(0).astype('float64')
    zones = rasterize(((json.loads(g), i + 1) for i, (_, g) in enumerate(countries)),
                      out_shape=head.shape, transform=ds.transform, dtype='int32')
totals = np.bincount(zones.ravel(), weights=head.ravel(), minlength=len(countries) + 1)
for i in np.argsort(totals[1:])[::-1][:10]:
    print(f'{countries[i][0]:<26} {totals[i + 1] / 1e6:6.1f} M')
print(f'no country                 {totals[0] / 1e6:6.1f} M')
```

It printed, on the last build:

```text
Brazil                      215.2 M
India                       190.7 M
United States of America     89.1 M
China                        63.1 M
Ethiopia                     57.8 M
Argentina                    51.4 M
Pakistan                     41.9 M
Mexico                       33.5 M
Sudan                        30.6 M
Australia                    27.4 M
no country                    1.7 M
```

Each pixel goes to the country under its centre, so small countries and coasts are approximate; the "no country" line is what falls outside every polygon.

## Licence

[Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/). FAO's [catalog record](https://data.apps.fao.org/catalog/iso/15f8c56c-5499-45d5-bd89-59ef6c026704) says "All datasets are licensed through a Creative Commons Attribution 4.0 International License", and so does FAO's GISMGR workspace description. The same species are also deposited on [Harvard Dataverse](https://dataverse.harvard.edu/dataverse/glw_4), whose DataCite records give CC0 1.0. This mirror links FAO's files and applies FAO's licence, the more restrictive of the two: credit FAO.

## Cite

Each collection README gives its dataset DOI (Harvard Dataverse, Gilbert, M., Cinardi, G., Da Re, D., Wint, W. G. R., Wisser, D. & Robinson, T. P., 2022). Method papers:

- Gilbert, M., Nicolas, G., Cinardi, G., Van Boeckel, T. P., Vanwambeke, S. O., Wint, G. R. W. & Robinson, T. P. (2018). Global distribution data for cattle, buffaloes, horses, sheep, goats, pigs, chickens and ducks in 2010. Scientific Data 5, 180227. https://doi.org/10.1038/sdata.2018.227
- Nicolas, G., Robinson, T. P., Wint, G. R. W., Conchedda, G., Cinardi, G. & Gilbert, M. (2016). Using Random Forest to Improve the Downscaling of Global Livestock Census Data. PLOS ONE 11(3), e0150424. https://doi.org/10.1371/journal.pone.0150424
- Gilbert, M., Conchedda, G., Van Boeckel, T. P., Cinardi, G., Linard, C., Nicolas, G., Thanapongtharm, W., D'Aietti, L., Wint, W., Newman, S. H. & Robinson, T. P. (2015). Income Disparities and the Global Distribution of Intensively Farmed Chicken and Pigs. PLOS ONE 10(7), e0133381. https://doi.org/10.1371/journal.pone.0133381

## How this mirror stays current

A weekly GitHub Actions job ([sync.yml](https://github.com/portolan-mirrors/glw4/blob/main/.github/workflows/sync.yml)) lists FAO's bucket (one call) and reads the GISMGR raster records, and compares size, MD5 and generation with the state this catalog was built from ([sync/upstream.json](https://data.source.coop/portolan-mirrors/glw4/sync/upstream.json)). With no change it stops. A changed file is downloaded, checked against its MD5 and described; only the collections it belongs to get a new overview and thumbnail; the tree is rebuilt, gated, and published. The catalog's and each collection's `updated` is the last such rebuild; items carry FAO's upload time as `glw4:source_updated`.

## Gaps

- Harvard Dataverse could not be read when this mirror was built (December 2026: its API redirected to a status page and its pages answered with a bot challenge), so its files were not inspected, and whether they hold AW layers is unknown.
- FAO's GISMGR species list also has a `GLEAM3-ALL-LU` member ("All GLEAM3 LU") with no raster in either mapset; there is nothing to mirror.

Agents: read [AGENTS.md](AGENTS.md). Data browser and download: [https://source.coop/portolan-mirrors/glw4](https://source.coop/portolan-mirrors/glw4).
