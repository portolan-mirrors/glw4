"""Totals per country of a number layer, with Natural Earth 1:50m countries.

The countries come from the Natural Earth GeoParquet of the Portolan
catalog at parquetry.geomermaids.com (version 5.1.2, pinned in the URL).
Each country is rasterized onto the GLW4 grid by pixel centre, as the
catalog README's recipe does, so a pixel belongs to one country or to none.

    python tools/countries.py <number layer.tif>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from build_catalog import NE_COUNTRIES  # noqa: E402

TOP = 10


def zones(transform, shape) -> tuple:
    """(zone array, names): zone i + 1 is names[i]; 0 is no country."""
    import duckdb
    from rasterio.features import rasterize

    con = duckdb.connect()
    con.sql("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;")
    rows = con.execute(f"SELECT NAME, ST_AsGeoJSON(geometry) FROM read_parquet('{NE_COUNTRIES}')"
                       " ORDER BY NAME").fetchall()
    if len(rows) < 200:
        raise SystemExit(f"{NE_COUNTRIES}: {len(rows)} countries, expected about 240")
    z = rasterize(((json.loads(g), i + 1) for i, (_, g) in enumerate(rows)),
                  out_shape=shape, transform=transform, dtype="int32")
    return z, [name for name, _ in rows]


def totals(path: Path, zone_cache: dict) -> dict:
    """The ten largest country totals, the rest, and the share outside countries."""
    import numpy as np
    import rasterio

    with rasterio.open(path) as ds:
        values = ds.read(1, masked=True).filled(0).astype("float64")
        key = (tuple(ds.transform), ds.shape)
        if key not in zone_cache:
            zone_cache[key] = zones(ds.transform, ds.shape)
    z, names = zone_cache[key]
    sums = np.bincount(z.ravel(), weights=values.ravel(), minlength=len(names) + 1)
    order = [int(i) for i in np.argsort(-sums[1:], kind="stable")[:TOP]]
    return {"top": [[names[i], float(sums[i + 1])] for i in order],
            "no_country": float(sums[0]), "total": float(sums.sum()),
            "countries_with_any": int((sums[1:] > 0).sum())}


if __name__ == "__main__":
    print(json.dumps(totals(Path(sys.argv[1]), {}), indent=2))
