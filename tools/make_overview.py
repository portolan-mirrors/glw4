"""Build a collection's overview COG from FAO's density layer.

The overview is a picture of FAO's ``D-DA`` raster for the collection's
species (animals per km2, or livestock units per km2 for ``ALL-LU``), on the
same 5 arc-minute grid (4320 x 2160 pixels). Each pixel is classed with
FAO's own GISMGR colour map for that layer (``palettes`` in
tools/species.json, copied from FAO's style JSON) and written as an 8-bit
RGBA COG with each band's statistics embedded. Nodata and zero are
transparent, so the basemap shows where FAO maps no animals.

Classes are upper-inclusive, as FAO's colour map reads: a value of exactly 5
falls in the "1 - 5" class.

    python tools/make_overview.py <cache file> <out.tif> <palette code>
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import rasterio
import rasterio.shutil
from rasterio.enums import ColorInterp

ROOT = Path(__file__).resolve().parent.parent
SPECIES = ROOT / "tools" / "species.json"


def palette(code: str) -> list[dict]:
    return json.loads(SPECIES.read_text())["palettes"][code]["classes"]


def definition_digest(code: str) -> str:
    """Changes whenever the classes or colours of ``code`` change."""
    blob = json.dumps(palette(code), sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()[:16]


def classify(values: np.ma.MaskedArray, classes: list[dict]) -> np.ndarray:
    """Class number per pixel, 1-based; 0 for nodata, zero and non-finite."""
    edges = [c["max"] for c in classes[:-1]]
    filled = values.filled(np.nan).astype("float64")
    cls = (np.digitize(filled, edges, right=True) + 1).astype("uint8")
    cls[np.ma.getmaskarray(values) | ~np.isfinite(filled) | (filled <= 0)] = 0
    return cls


def rgba(cls: np.ndarray, classes: list[dict]) -> np.ndarray:
    lut = np.zeros((256, 4), np.uint8)
    for i, c in enumerate(classes, 1):
        hx = c["color"].lstrip("#")
        lut[i] = (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16), 255)
    return lut[cls].transpose(2, 0, 1)


def build(src: Path, out: Path, code: str) -> dict:
    classes = palette(code)
    with rasterio.open(src) as ds:
        values = ds.read(1, masked=True)
        transform, crs = ds.transform, ds.crs
    cls = classify(values, classes)
    if (cls > 0).mean() < 0.01:
        raise SystemExit(f"{src.name}: under 1% of the overview has data; check the source")
    bands = rgba(cls, classes)
    h, w = cls.shape
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        plain = Path(tmp) / "plain.tif"
        with rasterio.open(plain, "w", driver="GTiff", height=h, width=w, count=4,
                           dtype="uint8", crs=crs, transform=transform, photometric="RGB",
                           alpha="YES", tiled=True, blockxsize=512, blockysize=512) as dst:
            dst.write(bands)
            dst.colorinterp = [ColorInterp.red, ColorInterp.green, ColorInterp.blue,
                               ColorInterp.alpha]
            for i, band in enumerate(bands, 1):
                dst.update_tags(i, STATISTICS_MINIMUM=int(band.min()),
                                STATISTICS_MAXIMUM=int(band.max()),
                                STATISTICS_MEAN=float(band.mean()),
                                STATISTICS_STDDEV=float(band.std()),
                                STATISTICS_VALID_PERCENT=100)
        rasterio.shutil.copy(str(plain), str(out), driver="COG", compress="DEFLATE",
                             overview_resampling="nearest", blocksize=512)
    with rasterio.open(out) as ds:
        if ds.count != 4 or ds.colorinterp[3] != ColorInterp.alpha \
                or "STATISTICS_MEAN" not in ds.tags(1):
            raise SystemExit(f"{out}: the bands or statistics did not survive the COG copy")
        b = ds.bounds
    data = out.read_bytes()
    counts = {str(k): int(v) for k, v in zip(*np.unique(cls, return_counts=True))}
    return {"size": len(data), "md5": hashlib.md5(data).hexdigest(), "shape": [h, w],
            "bbox": [b.left, b.bottom, b.right, b.top], "palette": code,
            "definition": definition_digest(code), "class_counts": counts}


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    print(json.dumps(build(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]), indent=2))
