# GLW4 buffaloes, 2015: agent guide

Read the [catalog agent guide](../AGENTS.md) first: items, nodata, CRS and the country join are there.

- Totals come from `buffaloes-2015-number` (head per pixel); `buffaloes-2015-density` (head per km²) is for maps.
- The density layer leaves out 1,223,227 pixels that the number layer fills, holding 2.2 million buffaloes (1.1% of the total); its smallest value is 1.00006 head/km². Map the density, but sum the number layer.
- 96 Natural Earth countries hold any buffaloes; the largest totals are India (110.5 million, 55.2%), Pakistan (35.4 million, 17.7%), China (27.0 million, 13.5%), Nepal (5.3 million, 2.6%), Egypt (3.7 million, 1.8%). 0.2 million buffaloes fall outside every country polygon.
- Recipe, buffaloes in South Asia: the catalog guide's [window read](../AGENTS.md#read-a-region) with `parquet` set to `https://data.source.coop/portolan-mirrors/glw4/buffaloes/items.parquet` and `box = (66, 10, 103, 33)`, the thumbnail's frame rounded out to whole degrees.
- Related: [GLW4 cattle, 2015](../cattle/AGENTS.md), FAO describes cattle as large ruminants and the water buffalo as a large bovine.
