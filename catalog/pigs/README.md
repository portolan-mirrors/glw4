# GLW4 pigs, 2015

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/pigs/collection.json) · [Source repository](https://github.com/portolan-mirrors/glw4) · [Report a problem](https://github.com/portolan-mirrors/glw4/issues) · [Hosting repository](https://source.coop/portolan-mirrors/glw4)

Where pigs were kept in 2015, as modelled by FAO's Gridded Livestock of the World v4 (GLW4) at 5 arc minutes (about 10 km at the equator). FAO describes the species (from its GISMGR species list):

> The domestic pig (Sus domesticus) is mainly raised to provide meat though the leather and hair can also be used. The distribution of pigs is that most influenced by religious and cultural factors, with few occurring in predominantly Islamic countries. Large populations occur in Asia, with China being home to almost half the world’s pigs. Pigs are extremely versatile and are raised in a spectrum of systems ranging from massive, capital-intensive production units to small, labour-intensive family units, in which pigs scavenge for food.

Two items, both FAO GeoTIFFs linked in place:

| Item | FAO code | Values | Pixels with data | Largest value |
|---|---|---|---|---|
| `pigs-2015-number` | `GLW4.N-DA-10KM.PGS` | head per pixel | 2,086,606 | 278,226 |
| `pigs-2015-density` | `GLW4.D-DA.PGS` | head per km² | 2,086,606 | 4,508 |

The number layer adds up to 992.1 million pigs; 473,948 of its pixels are 0.

## Quick start

Python, with `duckdb` and `rasterio`. It prints the global total above:

```python
import duckdb, rasterio
href = duckdb.execute("""
    SELECT assets.data.href
    FROM read_parquet('https://data.source.coop/portolan-mirrors/glw4/pigs/items.parquet')
    WHERE id = 'pigs-2015-number'""").fetchone()[0]
with rasterio.open(href) as ds:
    head = ds.read(1, masked=True)
print(f"{head.sum(dtype='float64') / 1e6:,.1f} million head in 2015")
```

## Map

The default style paints the density overview over a grey basemap, in FAO's `D-DA` colour map; the thumbnail frames China. Its 8 classes run from above 0 to 1 head/km² (`#fff5d1`) to above 250 head/km² (`#610000`); the overview asset's `glw4:legend` lists them all. Zero and nodata are transparent.

## Where they were kept

The ten largest national totals in the number layer, by the catalog README's [country recipe](../README.md#quick-start-cattle-per-country) with this collection's `pigs-2015-number` item:

| Country | Pigs | Share |
|---|---:|---:|
| China | 471.1 million | 47.5% |
| United States of America | 68.9 million | 6.9% |
| Brazil | 39.8 million | 4.0% |
| Spain | 28.4 million | 2.9% |
| Germany | 27.6 million | 2.8% |
| Vietnam | 27.4 million | 2.8% |
| Russia | 19.6 million | 2.0% |
| Mexico | 16.4 million | 1.6% |
| Myanmar | 15.0 million | 1.5% |
| Canada | 13.2 million | 1.3% |

181 countries hold any; 2.4 million pigs fall outside every country polygon.

## Limitations

- A model, not a census: FAO distributes sub-national census counts with Random Forest weights (see the [catalog README](../README.md#method)). A pixel value is an estimate.
- One year, 2015. GLW4 has no time series in FAO's bucket.
- The density layer has data wherever the number layer has data (2,086,606 pixels), zero included.

## Cite

Dataset: Gilbert, M., Cinardi, G., Da Re, D., Wint, W. G. R., Wisser, D. & Robinson, T. P. (2022). Global pigs distribution in 2015 (5 minutes of arc). Harvard Dataverse, V1. https://doi.org/10.7910/DVN/CIVCPB

Method: Gilbert, M., Nicolas, G., Cinardi, G., Van Boeckel, T. P., Vanwambeke, S. O., Wint, G. R. W. & Robinson, T. P. (2018). Global distribution data for cattle, buffaloes, horses, sheep, goats, pigs, chickens and ducks in 2010. Scientific Data 5, 180227. https://doi.org/10.1038/sdata.2018.227

## Licence and provenance

[Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/), as FAO's [catalog record](https://data.apps.fao.org/catalog/iso/15f8c56c-5499-45d5-bd89-59ef6c026704) states; credit FAO. The files come from FAO's bucket `fao-gismgr-glw4-data`, found through the [GISMGR API](https://data.apps.fao.org/gismgr/api/v2/catalog/workspaces/GLW4/mapsets). `tools/sync.py` reads the listing weekly; `glw4:source_updated` in [collection.json](collection.json) is FAO's upload time.

Agents: read [AGENTS.md](AGENTS.md).
