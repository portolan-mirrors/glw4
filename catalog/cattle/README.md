# GLW4 cattle, 2015

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/cattle/collection.json) · [Source repository](https://github.com/portolan-mirrors/glw4) · [Report a problem](https://github.com/portolan-mirrors/glw4/issues) · [Hosting repository](https://source.coop/portolan-mirrors/glw4)

Where cattle were kept in 2015, as modelled by FAO's Gridded Livestock of the World v4 (GLW4) at 5 arc minutes (about 10 km at the equator). FAO describes the species (from its GISMGR species list):

> Cattle (Bos indicus and B. taurus) are the most common and widespread species of large ruminant livestock and are raised primarily to produce milk, meat and hides and to provide draft power. In grass-based systems they play an important role in nutrient recycling and convert human-inedible plant matter into protein. Cattle are raised in diverse production systems ranging from capital-intensive, specialised beef and dairy grass-based and feed-lot systems; through multi-purpose cattle in labour-intensive, mixed crop-livestock systems; to extensive pastoral and agro-pastoral systems.

Two items, both FAO GeoTIFFs linked in place:

| Item | FAO code | Values | Pixels with data | Largest value |
|---|---|---|---|---|
| `cattle-2015-number` | `GLW4.N-DA-10KM.CTL` | head per pixel | 2,094,204 | 200,940 |
| `cattle-2015-density` | `GLW4.D-DA.CTL` | head per km² | 1,030,993 | 3,634 |

The number layer adds up to 1,455.6 million cattle; 235,096 of its pixels are 0.

## Quick start

Python, with `duckdb` and `rasterio`. It prints the global total above:

```python
import duckdb, rasterio
href = duckdb.execute("""
    SELECT assets.data.href
    FROM read_parquet('https://data.source.coop/portolan-mirrors/glw4/cattle/items.parquet')
    WHERE id = 'cattle-2015-number'""").fetchone()[0]
with rasterio.open(href) as ds:
    head = ds.read(1, masked=True)
print(f"{head.sum(dtype='float64') / 1e6:,.1f} million head in 2015")
```

## Map

The default style paints the density overview over a grey basemap, in FAO's `D-DA` colour map; the thumbnail frames central and eastern Brazil. Its 8 classes run from above 0 to 1 head/km² (`#fff5d1`) to above 250 head/km² (`#610000`); the overview asset's `glw4:legend` lists them all. Zero and nodata are transparent.

## Where they were kept

The ten largest national totals in the number layer, by the catalog README's [country recipe](../README.md#quick-start-cattle-per-country) with this collection's `cattle-2015-number` item:

| Country | Cattle | Share |
|---|---:|---:|
| Brazil | 215.2 million | 14.8% |
| India | 190.7 million | 13.1% |
| United States of America | 89.1 million | 6.1% |
| China | 63.1 million | 4.3% |
| Ethiopia | 57.8 million | 4.0% |
| Argentina | 51.4 million | 3.5% |
| Pakistan | 41.9 million | 2.9% |
| Mexico | 33.5 million | 2.3% |
| Sudan | 30.6 million | 2.1% |
| Australia | 27.4 million | 1.9% |

196 countries hold any; 1.7 million cattle fall outside every country polygon.

## Limitations

- A model, not a census: FAO distributes sub-national census counts with Random Forest weights (see the [catalog README](../README.md#method)). A pixel value is an estimate.
- One year, 2015. GLW4 has no time series in FAO's bucket.
- The density layer leaves out 1,063,211 pixels that the number layer fills, holding 12.6 million cattle (0.9% of the total); its smallest value is 1 head/km². Map the density, but sum the number layer.

## Cite

Dataset: Gilbert, M., Cinardi, G., Da Re, D., Wint, W. G. R., Wisser, D. & Robinson, T. P. (2022). Global cattle distribution in 2015 (5 minutes of arc). Harvard Dataverse, V1. https://doi.org/10.7910/DVN/LHBICE

Method: Gilbert, M., Nicolas, G., Cinardi, G., Van Boeckel, T. P., Vanwambeke, S. O., Wint, G. R. W. & Robinson, T. P. (2018). Global distribution data for cattle, buffaloes, horses, sheep, goats, pigs, chickens and ducks in 2010. Scientific Data 5, 180227. https://doi.org/10.1038/sdata.2018.227

## Licence and provenance

[Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/), as FAO's [catalog record](https://data.apps.fao.org/catalog/iso/15f8c56c-5499-45d5-bd89-59ef6c026704) states; credit FAO. The files come from FAO's bucket `fao-gismgr-glw4-data`, found through the [GISMGR API](https://data.apps.fao.org/gismgr/api/v2/catalog/workspaces/GLW4/mapsets). `tools/sync.py` reads the listing weekly; `glw4:source_updated` in [collection.json](collection.json) is FAO's upload time.

Agents: read [AGENTS.md](AGENTS.md).
