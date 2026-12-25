# GLW4 ducks, 2015: agent guide

Read the [catalog agent guide](../AGENTS.md) first: items, nodata, CRS and the country join are there.

- Totals come from `ducks-2015-number` (birds per pixel); `ducks-2015-density` (birds per km²) is for maps.
- The density layer has data wherever the number layer has data (1,745,710 pixels), zero included.
- FAO's colour map for ducks counts birds, with classes up to 10,000 birds/km²; the mammals' map stops at 250 head/km².
- 157 Natural Earth countries hold any ducks; the largest totals are China (673.8 million, 59.4%), Vietnam (68.6 million, 6.1%), Bangladesh (49.5 million, 4.4%), Indonesia (45.0 million, 4.0%), Russia (29.7 million, 2.6%). 5.2 million ducks fall outside every country polygon.
- Recipe, ducks in Southeast Asia: the catalog guide's [window read](../AGENTS.md#read-a-region) with `parquet` set to `https://data.source.coop/portolan-mirrors/glw4/ducks/items.parquet` and `box = (91, 6, 121, 26)`, the thumbnail's frame rounded out to whole degrees.
- Related: [GLW4 chickens, 2015](../chickens/AGENTS.md), the other poultry layer, counted in birds with the same colour map.
