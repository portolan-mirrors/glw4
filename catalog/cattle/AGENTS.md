# GLW4 cattle, 2015: agent guide

Read the [catalog agent guide](../AGENTS.md) first: items, nodata, CRS and the country join are there.

- `cattle-2015-number`: head per pixel; 2,094,204 pixels with data, the largest 200,940. Sum this one.
- `cattle-2015-density`: head per km²; 1,030,993 pixels with data, from 1 to 3,634.
- The density layer leaves out 1,063,211 pixels that the number layer fills, holding 12.6 million cattle (0.9% of the total); its smallest value is 1 head/km². Map the density, but sum the number layer.
- 196 Natural Earth countries hold any cattle; the largest totals are Brazil (215.2 million, 14.8%), India (190.7 million, 13.1%), United States of America (89.1 million, 6.1%), China (63.1 million, 4.3%), Ethiopia (57.8 million, 4.0%). 1.7 million cattle fall outside every country polygon.
- Related: [GLW4 buffaloes, 2015](../buffaloes/AGENTS.md), FAO describes cattle as large ruminants and the water buffalo as a large bovine.
- Related: [GLW4 horses, 2015](../horses/AGENTS.md), the other large animal counted in head under the same colour map.
