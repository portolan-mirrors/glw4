# GLW4 horses, 2015: agent guide

Read the [catalog agent guide](../AGENTS.md) first: items, nodata, CRS and the country join are there.

- Totals come from `horses-2015-number` (head per pixel); `horses-2015-density` (head per km²) is for maps.
- The density layer has data wherever the number layer has data (2,031,270 pixels), zero included.
- 179 Natural Earth countries hold any horses; the largest totals are United States of America (10.3 million, 17.8%), Mexico (6.4 million, 11.0%), Brazil (5.5 million, 9.6%), China (4.3 million, 7.4%), Mongolia (3.3 million, 5.7%). 0.1 million horses fall outside every country polygon.
- Recipe, horses in Mexico and Central America: the catalog guide's [window read](../AGENTS.md#read-a-region) with `parquet` set to `https://data.source.coop/portolan-mirrors/glw4/horses/items.parquet` and `box = (-109, 7, -81, 26)`, the thumbnail's frame rounded out to whole degrees.
- Related: [GLW4 cattle, 2015](../cattle/AGENTS.md), the other large animal counted in head under the same colour map.
