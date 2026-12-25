#!/usr/bin/env python3
"""tools/sync.py does nothing when nothing changed and only what a change needs.

No network: FAO's listing, the downloads, the file descriptions, the
overview and thumbnail builders and the tree build are replaced with fakes,
and every path the sync writes points into a temporary directory.

Checks:
* an unchanged listing downloads, describes and rebuilds nothing, and says
  ``changed=false``;
* a replaced density file is described again and rebuilds the overview and
  thumbnail of its collection only;
* a changed colour map rebuilds the collections that use it, and no other;
* a mirrored file that disappears from FAO's bucket stops the sync;
* a raster code tools/species.json does not know is reported.
"""
import copy
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_catalog as bc  # noqa: E402
import sync  # noqa: E402

errors: list[str] = []


def check(ok: bool, what: str) -> None:
    print(f"{'ok ' if ok else 'FAIL'} {what}")
    if not ok:
        errors.append(what)


SPECIES = bc.load_species()
PREFIX = "DATA/GLW4/MAPSET"


def fake_snapshot() -> dict:
    files, mapsets = {}, {}
    for mapset in (bc.NUMBER, bc.DENSITY):
        rasters = {}
        for s in SPECIES:
            if mapset not in bc.measures(s):
                continue
            key = f"{PREFIX}/{mapset}/GLW4.{mapset}.{s['code']}.tif"
            files[key] = {"size": 100, "md5": f"{s['code']}-{mapset}-1".ljust(32, "0"),
                          "generation": "1", "updated": "2024-01-29T12:33:01.701Z"}
            rasters[s["code"]] = {"code": f"GLW4.{mapset}.{s['code']}", "key": key}
        mapsets[mapset] = {"measure_unit": "head/km²", "rasters": rasters}
    return {"files": files, "mapsets": mapsets}


calls: dict[str, list] = {}


def reset() -> None:
    for k in ("download", "describe", "overview", "thumbnail", "build", "compare", "countries"):
        calls[k] = []


def fake_describe(path: Path) -> dict:
    calls["describe"].append(path.name)
    return {"header": {}, "stats": {"sum": 1.0}}


def fake_overview(src: Path, out: Path, code: str) -> dict:
    calls["overview"].append(out.parent.name)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(src.name.encode())
    return {"md5": bc.md5_file(out), "size": out.stat().st_size,
            "definition": sync.make_overview.definition_digest(code)}


def fake_render(overview: Path, out: Path, *frame) -> float:
    calls["thumbnail"].append(out.parent.name)
    out.write_bytes(overview.read_bytes() + b"png")
    return 1.0


def fake_cached(key: str, rec: dict) -> Path:
    calls["download"].append(key)
    p = Path(TMP) / "cache" / key
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(rec["md5"])
    return p


def fake_compare(state: dict, code: str) -> dict:
    calls["compare"].append(code)
    _, nrec = bc.file_of(state, bc.NUMBER, code)
    return {"number_md5": nrec["md5"], "number_only_pixels": 0, "number_only_head": 0.0,
            "density_ratio_median": 1.0}


def run(snap: dict, *flags: str) -> dict:
    reset()
    sync.upstream.snapshot = lambda: copy.deepcopy(snap)
    sys.argv = ["sync.py", *flags]
    out = Path(TMP) / "gh_output"
    out.write_text("")
    os.environ["GITHUB_OUTPUT"] = str(out)
    sync.main()
    summary = json.loads(sync.SUMMARY.read_text())
    summary["output"] = out.read_text().strip()
    return summary


with tempfile.TemporaryDirectory() as TMP:
    bc.CATALOG = Path(TMP) / "catalog"
    bc.STATE_DIR = Path(TMP) / "state"
    bc.STATE_FILE = bc.STATE_DIR / "upstream.json"
    sync.SUMMARY = Path(TMP) / "summary.json"
    sync.upstream.describe = fake_describe
    sync.make_overview.build = fake_overview
    sync.make_thumbnail.render = fake_render
    sync.cached = fake_cached
    sync.compare = fake_compare
    sync.countries.totals = lambda path, cache: (
        calls["countries"].append(path.name) or
        {"top": [["Brazil", 1.0]], "no_country": 0.0, "total": 1.0, "countries_with_any": 1})
    sync.country_output = lambda: ["Brazil 1.0 M"]
    sync.bc.build = lambda *a, **k: calls["build"].append(1)

    snap = fake_snapshot()
    first = run(snap)
    check(first["changed"] and first["output"] == "changed=true", "a first run is a change")
    check(len(calls["describe"]) == len(snap["files"]), "a first run describes every file")
    check(sorted(calls["overview"]) == sorted(s["id"] for s in SPECIES),
          "a first run builds every overview")
    state = json.loads(bc.STATE_FILE.read_text())
    check(state["country_cattle_top10"] == ["Brazil 1.0 M"], "the country output is stored")
    check(state["synced"] is not None, "a change sets synced")
    check(len(calls["countries"]) == sum(s["kind"] == "species" for s in SPECIES),
          "a first run totals every number layer by country")

    again = run(snap)
    check(not again["changed"] and again["output"] == "changed=false",
          "an unchanged listing is no change")
    check(calls["download"] == [] and calls["describe"] == [] and calls["overview"] == []
          and calls["thumbnail"] == [] and calls["build"] == [],
          "an unchanged listing downloads, describes and builds nothing")
    check(json.loads(bc.STATE_FILE.read_text())["synced"] == state["synced"],
          "an unchanged listing keeps synced")

    changed = copy.deepcopy(snap)
    key = f"{PREFIX}/{bc.DENSITY}/GLW4.{bc.DENSITY}.SHP.tif"
    changed["files"][key].update(md5="f" * 32, generation="2")
    third = run(changed)
    check(third["replaced"] == [key] and third["added"] == [], "the replaced file is named")
    check(calls["describe"] == [Path(key).name], "only the replaced file is described")
    check(calls["overview"] == ["sheep"] and calls["thumbnail"] == ["sheep"],
          "only the sheep overview and thumbnail are rebuilt")
    check(calls["compare"] == ["SHP"], "a density change recomputes that species' comparison only")
    check(calls["build"] == [1], "the tree is rebuilt once (cattle did not change)")
    check(calls["countries"] == [], "a density change leaves the country totals alone")

    # A changed colour map rebuilds the collections that use it.
    real = sync.make_overview.definition_digest
    sync.make_overview.definition_digest = lambda code: "new" if code == "D-DA-BIRDS" \
        else real(code)
    fourth = run(changed)
    sync.make_overview.definition_digest = real
    check(sorted(calls["overview"]) == ["chickens", "ducks"],
          "a changed bird colour map rebuilds chickens and ducks only")
    check(fourth["changed"], "a rebuilt derivative is a change")
    run(changed)  # back to the real definitions

    gone = copy.deepcopy(changed)
    key = f"{PREFIX}/{bc.NUMBER}/GLW4.{bc.NUMBER}.PGS.tif"
    del gone["files"][key]
    del gone["mapsets"][bc.NUMBER]["rasters"]["PGS"]
    try:
        run(gone)
        check(False, "a removed mirrored file stops the sync")
    except SystemExit as exc:
        check("PGS" in str(exc), "a removed mirrored file stops the sync")

    extra = copy.deepcopy(changed)
    new_key = f"{PREFIX}/{bc.DENSITY}/GLW4.{bc.DENSITY}.GLEAM3-ALL-LU.tif"
    extra["mapsets"][bc.DENSITY]["rasters"]["GLEAM3-ALL-LU"] = {"code": "x", "key": new_key}
    extra["files"][new_key] = {"size": 1, "md5": "e" * 32, "generation": "9", "updated": "x"}
    fifth = run(extra)
    check(fifth["undocumented_codes"] == [f"{bc.DENSITY}/GLEAM3-ALL-LU"],
          "an unknown raster code is reported")
    check(fifth["unmirrored_files"] == [new_key], "an unknown raster's file is reported")
    state = json.loads(bc.STATE_FILE.read_text())
    check(new_key not in state["files"], "an unknown raster stays out of the mirrored files")
    check(calls["describe"] == [], "an unknown raster is not downloaded")
    sixth = run(extra)
    check(sixth["changed"] is False, "an unknown raster is not a change on the next run")
    check(sixth["unmirrored_files"] == [new_key], "an unknown raster is reported on every run")

    known = copy.deepcopy(extra)
    aw_key = f"{PREFIX}/{bc.NUMBER}/GLW4.{bc.NUMBER}.ALL-LU.tif"
    known["mapsets"][bc.NUMBER]["rasters"]["ALL-LU"] = {"code": "y", "key": aw_key}
    known["files"][aw_key] = {"size": 1, "md5": "f" * 32, "generation": "9", "updated": "x"}
    listing_only = f"{PREFIX}/{bc.DENSITY}/GLW4.{bc.DENSITY}.NEW.tif"
    known["files"][listing_only] = {"size": 1, "md5": "d" * 32, "generation": "9", "updated": "x"}
    seventh = run(known)
    check(f"{bc.NUMBER}/ALL-LU" in seventh["undocumented_codes"],
          "a known code in a mapset its collection does not use is reported")
    check(seventh["unmirrored_files"] == sorted([new_key, aw_key, listing_only]),
          "a listed file with no raster record is reported")

if errors:
    print(f"\n{len(errors)} check(s) failed")
    raise SystemExit(1)
print("OK: the sync detects and limits changes")
