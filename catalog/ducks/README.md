# GLW4 ducks, 2015

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/ducks/collection.json) · [Source repository](https://github.com/portolan-mirrors/glw4) · [Report a problem](https://github.com/portolan-mirrors/glw4/issues) · [Hosting repository](https://source.coop/portolan-mirrors/glw4)

Where ducks were kept in 2015, as modelled by FAO's Gridded Livestock of the World v4 (GLW4) at 5 arc minutes (about 10 km at the equator). FAO describes the species (from its GISMGR species list):

> Most farmed ducks have their origins in mallards (Anas platyrhynchos) from which they were first domesticated in Southeast Asia at least 4,000 years ago. Their distribution is more localized than is that of chickens and they are far more numerous in areas with abundant water. They are particularly numerous in Bangladesh, China and Southeast Asia but are also popular in Egypt, Nigeria and much of Europe, particularly in western France. Breeds vary greatly depending on location and whether they are specialized for meat, egg or feather production or whether they are multipurpose. They are raised in a great variety of production systems ranging from small numbers of birds held in mixed farms, to vast flocks that are transported in lories to clear up paddy fields following rice harvests.

Two items, both FAO GeoTIFFs linked in place:

| Item | FAO code | Values | Pixels with data | Largest value |
|---|---|---|---|---|
| `ducks-2015-number` | `GLW4.N-DA-10KM.DCK` | birds per pixel | 1,745,710 | 807,941 |
| `ducks-2015-density` | `GLW4.D-DA.DCK` | birds per km² | 1,745,710 | 11,627 |

The number layer adds up to 1,134.3 million ducks; 415,582 of its pixels are 0.

## Quick start

Python, with `duckdb` and `rasterio`. It prints the global total above:

```python
import duckdb, rasterio
href = duckdb.execute("""
    SELECT assets.data.href
    FROM read_parquet('https://data.source.coop/portolan-mirrors/glw4/ducks/items.parquet')
    WHERE id = 'ducks-2015-number'""").fetchone()[0]
with rasterio.open(href) as ds:
    head = ds.read(1, masked=True)
print(f"{head.sum(dtype='float64') / 1e6:,.1f} million birds in 2015")
```

## Map

The default style paints the density overview over a grey basemap, in FAO's `D-DA-BIRDS` colour map; the thumbnail frames Southeast Asia. Its 9 classes run from above 0 to 1 birds/km² (`#fff5d1`) to above 10000 birds/km² (`#610000`); the overview asset's `glw4:legend` lists them all. Zero and nodata are transparent.

## Where they were kept

The ten largest national totals in the number layer, by the catalog README's [country recipe](../README.md#quick-start-cattle-per-country) with this collection's `ducks-2015-number` item:

| Country | Ducks | Share |
|---|---:|---:|
| China | 673.8 million | 59.4% |
| Vietnam | 68.6 million | 6.1% |
| Bangladesh | 49.5 million | 4.4% |
| Indonesia | 45.0 million | 4.0% |
| Russia | 29.7 million | 2.6% |
| France | 27.3 million | 2.4% |
| India | 25.1 million | 2.2% |
| Myanmar | 23.4 million | 2.1% |
| Thailand | 15.3 million | 1.3% |
| Egypt | 11.6 million | 1.0% |

157 countries hold any; 5.2 million ducks fall outside every country polygon.

## Limitations

- A model, not a census: FAO distributes sub-national census counts with Random Forest weights (see the [catalog README](../README.md#method)). A pixel value is an estimate.
- One year, 2015. GLW4 has no time series in FAO's bucket.
- The density layer has data wherever the number layer has data (1,745,710 pixels), zero included.

## Cite

Dataset: Gilbert, M., Cinardi, G., Da Re, D., Wint, W. G. R., Wisser, D. & Robinson, T. P. (2022). Global ducks distribution in 2015 (5 minutes of arc). Harvard Dataverse, V1. https://doi.org/10.7910/DVN/S9ONXV

Method: Gilbert, M., Nicolas, G., Cinardi, G., Van Boeckel, T. P., Vanwambeke, S. O., Wint, G. R. W. & Robinson, T. P. (2018). Global distribution data for cattle, buffaloes, horses, sheep, goats, pigs, chickens and ducks in 2010. Scientific Data 5, 180227. https://doi.org/10.1038/sdata.2018.227

## Licence and provenance

[Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/), as FAO's [catalog record](https://data.apps.fao.org/catalog/iso/15f8c56c-5499-45d5-bd89-59ef6c026704) states; credit FAO. The files come from FAO's bucket `fao-gismgr-glw4-data`, found through the [GISMGR API](https://data.apps.fao.org/gismgr/api/v2/catalog/workspaces/GLW4/mapsets). `tools/sync.py` reads the listing weekly; `glw4:source_updated` in [collection.json](collection.json) is FAO's upload time.

Agents: read [AGENTS.md](AGENTS.md).
