# GLW4 chickens, 2015: agent guide

Read the [catalog agent guide](../AGENTS.md) first: items, nodata, CRS and the country join are there.

- Totals come from `chickens-2015-number` (birds per pixel); `chickens-2015-density` (birds per km²) is for maps.
- The density layer has data wherever the number layer has data (2,094,660 pixels), zero included.
- FAO's colour map for chickens counts birds, with classes up to 10,000 birds/km²; the mammals' map stops at 250 head/km².
- 193 Natural Earth countries hold any chickens; the largest totals are China (4,652.0 million, 21.5%), United States of America (1,992.4 million, 9.2%), Indonesia (1,894.0 million, 8.8%), Brazil (1,324.7 million, 6.1%), Iran (932.1 million, 4.3%). 73.6 million chickens fall outside every country polygon.
- Recipe, chickens in the eastern United States: the catalog guide's [window read](../AGENTS.md#read-a-region) with `parquet` set to `https://data.source.coop/portolan-mirrors/glw4/chickens/items.parquet` and `box = (-108, 26, -72, 46)`, the thumbnail's frame rounded out to whole degrees.
- Related: [GLW4 ducks, 2015](../ducks/AGENTS.md), the other poultry layer, counted in birds with the same colour map.
- Related: [GLW4 pigs, 2015](../pigs/AGENTS.md), Gilbert et al. (2015) model intensively farmed chickens and pigs together.
