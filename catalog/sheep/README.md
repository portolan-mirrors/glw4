# GLW4 sheep, 2015

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/sheep/collection.json) · [Source repository](https://github.com/portolan-mirrors/glw4) · [Report a problem](https://github.com/portolan-mirrors/glw4/issues) · [Hosting repository](https://source.coop/portolan-mirrors/glw4)

Where sheep were kept in 2015, as modelled by FAO's Gridded Livestock of the World v4 (GLW4) at 5 arc minutes (about 10 km at the equator). FAO describes the species (from its GISMGR species list):

> The domestic sheep (Ovis aries) is a very widespread small ruminant species raised primarily for its wool, meat, milk and hides. The species has been developed into a multitude of breeds, adapted to serve different purposes in diverse environments. These range from the cold, wet highland areas of northern Europe to the arid areas of Africa, Asia and Australasia. Sheep are primarily grazing animals, cropping pasture close to the ground. They are raised in a wide range of production systems around the world, reflecting the prevailing environmental conditions and socio-economic context.

Two items, both FAO GeoTIFFs linked in place:

| Item | FAO code | Values | Pixels with data | Largest value |
|---|---|---|---|---|
| `sheep-2015-number` | `GLW4.N-DA-10KM.SHP` | head per pixel | 2,089,869 | 176,640 |
| `sheep-2015-density` | `GLW4.D-DA.SHP` | head per km² | 764,989 | 2,070 |

The number layer adds up to 1,188.0 million sheep; 321,625 of its pixels are 0.

## Quick start

Python, with `duckdb` and `rasterio`. It prints the global total above:

```python
import duckdb, rasterio
href = duckdb.execute("""
    SELECT assets.data.href
    FROM read_parquet('https://data.source.coop/portolan-mirrors/glw4/sheep/items.parquet')
    WHERE id = 'sheep-2015-number'""").fetchone()[0]
with rasterio.open(href) as ds:
    head = ds.read(1, masked=True)
print(f"{head.sum(dtype='float64') / 1e6:,.1f} million head in 2015")
```

## Map

The default style paints the density overview over a grey basemap, in FAO's `D-DA` colour map; the thumbnail frames the Mediterranean and the Middle East. Its 8 classes run from above 0 to 1 head/km² (`#fff5d1`) to above 250 head/km² (`#610000`); the overview asset's `glw4:legend` lists them all. Zero and nodata are transparent.

## Where they were kept

The ten largest national totals in the number layer, by the catalog README's [country recipe](../README.md#quick-start-cattle-per-country) with this collection's `sheep-2015-number` item:

| Country | Sheep | Share |
|---|---:|---:|
| China | 162.4 million | 13.7% |
| Australia | 70.8 million | 6.0% |
| India | 69.6 million | 5.9% |
| Iran | 44.8 million | 3.8% |
| Nigeria | 41.6 million | 3.5% |
| Sudan | 40.5 million | 3.4% |
| United Kingdom | 32.9 million | 2.8% |
| Turkey | 31.0 million | 2.6% |
| Pakistan | 30.1 million | 2.5% |
| New Zealand | 28.9 million | 2.4% |

193 countries hold any; 1.6 million sheep fall outside every country polygon.

## Limitations

- A model, not a census: FAO distributes sub-national census counts with Random Forest weights (see the [catalog README](../README.md#method)). A pixel value is an estimate.
- One year, 2015. GLW4 has no time series in FAO's bucket.
- The density layer leaves out 1,324,880 pixels that the number layer fills, holding 11.9 million sheep (1.0% of the total); its smallest value is 1 head/km². Map the density, but sum the number layer.

## Cite

Dataset: Gilbert, M., Cinardi, G., Da Re, D., Wint, W. G. R., Wisser, D. & Robinson, T. P. (2022). Global sheep distribution in 2015 (5 minutes of arc). Harvard Dataverse, V1. https://doi.org/10.7910/DVN/VZOYHM

Method: Gilbert, M., Nicolas, G., Cinardi, G., Van Boeckel, T. P., Vanwambeke, S. O., Wint, G. R. W. & Robinson, T. P. (2018). Global distribution data for cattle, buffaloes, horses, sheep, goats, pigs, chickens and ducks in 2010. Scientific Data 5, 180227. https://doi.org/10.1038/sdata.2018.227

## Licence and provenance

[Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/), as FAO's [catalog record](https://data.apps.fao.org/catalog/iso/15f8c56c-5499-45d5-bd89-59ef6c026704) states; credit FAO. The files come from FAO's bucket `fao-gismgr-glw4-data`, found through the [GISMGR API](https://data.apps.fao.org/gismgr/api/v2/catalog/workspaces/GLW4/mapsets). `tools/sync.py` reads the listing weekly; `glw4:source_updated` in [collection.json](collection.json) is FAO's upload time.

Agents: read [AGENTS.md](AGENTS.md).
