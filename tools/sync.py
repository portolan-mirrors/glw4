#!/usr/bin/env python3
"""Detect changes in FAO's GLW4 bucket and rebuild what they touch.

1. Read the state the catalog was built from: the published
   ``sync/upstream.json`` (``--from-published``, as CI does) or the local
   ``work/state/upstream.json``.
2. List FAO's bucket and read the GISMGR raster records (tools/upstream.py):
   three small JSON calls.
3. With no new, replaced or removed file, no changed raster record and no
   stale overview or thumbnail, stop: nothing is downloaded or rebuilt.
4. Otherwise download each new or replaced file (its MD5 is checked against
   the listing), record its header and statistics, rebuild the overview and
   thumbnail of only the collections whose density file, colour map or frame
   changed, rebuild the tree (tools/build_catalog.py), and rerun the
   README's cattle-per-country recipe when the cattle number layer changed.

``--force`` re-describes every file and rebuilds every derivative.

Writes ``work/sync/summary.json`` and, under GitHub Actions, the step
output ``changed=true|false``.

    python tools/sync.py                    # against the local state
    python tools/sync.py --from-published   # against the published state
    python tools/sync.py --force
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_catalog as bc  # noqa: E402
import countries  # noqa: E402
import make_overview  # noqa: E402
import make_thumbnail  # noqa: E402
import upstream  # noqa: E402

CACHE = ROOT / "work" / "cache"
SUMMARY = ROOT / "work" / "sync" / "summary.json"
IDENTITY = ("size", "md5", "generation")
EARTH_RADIUS_KM = 6371.0088


def published_state() -> dict:
    """The state the published catalog was built from; {} before the first publish."""
    url = f"{bc.PUBLIC}/sync/upstream.json"
    try:
        return json.loads(urllib.request.urlopen(url, timeout=120).read())
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            print(f"{url}: not published yet; starting from an empty state")
            return {}
        raise SystemExit(f"{url}: HTTP {exc.code}") from exc


def cached(key: str, rec: dict) -> Path:
    return upstream.download(key, rec, CACHE / key)


def compare(state: dict, code: str) -> dict:
    """Pixels the number layer fills and the density layer leaves as nodata."""
    import numpy as np
    import rasterio

    nkey, nrec = bc.file_of(state, bc.NUMBER, code)
    dkey, drec = bc.file_of(state, bc.DENSITY, code)
    with rasterio.open(cached(nkey, nrec)) as n, rasterio.open(cached(dkey, drec)) as d:
        if n.shape != d.shape or n.transform != d.transform:
            raise SystemExit(f"{code}: the number and density files are on different grids")
        a, b = n.read(1, masked=True), d.read(1, masked=True)
    only = ~np.ma.getmaskarray(a) & np.ma.getmaskarray(b)
    # Pixel area on a sphere of the mean Earth radius, per row.
    t = n.transform
    top = np.radians(t.f + t.e * np.arange(n.height))
    area = EARTH_RADIUS_KM ** 2 * np.radians(t.a) * np.abs(np.sin(top) - np.sin(top + np.radians(t.e)))
    both = ~np.ma.getmaskarray(a) & ~np.ma.getmaskarray(b) & (a.data > 0)
    per_km2 = (a.data.astype("float64") / area[:, None])[both]
    ratio = b.data.astype("float64")[both] / per_km2
    return {"number_md5": nrec["md5"], "number_only_pixels": int(only.sum()),
            "number_only_head": float(a.data[only].astype("float64").sum()),
            "density_ratio_median": float(np.median(ratio))}


def country_output() -> list[str] | None:
    """Run the README's country recipe against the local tree; None if it fails."""
    code = "\n".join(bc.country_recipe()[1:-1])
    local = (bc.CATALOG / "cattle" / "items.parquet").resolve()
    code = code.replace(f"{bc.PUBLIC}/cattle/items.parquet", str(local))
    env = {k: v for k, v in os.environ.items() if k != "AWS_PROFILE"}
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                          env=env, timeout=900)
    if proc.returncode != 0:
        print(f"warning: the country recipe failed; the README omits its output:\n"
              f"{proc.stderr.strip()[-500:]}")
        return None
    return proc.stdout.rstrip("\n").splitlines()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from-published", action="store_true")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    if args.from_published:
        prev = published_state()
    elif bc.STATE_FILE.exists():
        prev = json.loads(bc.STATE_FILE.read_text())
    else:
        prev = {}
    snap = upstream.snapshot()
    old_files = prev.get("files", {})
    state = {
        "synced": prev.get("synced"),
        "files": {},
        "mapsets": snap["mapsets"],
        "overviews": dict(prev.get("overviews", {})),
        "thumbnails": dict(prev.get("thumbnails", {})),
        "country_cattle_top10": prev.get("country_cattle_top10"),
        "countries": dict(prev.get("countries", {})),
    }
    species = bc.load_species()
    # Only the files tools/species.json describes are mirrored. Every other
    # .tif in the listing is reported (unmirrored_files; a GISMGR raster record
    # that no collection uses also in undocumented_codes, as mapset/code) and
    # stays out of the state, so it neither blocks the gate nor counts as a
    # change every week.
    mirrored = {snap["mapsets"].get(m, {}).get("rasters", {}).get(sp["code"], {}).get("key")
                for sp in species for m in bc.measures(sp)}
    added, replaced = [], []
    for key, rec in snap["files"].items():
        if key not in mirrored:
            continue
        old = old_files.get(key)
        same = old is not None and all(old.get(k) == rec[k] for k in IDENTITY) \
            and old.get("described_md5") == rec["md5"]
        if same and not args.force:
            state["files"][key] = old
            continue
        (replaced if old else added).append(key)
        state["files"][key] = dict(rec, **upstream.describe(cached(key, rec)),
                                   described_md5=rec["md5"])
    removed = sorted(set(old_files) - set(state["files"]))
    records_changed = prev.get("mapsets") != snap["mapsets"]

    recomputed: list[str] = []
    documented = {(m, sp["code"]) for sp in species for m in bc.measures(sp)}
    undocumented = sorted(f"{m}/{c}" for m, rec in snap["mapsets"].items()
                          for c in rec["rasters"] if (m, c) not in documented)
    unmirrored = sorted(set(snap["files"]) - mirrored)
    for s in species:
        if s["kind"] != "species":
            continue
        dkey, drec = bc.file_of(state, bc.DENSITY, s["code"])
        _, nrec = bc.file_of(state, bc.NUMBER, s["code"])
        if args.force or drec.get("compare", {}).get("number_md5") != nrec["md5"]:
            drec["compare"] = compare(state, s["code"])
            recomputed.append(f"compare/{s['code']}")

    zone_cache: dict = {}
    for s in species:
        if s["kind"] != "species":
            continue
        nkey, nrec = bc.file_of(state, bc.NUMBER, s["code"])
        rec = state["countries"].get(s["code"], {})
        if args.force or rec.get("number_md5") != nrec["md5"]:
            state["countries"][s["code"]] = dict(countries.totals(cached(nkey, nrec), zone_cache),
                                                 number_md5=nrec["md5"])
            recomputed.append(f"countries/{s['code']}")

    rebuilt = []
    for s in species:
        cid = s["id"]
        dkey, drec = bc.file_of(state, bc.DENSITY, s["code"])
        ov = state["overviews"].get(cid, {})
        th = state["thumbnails"].get(cid, {})
        ov_out = bc.CATALOG / cid / "overview.tif"
        thumb = bc.CATALOG / cid / "thumbnail.png"
        ov_stale = args.force or ov.get("source") != dkey \
            or ov.get("source_md5") != drec["md5"] \
            or ov.get("definition") != make_overview.definition_digest(s["style"])
        th_stale = ov_stale or th.get("overview_md5") != ov.get("md5") \
            or th.get("frame") != s["frame"][:3] or not thumb.exists() \
            or bc.md5_file(thumb) != th.get("md5")
        # The thumbnail is drawn from the overview, so a missing local overview
        # (a fresh clone) is rebuilt first; the record then names that build.
        if ov_stale or (th_stale and (not ov_out.exists()
                                      or bc.md5_file(ov_out) != ov.get("md5"))):
            ov = make_overview.build(cached(dkey, drec), ov_out, s["style"])
            ov.update(source=dkey, source_md5=drec["md5"])
            state["overviews"][cid] = ov
            th_stale = th_stale or th.get("overview_md5") != ov["md5"]
        if th_stale:
            make_thumbnail.render(ov_out, thumb, *s["frame"][:3])
            state["thumbnails"][cid] = {"size": thumb.stat().st_size,
                                        "md5": bc.md5_file(thumb),
                                        "overview_md5": ov["md5"], "frame": s["frame"][:3]}
        if ov_stale or th_stale:
            rebuilt.append(cid)

    cattle_key, _ = bc.file_of(state, bc.NUMBER, "CTL")
    changed = bool(added or replaced or removed or records_changed or rebuilt or recomputed)
    summary = {"added": added, "replaced": replaced, "removed": removed,
               "records_changed": records_changed, "derivatives_rebuilt": rebuilt,
               "recomputed": recomputed,
               "undocumented_codes": undocumented, "unmirrored_files": unmirrored,
               "changed": changed}
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    if not changed:
        print("no change upstream; nothing rebuilt")
        if prev:
            bc.STATE_DIR.mkdir(parents=True, exist_ok=True)
            bc.STATE_FILE.write_text(json.dumps(prev, indent=1, sort_keys=True) + "\n")
    else:
        state["synced"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        bc.STATE_DIR.mkdir(parents=True, exist_ok=True)
        rerun_country = args.force or cattle_key in added + replaced \
            or not state["country_cattle_top10"]
        if rerun_country:
            state["country_cattle_top10"] = None
        bc.STATE_FILE.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n")
        bc.build()
        if rerun_country:
            state["country_cattle_top10"] = country_output()
            bc.STATE_FILE.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n")
            bc.build()
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            out.write(f"changed={'true' if changed else 'false'}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
