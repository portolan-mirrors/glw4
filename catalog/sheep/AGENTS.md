# GLW4 sheep, 2015: agent guide

Read the [catalog agent guide](../AGENTS.md) first: items, nodata, CRS and the country join are there.

- Totals come from `sheep-2015-number` (head per pixel); `sheep-2015-density` (head per km²) is for maps.
- The density layer leaves out 1,324,880 pixels that the number layer fills, holding 11.9 million sheep (1.0% of the total); its smallest value is 1 head/km². Map the density, but sum the number layer.
- 193 Natural Earth countries hold any sheep; the largest totals are China (162.4 million, 13.7%), Australia (70.8 million, 6.0%), India (69.6 million, 5.9%), Iran (44.8 million, 3.8%), Nigeria (41.6 million, 3.5%). 1.6 million sheep fall outside every country polygon.
- Recipe, sheep in the Mediterranean and the Middle East: the catalog guide's [window read](../AGENTS.md#read-a-region) with `parquet` set to `https://data.source.coop/portolan-mirrors/glw4/sheep/items.parquet` and `box = (10, 23, 60, 50)`, the thumbnail's frame rounded out to whole degrees.
- Related: [GLW4 goats, 2015](../goats/AGENTS.md), FAO describes both as small ruminants.
