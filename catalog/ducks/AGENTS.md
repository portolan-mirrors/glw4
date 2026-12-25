# GLW4 ducks, 2015: agent guide

Read the [catalog agent guide](../AGENTS.md) first: items, nodata, CRS and the country join are there.

- `ducks-2015-number`: birds per pixel; 1,745,710 pixels with data, the largest 807,941. Sum this one.
- `ducks-2015-density`: birds per km²; 1,745,710 pixels with data, from 0 to 11,627.
- The density layer has data wherever the number layer has data (1,745,710 pixels), zero included.
- FAO's colour map for ducks counts birds, with classes up to 10,000 birds/km²; the mammals' map stops at 250 head/km².
- 157 Natural Earth countries hold any ducks; the largest totals are China (673.8 million, 59.4%), Vietnam (68.6 million, 6.1%), Bangladesh (49.5 million, 4.4%), Indonesia (45.0 million, 4.0%), Russia (29.7 million, 2.6%). 5.2 million ducks fall outside every country polygon.
- Related: [GLW4 chickens, 2015](../chickens/AGENTS.md), the other poultry layer, counted in birds with the same colour map.
