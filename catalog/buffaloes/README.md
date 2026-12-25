# GLW4 buffaloes, 2015

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/glw4/buffaloes/collection.json) · [Source repository](https://github.com/portolan-mirrors/glw4) · [Report a problem](https://github.com/portolan-mirrors/glw4/issues) · [Hosting repository](https://source.coop/portolan-mirrors/glw4)

Where buffaloes were kept in 2015, as modelled by FAO's Gridded Livestock of the World v4 (GLW4) at 5 arc minutes (about 10 km at the equator). FAO describes the species (from its GISMGR species list):

> The water buffalo (Bubalus bubalis) is a large bovine species originating in Asia; not to be confused with the wild African buffalo (Syncerus caffer). Whilst its distribution is still concentrated largely in Asia small populations also exist in most other parts of the world. The vast majority of buffaloes are raised in labor-intensive, small family farms, where they provide milk and serve important functions as draft animals, particularly in rice production. Buffalo milk has important nutritional value; it has twice the calorific content of cow’s milk, is extremely rich in calcium and is a good source of minerals like magnesium, potassium and phosphorus.

Two items, both FAO GeoTIFFs linked in place:

| Item | FAO code | Values | Pixels with data | Largest value |
|---|---|---|---|---|
| `buffaloes-2015-number` | `GLW4.N-DA-10KM.BFL` | head per pixel | 1,324,326 | 109,605 |
| `buffaloes-2015-density` | `GLW4.D-DA.BFL` | head per km² | 101,099 | 1,451 |

The number layer adds up to 200.2 million buffaloes; 434,835 of its pixels are 0.

## Quick start

Python, with `duckdb` and `rasterio`. It prints the global total above:

```python
import duckdb, rasterio
href = duckdb.execute("""
    SELECT assets.data.href
    FROM read_parquet('https://data.source.coop/portolan-mirrors/glw4/buffaloes/items.parquet')
    WHERE id = 'buffaloes-2015-number'""").fetchone()[0]
with rasterio.open(href) as ds:
    head = ds.read(1, masked=True)
print(f"{head.sum(dtype='float64') / 1e6:,.1f} million head in 2015")
```

## Map

The default style paints the density overview over a grey basemap, in FAO's `D-DA` colour map; the thumbnail frames South Asia. Its 8 classes run from above 0 to 1 head/km² (`#fff5d1`) to above 250 head/km² (`#610000`); the overview asset's `glw4:legend` lists them all. Zero and nodata are transparent.

## Where they were kept

The ten largest national totals in the number layer, by the catalog README's [country recipe](../README.md#quick-start-cattle-per-country) with this collection's `buffaloes-2015-number` item:

| Country | Buffaloes | Share |
|---|---:|---:|
| India | 110.5 million | 55.2% |
| Pakistan | 35.4 million | 17.7% |
| China | 27.0 million | 13.5% |
| Nepal | 5.3 million | 2.6% |
| Egypt | 3.7 million | 1.8% |
| Myanmar | 3.5 million | 1.7% |
| Philippines | 2.8 million | 1.4% |
| Vietnam | 2.5 million | 1.3% |
| Bangladesh | 1.4 million | 0.7% |
| Brazil | 1.4 million | 0.7% |

96 countries hold any; 0.2 million buffaloes fall outside every country polygon.

## Limitations

- A model, not a census: FAO distributes sub-national census counts with Random Forest weights (see the [catalog README](../README.md#method)). A pixel value is an estimate.
- One year, 2015. GLW4 has no time series in FAO's bucket.
- The density layer leaves out 1,223,227 pixels that the number layer fills, holding 2.2 million buffaloes (1.1% of the total); its smallest value is 1.00006 head/km². Map the density, but sum the number layer.

## Cite

Dataset: Gilbert, M., Cinardi, G., Da Re, D., Wint, W. G. R., Wisser, D. & Robinson, T. P. (2022). Global buffaloes distribution in 2015 (5 minutes of arc). Harvard Dataverse, V1. https://doi.org/10.7910/DVN/I1WCAB

Method: Gilbert, M., Nicolas, G., Cinardi, G., Van Boeckel, T. P., Vanwambeke, S. O., Wint, G. R. W. & Robinson, T. P. (2018). Global distribution data for cattle, buffaloes, horses, sheep, goats, pigs, chickens and ducks in 2010. Scientific Data 5, 180227. https://doi.org/10.1038/sdata.2018.227

## Licence and provenance

[Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/), as FAO's [catalog record](https://data.apps.fao.org/catalog/iso/15f8c56c-5499-45d5-bd89-59ef6c026704) states; credit FAO. The files come from FAO's bucket `fao-gismgr-glw4-data`, found through the [GISMGR API](https://data.apps.fao.org/gismgr/api/v2/catalog/workspaces/GLW4/mapsets). `tools/sync.py` reads the listing weekly; `glw4:source_updated` in [collection.json](collection.json) is FAO's upload time.

Agents: read [AGENTS.md](AGENTS.md).
