# GLW4 horses, 2015

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/horses/collection.json) · [Source repository](https://github.com/portolan-mirrors/glw4) · [Report a problem](https://github.com/portolan-mirrors/glw4/issues) · [Hosting repository](https://source.coop/portolan-mirrors/glw4)

Where horses were kept in 2015, as modelled by FAO's Gridded Livestock of the World v4 (GLW4) at 5 arc minutes (about 10 km at the equator). FAO describes the species (from its GISMGR species list):

> The horse (Equus ferus caballus) was domesticated in the Eurasian steppes around 4,000 BC. In early times the horse was an essential form of land transport and traction but also provided meat, hair and leather. They quickly found their use in military operations and were the principle vehicle of warfare up until the end o f the Great War. Horses still fulfill these traditional roles in many parts of South America, Asia, Africa and Eastern Europe. Elsewhere it is of great economic importance to sport and leisure industries. Horses are not ruminants like cattle, sheep and goats but break down the cellulose in plant material through hindgut fermentation by symbiotic bacteria in the cecum.

Two items, both FAO GeoTIFFs linked in place:

| Item | FAO code | Values | Pixels with data | Largest value |
|---|---|---|---|---|
| `horses-2015-number` | `GLW4.N-DA-10KM.HRS` | head per pixel | 2,031,270 | 42,061 |
| `horses-2015-density` | `GLW4.D-DA.HRS` | head per km² | 2,031,270 | 532 |

The number layer adds up to 57.6 million horses; 282,556 of its pixels are 0.

## Quick start

Python, with `duckdb` and `rasterio`. It prints the global total above:

```python
import duckdb, rasterio
href = duckdb.execute("""
    SELECT assets.data.href
    FROM read_parquet('https://data.source.coop/portolan-mirrors/glw4/horses/items.parquet')
    WHERE id = 'horses-2015-number'""").fetchone()[0]
with rasterio.open(href) as ds:
    head = ds.read(1, masked=True)
print(f"{head.sum(dtype='float64') / 1e6:,.1f} million head in 2015")
```

## Map

The default style paints the density overview over a grey basemap, in FAO's `D-DA` colour map; the thumbnail frames Mexico and Central America. Its 8 classes run from above 0 to 1 head/km² (`#fff5d1`) to above 250 head/km² (`#610000`); the overview asset's `glw4:legend` lists them all. Zero and nodata are transparent.

## Where they were kept

The ten largest national totals in the number layer, by the catalog README's [country recipe](../README.md#quick-start-cattle-per-country) with this collection's `horses-2015-number` item:

| Country | Horses | Share |
|---|---:|---:|
| United States of America | 10.3 million | 17.8% |
| Mexico | 6.4 million | 11.0% |
| Brazil | 5.5 million | 9.6% |
| China | 4.3 million | 7.4% |
| Mongolia | 3.3 million | 5.7% |
| Argentina | 2.4 million | 4.2% |
| Ethiopia | 2.1 million | 3.6% |
| Kazakhstan | 2.1 million | 3.6% |
| Russia | 1.4 million | 2.4% |
| Chad | 1.1 million | 1.9% |

179 countries hold any; 0.1 million horses fall outside every country polygon.

## Limitations

- A model, not a census: FAO distributes sub-national census counts with Random Forest weights (see the [catalog README](../README.md#method)). A pixel value is an estimate.
- One year, 2015. GLW4 has no time series in FAO's bucket.
- The density layer has data wherever the number layer has data (2,031,270 pixels), zero included.

## Cite

Dataset: Gilbert, M., Cinardi, G., Da Re, D., Wint, W. G. R., Wisser, D. & Robinson, T. P. (2022). Global horses distribution in 2015 (5 minutes of arc). Harvard Dataverse, V1. https://doi.org/10.7910/DVN/JJGCTX

Method: Gilbert, M., Nicolas, G., Cinardi, G., Van Boeckel, T. P., Vanwambeke, S. O., Wint, G. R. W. & Robinson, T. P. (2018). Global distribution data for cattle, buffaloes, horses, sheep, goats, pigs, chickens and ducks in 2010. Scientific Data 5, 180227. https://doi.org/10.1038/sdata.2018.227

## Licence and provenance

[Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/), as FAO's [catalog record](https://data.apps.fao.org/catalog/iso/15f8c56c-5499-45d5-bd89-59ef6c026704) states; credit FAO. The files come from FAO's bucket `fao-gismgr-glw4-data`, found through the [GISMGR API](https://data.apps.fao.org/gismgr/api/v2/catalog/workspaces/GLW4/mapsets). `tools/sync.py` reads the listing weekly; `glw4:source_updated` in [collection.json](collection.json) is FAO's upload time.

Agents: read [AGENTS.md](AGENTS.md).
