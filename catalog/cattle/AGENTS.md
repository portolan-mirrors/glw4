# GLW4 cattle, 2015: agent guide

Read the [catalog agent guide](../AGENTS.md) first: items, nodata, CRS and the country join are there.

- Totals come from `cattle-2015-number` (head per pixel); `cattle-2015-density` (head per km²) is for maps.
- The density layer leaves out 1,063,211 pixels that the number layer fills, holding 12.6 million cattle (0.9% of the total); its smallest value is 1 head/km². Map the density, but sum the number layer.
- 196 Natural Earth countries hold any cattle; the largest totals are Brazil (215.2 million, 14.8%), India (190.7 million, 13.1%), United States of America (89.1 million, 6.1%), China (63.1 million, 4.3%), Ethiopia (57.8 million, 4.0%). 1.7 million cattle fall outside every country polygon.
- Recipe, cattle in central and eastern Brazil: the catalog guide's [window read](../AGENTS.md#read-a-region) with `parquet` set to `https://data.source.coop/portolan-mirrors/glw4/cattle/items.parquet` and `box = (-72, -27, -32, 0)`, the thumbnail's frame rounded out to whole degrees.
- Related: [GLW4 buffaloes, 2015](../buffaloes/AGENTS.md), FAO describes cattle as large ruminants and the water buffalo as a large bovine.
- Related: [GLW4 horses, 2015](../horses/AGENTS.md), the other large animal counted in head under the same colour map.
