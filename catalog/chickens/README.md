# GLW4 chickens, 2015

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/chickens/collection.json) · [Source repository](https://github.com/portolan-mirrors/glw4) · [Report a problem](https://github.com/portolan-mirrors/glw4/issues) · [Hosting repository](https://source.coop/portolan-mirrors/glw4)

Where chickens were kept in 2015, as modelled by FAO's Gridded Livestock of the World v4 (GLW4) at 5 arc minutes (about 10 km at the equator). FAO describes the species (from its GISMGR species list):

> Chickens (Gallus gallus domesticus) were domesticated from the red junglefowl (Gallus gallus) in Asia around some 5,000 years ago. Chickens are undoubtedly the most ubiquitous and abundant species of domestic livestock and occur more or less everywhere that humans do. In intensive systems they tend to be raised either for eggs (layers) or meat (broilers) but in small-scale systems they tend to be dual purpose. With short lifecycles and potentially high feed conversion ratios chicken production can be rapidly increased to meet rising demand for animal source foods. They are consequently the fastest-growing livestock sub-sector.

Two items, both FAO GeoTIFFs linked in place:

| Item | FAO code | Values | Pixels with data | Largest value |
|---|---|---|---|---|
| `chickens-2015-number` | `GLW4.N-DA-10KM.CHK` | birds per pixel | 2,094,660 | 12,689,383 |
| `chickens-2015-density` | `GLW4.D-DA.CHK` | birds per km² | 2,094,660 | 153,504 |

The number layer adds up to 21,617.9 million chickens; 279,711 of its pixels are 0.

## Quick start

Python, with `duckdb` and `rasterio`. It prints the global total above:

```python
import duckdb, rasterio
href = duckdb.execute("""
    SELECT assets.data.href
    FROM read_parquet('https://data.source.coop/portolan-mirrors/glw4/chickens/items.parquet')
    WHERE id = 'chickens-2015-number'""").fetchone()[0]
with rasterio.open(href) as ds:
    head = ds.read(1, masked=True)
print(f"{head.sum(dtype='float64') / 1e6:,.1f} million birds in 2015")
```

## Map

The default style paints the density overview over a grey basemap, in FAO's `D-DA-BIRDS` colour map; the thumbnail frames the eastern United States. Its 9 classes run from above 0 to 1 birds/km² (`#fff5d1`) to above 10000 birds/km² (`#610000`); the overview asset's `glw4:legend` lists them all. Zero and nodata are transparent.

## Where they were kept

The ten largest national totals in the number layer, by the catalog README's [country recipe](../README.md#quick-start-cattle-per-country) with this collection's `chickens-2015-number` item:

| Country | Chickens | Share |
|---|---:|---:|
| China | 4,652.0 million | 21.5% |
| United States of America | 1,992.4 million | 9.2% |
| Indonesia | 1,894.0 million | 8.8% |
| Brazil | 1,324.7 million | 6.1% |
| Iran | 932.1 million | 4.3% |
| India | 749.3 million | 3.5% |
| Mexico | 531.9 million | 2.5% |
| Russia | 473.6 million | 2.2% |
| Pakistan | 468.6 million | 2.2% |
| Myanmar | 311.3 million | 1.4% |

193 countries hold any; 73.6 million chickens fall outside every country polygon.

## Limitations

- A model, not a census: FAO distributes sub-national census counts with Random Forest weights (see the [catalog README](../README.md#method)). A pixel value is an estimate.
- One year, 2015. GLW4 has no time series in FAO's bucket.
- The density layer has data wherever the number layer has data (2,094,660 pixels), zero included.

## Cite

Dataset: Gilbert, M., Cinardi, G., Da Re, D., Wint, W. G. R., Wisser, D. & Robinson, T. P. (2022). Global chickens distribution in 2015 (5 minutes of arc). Harvard Dataverse, V1. https://doi.org/10.7910/DVN/SXHLF3

Method: Gilbert, M., Nicolas, G., Cinardi, G., Van Boeckel, T. P., Vanwambeke, S. O., Wint, G. R. W. & Robinson, T. P. (2018). Global distribution data for cattle, buffaloes, horses, sheep, goats, pigs, chickens and ducks in 2010. Scientific Data 5, 180227. https://doi.org/10.1038/sdata.2018.227

## Licence and provenance

[Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/), as FAO's [catalog record](https://data.apps.fao.org/catalog/iso/15f8c56c-5499-45d5-bd89-59ef6c026704) states; credit FAO. The files come from FAO's bucket `fao-gismgr-glw4-data`, found through the [GISMGR API](https://data.apps.fao.org/gismgr/api/v2/catalog/workspaces/GLW4/mapsets). `tools/sync.py` reads the listing weekly; `glw4:source_updated` in [collection.json](collection.json) is FAO's upload time.

Agents: read [AGENTS.md](AGENTS.md).
