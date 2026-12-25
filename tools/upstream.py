"""Read FAO's GLW4 storage: the listing, the raster records and the files.

FAO serves GLW4 (reference year 2015) from its GIS Manager (GISMGR) workspace
``GLW4``. The GeoTIFFs sit in the public Google Cloud Storage bucket
``fao-gismgr-glw4-data``; every call here is anonymous.

* The bucket listing (Cloud Storage JSON API, one or two calls) gives each
  object's size, MD5, generation and update time. A changed generation or
  MD5 is the change signal tools/sync.py acts on.
* The GISMGR catalog API gives each mapset's unit and description, and each
  raster's species, data type, nodata value, grid and download URL.

Two mapsets are mirrored, both dasymetric (``DA``) layers:

* ``N-DA-10KM``: animals per pixel (FAO: "the total number of animal per
  pixel"), one raster per species;
* ``D-DA``: animals per km2 (``measureUnit`` ``head/km²``), one raster per
  species plus ``ALL-LU``, all livestock in livestock units.

    python tools/upstream.py            # print the snapshot as JSON
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

BUCKET = "fao-gismgr-glw4-data"
HTTPS = f"https://storage.googleapis.com/{BUCKET}"
LIST_API = f"https://storage.googleapis.com/storage/v1/b/{BUCKET}/o"
PREFIX = "DATA/GLW4/MAPSET/"
GISMGR = "https://data.apps.fao.org/gismgr/api/v2/catalog/workspaces/GLW4"
MAPSETS = ("N-DA-10KM", "D-DA")
USER_AGENT = "portolan-mirrors-glw4 (+https://github.com/portolan-mirrors/glw4)"


def get_json(url: str, attempts: int = 5) -> dict:
    """GET a JSON document, retrying transient failures."""
    for attempt in range(1, attempts + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.load(resp)
        except (OSError, ValueError) as exc:
            if attempt == attempts:
                raise SystemExit(f"cannot read {url}: {exc}")
            time.sleep(2 ** attempt)
    raise AssertionError("unreachable")


def md5_hex(b64: str) -> str:
    """Cloud Storage's base64 md5Hash as a hex digest."""
    return base64.b64decode(b64).hex()


def listing() -> dict[str, dict]:
    """Every GeoTIFF of the mirrored mapsets: key to size, MD5, generation, updated."""
    out: dict[str, dict] = {}
    token = None
    while True:
        query = {"prefix": PREFIX, "maxResults": "1000",
                 "fields": "items(name,size,md5Hash,generation,updated),nextPageToken"}
        if token:
            query["pageToken"] = token
        page = get_json(f"{LIST_API}?{urllib.parse.urlencode(query)}")
        for obj in page.get("items", []):
            key = obj["name"]
            parts = key[len(PREFIX):].split("/")
            if len(parts) != 2 or parts[0] not in MAPSETS or not key.endswith(".tif"):
                continue
            if "md5Hash" not in obj:
                raise SystemExit(f"{key}: the listing gives no MD5 (composite object?)")
            out[key] = {"size": int(obj["size"]), "md5": md5_hex(obj["md5Hash"]),
                        "generation": obj["generation"], "updated": obj["updated"]}
        token = page.get("nextPageToken")
        if not token:
            return dict(sorted(out.items()))


def mapsets() -> dict[str, dict]:
    """The GISMGR record of each mapset and of each of its rasters."""
    out = {}
    for code in MAPSETS:
        meta = get_json(f"{GISMGR}/mapsets/{code}")["response"]
        page = get_json(f"{GISMGR}/mapsets/{code}/rasters?pageSize=200")["response"]
        if page.get("hasNext"):
            raise SystemExit(f"{code}: more than 200 rasters; page through them")
        rasters = {}
        for r in page["items"]:
            species = [d["member"]["code"] for d in r["dimensions"]
                       if d["code"] == "A-SPECIES"]
            if len(species) != 1:
                raise SystemExit(f"{r['code']}: expected one species member, got {species}")
            url = r["downloadUrl"]
            if not url.startswith(f"{HTTPS}/{PREFIX}"):
                raise SystemExit(f"{r['code']}: download URL {url} is outside {HTTPS}/{PREFIX}")
            rasters[species[0]] = {
                "code": r["code"],
                "key": url[len(HTTPS) + 1:],
                "data_type": r["dataType"],
                "nodata": r["noDataValue"],
                "width": r["width"],
                "height": r["height"],
                "transform": r["affineTransform"],
                "epsg": r["srs"]["epsg"],
                "measure_unit": r.get("measureUnit"),
            }
        out[code] = {
            "caption": meta["caption"],
            "description": meta["description"],
            "measure_caption": meta.get("measureCaption"),
            "measure_unit": meta.get("measureUnit"),
            "rasters": dict(sorted(rasters.items())),
        }
    return out


def snapshot() -> dict:
    """The listing and the mapset records, checked against each other."""
    files = listing()
    sets = mapsets()
    for code, m in sets.items():
        for species, r in m["rasters"].items():
            if r["key"] not in files:
                raise SystemExit(f"{r['code']}: {r['key']} is not in the bucket listing")
    return {"files": files, "mapsets": sets}


def download(key: str, rec: dict, dest: Path, attempts: int = 5) -> Path:
    """Fetch one object to ``dest`` and verify its size and MD5 against ``rec``."""
    if dest.exists() and dest.stat().st_size == rec["size"] and \
            hashlib.md5(dest.read_bytes()).hexdigest() == rec["md5"]:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    # Pin the generation, so a file replaced during the run is not mixed up
    # with the listing it was hashed against.
    url = f"{HTTPS}/{urllib.parse.quote(key)}?generation={rec['generation']}"
    for attempt in range(1, attempts + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            digest = hashlib.md5()
            with urllib.request.urlopen(req, timeout=120) as resp, tmp.open("wb") as out:
                while chunk := resp.read(1 << 20):
                    digest.update(chunk)
                    out.write(chunk)
            if tmp.stat().st_size != rec["size"] or digest.hexdigest() != rec["md5"]:
                raise OSError(f"{key}: the download does not match the listing's size and MD5")
            tmp.replace(dest)
            return dest
        except OSError as exc:
            if attempt == attempts:
                raise SystemExit(f"cannot download {key}: {exc}")
            time.sleep(2 ** attempt)
    raise AssertionError("unreachable")


def describe(path: Path) -> dict:
    """Header and valid-pixel statistics of one GeoTIFF."""
    import rasterio

    with rasterio.open(path) as ds:
        if ds.count != 1:
            raise SystemExit(f"{path.name}: {ds.count} bands, expected 1")
        a = ds.read(1, masked=True)
        tags = ds.tags(ns="IMAGE_STRUCTURE")
        header = {
            "width": ds.width,
            "height": ds.height,
            "transform": [ds.transform.a, ds.transform.b, ds.transform.c,
                          ds.transform.d, ds.transform.e, ds.transform.f],
            "crs": ds.crs.to_string() if ds.crs else None,
            "data_type": ds.dtypes[0],
            "nodata": ds.nodata,
            "layout": tags.get("LAYOUT"),
            "compression": tags.get("COMPRESSION"),
            "block": list(ds.block_shapes[0]),
            "overviews": ds.overviews(1),
        }
    valid = a.compressed().astype("float64")
    if valid.size == 0:
        raise SystemExit(f"{path.name}: no valid pixel")
    stats = {
        "minimum": float(valid.min()),
        "maximum": float(valid.max()),
        "mean": float(valid.mean()),
        "stddev": float(valid.std()),
        "valid_percent": round(100.0 * valid.size / a.size, 4),
        "valid_pixels": int(valid.size),
        "zero_pixels": int((valid == 0).sum()),
        "sum": float(valid.sum()),
    }
    return {"header": header, "stats": stats}


if __name__ == "__main__":
    json.dump(snapshot(), sys.stdout, indent=2)
    print()
