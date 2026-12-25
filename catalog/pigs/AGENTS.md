# GLW4 pigs, 2015: agent guide

Read the [catalog agent guide](../AGENTS.md) first: items, nodata, CRS and the country join are there.

- Totals come from `pigs-2015-number` (head per pixel); `pigs-2015-density` (head per km²) is for maps.
- The density layer has data wherever the number layer has data (2,086,606 pixels), zero included.
- 181 Natural Earth countries hold any pigs; the largest totals are China (471.1 million, 47.5%), United States of America (68.9 million, 6.9%), Brazil (39.8 million, 4.0%), Spain (28.4 million, 2.9%), Germany (27.6 million, 2.8%). 2.4 million pigs fall outside every country polygon.
- Recipe, pigs in China: the catalog guide's [window read](../AGENTS.md#read-a-region) with `parquet` set to `https://data.source.coop/portolan-mirrors/glw4/pigs/items.parquet` and `box = (89, 19, 126, 40)`, the thumbnail's frame rounded out to whole degrees.
- Related: [GLW4 chickens, 2015](../chickens/AGENTS.md), Gilbert et al. (2015) model intensively farmed chickens and pigs together.
