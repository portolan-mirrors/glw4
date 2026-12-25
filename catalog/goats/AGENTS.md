# GLW4 goats, 2015: agent guide

Read the [catalog agent guide](../AGENTS.md) first: items, nodata, CRS and the country join are there.

- Totals come from `goats-2015-number` (head per pixel); `goats-2015-density` (head per km²) is for maps.
- The density layer leaves out 1,471,451 pixels that the number layer fills, holding 11.6 million goats (1.1% of the total); its smallest value is 1.00001 head/km². Map the density, but sum the number layer.
- 192 Natural Earth countries hold any goats; the largest totals are China (141.7 million, 14.1%), India (140.6 million, 13.9%), Nigeria (72.4 million, 7.2%), Pakistan (69.2 million, 6.9%), Bangladesh (55.6 million, 5.5%). 1.3 million goats fall outside every country polygon.
- Recipe, goats in the Sahel and East Africa: the catalog guide's [window read](../AGENTS.md#read-a-region) with `parquet` set to `https://data.source.coop/portolan-mirrors/glw4/goats/items.parquet` and `box = (-3, -9, 47, 24)`, the thumbnail's frame rounded out to whole degrees.
- Related: [GLW4 sheep, 2015](../sheep/AGENTS.md), FAO describes both as small ruminants.
