#!/usr/bin/env python3
"""Generate the whole GLW4 catalog tree from the sync state.

Reads ``work/state/upstream.json`` (FAO's bucket listing, the GISMGR raster
records, each file's header and statistics, and the overview and thumbnail
records, all written by tools/sync.py) and tools/species.json (the
collections, FAO's species descriptions and colour maps). Writes every STAC
object, the stac-geoparquet ``items.parquet`` of each species collection,
every README.md and AGENTS.md, and the styles. Nothing under ``catalog/`` is
hand-written. Item JSON and ``items.parquet`` are git-ignored; the rest is
tracked.

The build reads no network except with ``--from-published``, which first
replaces the local state with the one the published catalog was built from
(``sync/upstream.json`` in the bucket). Two builds from one state write the
same bytes.

    python tools/build_catalog.py                    # from work/state/upstream.json
    python tools/build_catalog.py --from-published   # from the bucket's state
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from make_overview import definition_digest  # noqa: E402
from publish import load_config  # noqa: E402
from upstream import HTTPS, BUCKET  # noqa: E402

CATALOG = ROOT / "catalog"
STATE_DIR = ROOT / "work" / "state"
STATE_FILE = STATE_DIR / "upstream.json"
SPECIES_FILE = ROOT / "tools" / "species.json"

PUBLIC = load_config()["public_base"].rstrip("/")
HOSTING = "https://source.coop/portolan-mirrors/glw4"
REPO = "https://github.com/portolan-mirrors/glw4"
BROWSER = "https://browser.portolan-sdi.org/#/external/"
CONTACT = "nissim@radiant.earth"
SCHEMA = "https://schemas.portolan-sdi.org/portolan/v0.3.0/schema.json"
EXT = {
    "proj": "https://stac-extensions.github.io/projection/v2.0.0/schema.json",
    "file": "https://stac-extensions.github.io/file/v2.1.0/schema.json",
    "alternate": "https://stac-extensions.github.io/alternate-assets/v1.2.0/schema.json",
    "sci": "https://stac-extensions.github.io/scientific/v1.0.0/schema.json",
    "contacts": "https://stac-extensions.github.io/contacts/v1.0.0/schema.json",
    "item_assets": "https://stac-extensions.github.io/item-assets/v1.0.0/schema.json",
}
COG = "image/tiff; application=geotiff; profile=cloud-optimized"
LICENSE = "CC-BY-4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
LICENSE_TITLE = "Creative Commons Attribution 4.0 International (CC BY 4.0)"
START, END = "2015-01-01T00:00:00Z", "2015-12-31T23:59:59Z"

FAO_RECORD = "https://data.apps.fao.org/catalog/iso/15f8c56c-5499-45d5-bd89-59ef6c026704"
FAO_DATASET = "https://data.apps.fao.org/catalog/dataset/15f8c56c-5499-45d5-bd89-59ef6c026704"
FAO_PAGE = "https://www.fao.org/livestock-systems/global-distributions/en/"
GISMGR = "https://data.apps.fao.org/gismgr/api/v2/catalog/workspaces/GLW4"
DATAVERSE = "https://dataverse.harvard.edu/dataverse/glw_4"
NE_COUNTRIES = ("https://parquetry.geomermaids.com/natural-earth/v5.1.2/50m/"
                "admin_0_countries.parquet")
NE_CATALOG = ("https://browser.portolan-sdi.org/#/external/parquetry.geomermaids.com/"
              "natural-earth/catalog/50m/ne_50m_admin_0_countries/collection.json")

AUTHORS = ("Gilbert, M., Cinardi, G., Da Re, D., Wint, W. G. R., Wisser, D. & "
           "Robinson, T. P.")
PUBLICATIONS = [
    {"doi": "10.1038/sdata.2018.227",
     "citation": "Gilbert, M., Nicolas, G., Cinardi, G., Van Boeckel, T. P., Vanwambeke, "
                 "S. O., Wint, G. R. W. & Robinson, T. P. (2018). Global distribution data "
                 "for cattle, buffaloes, horses, sheep, goats, pigs, chickens and ducks in "
                 "2010. Scientific Data 5, 180227."},
    {"doi": "10.1371/journal.pone.0150424",
     "citation": "Nicolas, G., Robinson, T. P., Wint, G. R. W., Conchedda, G., Cinardi, G. "
                 "& Gilbert, M. (2016). Using Random Forest to Improve the Downscaling of "
                 "Global Livestock Census Data. PLOS ONE 11(3), e0150424."},
    {"doi": "10.1371/journal.pone.0133381",
     "citation": "Gilbert, M., Conchedda, G., Van Boeckel, T. P., Cinardi, G., Linard, C., "
                 "Nicolas, G., Thanapongtharm, W., D'Aietti, L., Wint, W., Newman, S. H. & "
                 "Robinson, T. P. (2015). Income Disparities and the Global Distribution of "
                 "Intensively Farmed Chicken and Pigs. PLOS ONE 10(7), e0133381."},
]
NUMBER, DENSITY = "N-DA-10KM", "D-DA"
# Related collections, with the attested reason (FAO's species descriptions,
# FAO's colour maps, or the paper title).
RELATED = {
    "cattle": ["buffaloes", "horses"],
    "buffaloes": ["cattle"],
    "sheep": ["goats"],
    "goats": ["sheep"],
    "pigs": ["chickens"],
    "chickens": ["ducks", "pigs"],
    "ducks": ["chickens"],
    "horses": ["cattle"],
    "all-livestock": [],
}
RELATED_WHY = {
    ("cattle", "buffaloes"): "FAO describes cattle as large ruminants and the water buffalo as a large bovine",
    ("cattle", "horses"): "the other large animal counted in head under the same colour map",
    ("buffaloes", "cattle"): "FAO describes cattle as large ruminants and the water buffalo as a large bovine",
    ("sheep", "goats"): "FAO describes both as small ruminants",
    ("goats", "sheep"): "FAO describes both as small ruminants",
    ("pigs", "chickens"): "Gilbert et al. (2015) model intensively farmed chickens and pigs together",
    ("chickens", "ducks"): "the other poultry layer, counted in birds with the same colour map",
    ("chickens", "pigs"): "Gilbert et al. (2015) model intensively farmed chickens and pigs together",
    ("ducks", "chickens"): "the other poultry layer, counted in birds with the same colour map",
    ("horses", "cattle"): "the other large animal counted in head under the same colour map",
}


def related(cid: str, colls: list[dict]) -> list[str]:
    """The related collections that exist; a collection RELATED lacks has none."""
    ids = {c["id"] for c in colls}
    return [o for o in RELATED.get(cid, []) if o in ids]


# ---------------------------------------------------------------- basics

def multihash(md5_hex: str) -> str:
    return "d50110" + md5_hex


def md5_file(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n")


def dump(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def browser(rel_json: str) -> str:
    return BROWSER + f"{PUBLIC}/{rel_json}".removeprefix("https://")


def nav_links(rel_json: str) -> list[dict]:
    return [
        {"rel": "alternate", "href": browser(rel_json), "type": "text/html",
         "title": "Open in the data browser"},
        {"rel": "vcs", "href": REPO, "type": "text/html", "title": "Source repository"},
        {"rel": "issues", "href": f"{REPO}/issues", "type": "text/html",
         "title": "Report a problem"},
        {"rel": "about", "href": HOSTING, "type": "text/html",
         "title": "Hosting repository on Source Cooperative"},
    ]


def nav_line(rel_json: str) -> str:
    return (f"[Open in data browser]({browser(rel_json)}) · [Source repository]({REPO}) · "
            f"[Report a problem]({REPO}/issues) · [Hosting repository]({HOSTING})")


def doc_links(readme: str, agents: str) -> list[dict]:
    return [
        {"rel": "describedby", "href": "./README.md", "type": "text/markdown", "title": readme},
        {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown", "title": agents},
    ]


def millions(x: float) -> str:
    return f"{x / 1e6:,.1f} million"


def pct(x: float) -> str:
    return f"{x:.1f}%"


def load_species() -> list[dict]:
    d = json.loads(SPECIES_FILE.read_text())
    out = [dict(s, kind="species") for s in d["species"]]
    out += [dict(s, kind="aggregate") for s in d["aggregates"]]
    for s in out:
        s["palette"] = d["palettes"][s["style"]]
    return out


# ---------------------------------------------------------------- state

def raster(state: dict, mapset: str, code: str) -> dict | None:
    return state["mapsets"].get(mapset, {}).get("rasters", {}).get(code)


def file_of(state: dict, mapset: str, code: str) -> tuple[str, dict]:
    r = raster(state, mapset, code)
    if r is None:
        raise SystemExit(f"FAO's {mapset} mapset has no {code} raster; see AGENTS.md (State)")
    return r["key"], state["files"][r["key"]]


def measures(s: dict) -> list[str]:
    return [NUMBER, DENSITY] if s["kind"] == "species" else [DENSITY]


def state_problems(state) -> list[str]:
    """What makes a state unusable for a build or a publish."""
    if not isinstance(state, dict):
        return ["the state is not a JSON object"]
    out = [f"no {k}" for k in ("synced", "files", "mapsets", "overviews", "thumbnails",
                                "countries")
           if k not in state]
    if out:
        return out
    for s in load_species():
        if s["kind"] == "species":
            nr = raster(state, NUMBER, s["code"])
            nf = state["files"].get(nr["key"], {}) if nr else {}
            if state.get("countries", {}).get(s["code"], {}).get("number_md5") != nf.get("md5"):
                out.append(f"{s['code']}: no country totals for the current number file")
        for m in measures(s):
            r = raster(state, m, s["code"])
            if r is None:
                out.append(f"{m}/{s['code']}: no GISMGR raster record")
                continue
            f = state["files"].get(r["key"])
            if f is None:
                out.append(f"{r['key']}: not in the listing")
            elif f.get("described_md5") != f.get("md5") or "stats" not in f:
                out.append(f"{r['key']}: header and statistics not computed for this MD5")
        if s["kind"] == "species" and not out:
            nf = state["files"][raster(state, NUMBER, s["code"])["key"]]
            df = state["files"][raster(state, DENSITY, s["code"])["key"]]
            if df.get("compare", {}).get("number_md5") != nf["md5"]:
                out.append(f"{s['code']}: the density file has no comparison with the "
                           "current number file")
    return out


def stale_derivatives(state: dict) -> list[str]:
    """Overviews and thumbnails that no longer match their sources or definitions."""
    out = []
    for s in load_species():
        cid = s["id"]
        key, f = file_of(state, DENSITY, s["code"])
        ov = state["overviews"].get(cid)
        if ov is None:
            out.append(f"{cid}: no overview record")
            continue
        if ov.get("source") != key or ov.get("source_md5") != f["md5"]:
            out.append(f"{cid}: the overview was built from another {key}")
        if ov.get("definition") != definition_digest(s["style"]):
            out.append(f"{cid}: the overview's colour map changed in tools/species.json")
        th = state["thumbnails"].get(cid)
        if th is None:
            out.append(f"{cid}: no thumbnail record")
            continue
        if th.get("overview_md5") != ov["md5"] or th.get("frame") != s["frame"][:3]:
            out.append(f"{cid}: the thumbnail was rendered from another overview or frame")
        thumb = CATALOG / cid / "thumbnail.png"
        if not thumb.exists() or md5_file(thumb) != th["md5"]:
            out.append(f"{cid}: catalog/{cid}/thumbnail.png does not match its record")
    return out


def download_published() -> None:
    url = f"{PUBLIC}/sync/upstream.json"
    try:
        data = urllib.request.urlopen(url, timeout=120).read()
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"{url}: HTTP {exc.code}") from exc
    found = state_problems(json.loads(data))
    if found:
        raise SystemExit(f"{url} is not a usable state: {found[:5]}")
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_bytes(data)


# ---------------------------------------------------------------- STAC

def units(s: dict, mapset: str) -> tuple[str, str]:
    """(STAC unit, words) of a mapset's values for one collection."""
    if s["kind"] == "aggregate":
        return "LSU/km2", "livestock units (LSU) per km²"
    word = "birds" if s["unit_word"] == "birds" else "head"
    if mapset == NUMBER:
        return word, f"{s['plural']} ({word}) per pixel"
    return f"{word}/km2", f"{s['plural']} ({word}) per km²"


def grid_bbox(h: dict) -> list[float]:
    a, _, c, _, e, f = h["transform"]
    return [c, f + e * h["height"], c + a * h["width"], f]


def data_asset(s: dict, state: dict, mapset: str) -> dict:
    key, f = file_of(state, mapset, s["code"])
    r = raster(state, mapset, s["code"])
    h, st = f["header"], f["stats"]
    unit, words = units(s, mapset)
    what = "animals per 5 arc-minute pixel" if mapset == NUMBER else words
    desc = (f"FAO's GeoTIFF `{r['code']}`, linked in place on FAO's public Cloud Storage "
            f"bucket. Values are {what} ({h['data_type']}); {h['nodata']!r} is nodata. "
            f"Cloud-optimized upstream ({h['compression']}, {h['block'][0]} px tiles, "
            f"{len(h['overviews'])} internal overviews).")
    return {
        "href": f"{HTTPS}/{key}",
        "type": COG,
        "roles": ["data"],
        "title": f"{s['title']}, 2015: {'number per pixel' if mapset == NUMBER else 'density per km²'}"
        if s["kind"] == "species" else "All livestock, 2015: livestock units per km²",
        "description": desc,
        "file:size": f["size"],
        "file:checksum": multihash(f["md5"]),
        "alternate:name": "HTTPS",
        "alternate": {"gs": {"href": f"gs://{BUCKET}/{key}",
                             "alternate:name": "Google Cloud Storage (anonymous)"}},
        "data_type": h["data_type"],
        "nodata": h["nodata"],
        "unit": unit,
        "statistics": {k: st[k] for k in ("minimum", "maximum", "mean", "stddev",
                                          "valid_percent")},
        "proj:code": h["crs"],
        "proj:shape": [h["height"], h["width"]],
        "proj:transform": h["transform"],
    }


def item_for(s: dict, state: dict, mapset: str) -> dict:
    key, f = file_of(state, mapset, s["code"])
    measure = "number" if mapset == NUMBER else "density"
    iid = f"{s['id']}-2015-{measure}"
    bbox = grid_bbox(f["header"])
    w, so, e, n = bbox
    asset = data_asset(s, state, mapset)
    return {
        "type": "Feature",
        "stac_version": "1.1.0",
        "stac_extensions": [SCHEMA, EXT["proj"], EXT["file"], EXT["alternate"]],
        "id": iid,
        "collection": s["id"],
        "bbox": bbox,
        "geometry": {"type": "Polygon",
                     "coordinates": [[[w, so], [e, so], [e, n], [w, n], [w, so]]]},
        "properties": {
            "title": f"{s['title']}, 2015, {'number per pixel' if measure == 'number' else 'density per km²'}",
            "datetime": None,
            "start_datetime": START,
            "end_datetime": END,
            "proj:code": f["header"]["crs"],
            "glw4:species": s["code"],
            "glw4:measure": measure,
            "glw4:method": "dasymetric",
            "glw4:mapset": mapset,
            "glw4:source_updated": f["updated"],
        },
        "links": [
            {"rel": "root", "href": "../../catalog.json", "type": "application/json",
             "title": ROOT_TITLE},
            {"rel": "parent", "href": "../collection.json", "type": "application/json",
             "title": collection_title(s)},
            {"rel": "collection", "href": "../collection.json", "type": "application/json",
             "title": collection_title(s)},
            {"rel": "license", "href": LICENSE_URL, "type": "text/html",
             "title": LICENSE_TITLE},
        ],
        "assets": {"data": asset},
    }


def absolute_links(item: dict, rel_path: str) -> dict:
    """A copy of ``item`` for items.parquet: every href absolute, plus self."""
    base = f"{PUBLIC}/{rel_path}"
    row = dict(item)
    row["assets"] = {k: dict(a, href=urllib.parse.urljoin(base, a["href"]))
                     for k, a in item["assets"].items()}
    row["links"] = [{"rel": "self", "href": base, "type": "application/geo+json"}] + [
        dict(link, href=urllib.parse.urljoin(base, link["href"])) for link in item["links"]]
    return row


ROOT_TITLE = "Gridded Livestock of the World v4 (GLW4), 2015"


def collection_title(s: dict) -> str:
    if s["kind"] == "aggregate":
        return "GLW4 all livestock in livestock units, 2015"
    return f"GLW4 {s['plural']}, 2015"


def legend(s: dict) -> list[dict]:
    """The overview's classes in reader's words, from FAO's colour map."""
    unit = {"head": "head/km²", "birds": "birds/km²", "LSU": "LSU/km²"}[s["unit_word"]]
    out = []
    for c in s["palette"]["classes"]:
        if c["max"] is None:
            label = f"above {c['min']:g} {unit}"
        elif c["min"] == 0:
            label = f"above 0 to {c['max']:g} {unit}"
        else:
            label = f"above {c['min']:g} to {c['max']:g} {unit}"
        out.append({"color": c["color"], "label": label})
    return out


def overview_asset(s: dict, state: dict) -> dict:
    ov = state["overviews"][s["id"]]
    h, w = ov["shape"]
    west, south, east, north = ov["bbox"]
    r = raster(state, DENSITY, s["code"])
    return {
        "href": "./overview.tif",
        "type": COG,
        "roles": ["overview", "visual"],
        "title": f"Overview: {collection_title(s)}, density classes",
        "description": (f"FAO's `{r['code']}` density layer classed with FAO's own GISMGR "
                        f"colour map (`{s['style']}`, {len(s['palette']['classes'])} classes) "
                        "and stored as an 8-bit RGBA COG on the same 5 arc-minute grid. "
                        "Nodata and zero are transparent. It is a picture of the data: read "
                        "values from the data asset. Built by `tools/make_overview.py`."),
        "file:size": ov["size"],
        "file:checksum": multihash(ov["md5"]),
        "start_datetime": START,
        "end_datetime": END,
        "proj:code": "EPSG:4326",
        "proj:shape": [h, w],
        "proj:transform": [(east - west) / w, 0, west, 0, -(north - south) / h, north],
        "bands": [{"name": n, "data_type": "uint8"} for n in ("red", "green", "blue", "alpha")],
        "glw4:legend": legend(s),
    }


def style_for(s: dict) -> dict:
    unit = {"head": "head/km²", "birds": "birds/km²", "LSU": "LSU/km²"}[s["unit_word"]]
    return {
        "version": 8,
        "name": f"{collection_title(s)}: density ({unit})",
        "metadata": {
            "portolan:description": (
                f"{collection_title(s)}, from the collection's RGBA overview COG, in FAO's "
                f"{len(s['palette']['classes'])} density classes ({unit}, colours from FAO's "
                f"GISMGR style {s['style']}). Nodata and zero are transparent. Needs "
                "maplibre-cog-protocol for cog:// sources."),
            "glw4:legend": legend(s),
        },
        "sources": {
            "basemap": {
                "type": "raster", "tileSize": 256,
                "attribution": "Esri, HERE, Garmin, (c) OpenStreetMap contributors",
                "tiles": ["https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/"
                          "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"],
            },
            "glw4": {
                "type": "raster", "tileSize": 256,
                "url": f"cog://{PUBLIC}/{s['id']}/overview.tif",
                "attribution": "GLW4, FAO (CC BY 4.0)",
            },
        },
        "layers": [
            {"id": "basemap", "type": "raster", "source": "basemap"},
            {"id": "glw4", "type": "raster", "source": "glw4",
             "paint": {"raster-resampling": "nearest", "raster-opacity": 0.9}},
        ],
    }


def dataset_citation(s: dict) -> str | None:
    if not s.get("dataverse_doi"):
        return None
    return (f"{AUTHORS} (2022). Global {s['plural']} distribution in 2015 (5 minutes of "
            f"arc). Harvard Dataverse, V1. https://doi.org/{s['dataverse_doi']}")


def providers(s: dict) -> list[dict]:
    return [
        {"name": "Food and Agriculture Organization of the United Nations (FAO)",
         "roles": ["producer", "licensor"],
         "url": FAO_PAGE,
         "description": "Produces GLW4 with its partners and serves the GeoTIFFs from its "
                        "GIS Manager (GISMGR) workspace GLW4, under CC BY 4.0 per its "
                        "catalog record."},
        {"name": "Université libre de Bruxelles (ULB)",
         "roles": ["producer"],
         "url": "https://www.ulb.be/",
         "description": "Affiliation of Marius Gilbert, first author of the GLW4 2015 "
                        "datasets on Harvard Dataverse."},
        {"name": "Portolan Mirrors",
         "roles": ["host"],
         "url": HOSTING,
         "email": CONTACT,
         "description": "Maintains this mirror's STAC items, item index, overviews and "
                        "documentation. The GeoTIFFs stay in FAO's bucket."},
    ]


def collection_for(s: dict, state: dict, colls: list[dict]) -> dict:
    cid = s["id"]
    files = [file_of(state, m, s["code"]) for m in measures(s)]
    header = files[0][1]["header"]
    assets: dict[str, dict] = {}
    if s["kind"] == "species":
        assets["items"] = {
            "href": "./items.parquet",
            "type": "application/vnd.apache.parquet",
            "roles": ["collection-mirror"],
            "title": "Item index (stac-geoparquet)",
            "description": "Both items of this collection, one row each. Query this rather "
                           "than crawling the item JSON.",
        }
    else:
        assets["data"] = data_asset(s, state, DENSITY)
    assets["overview"] = overview_asset(s, state)
    assets["style"] = {
        "href": f"./styles/{cid}.json",
        "type": "application/vnd.mapbox.style+json",
        "roles": ["style", "default"],
        "title": style_for(s)["name"],
        "description": "MapLibre style: the overview COG over a grey basemap, in FAO's "
                       f"{s['style']} colour map. The legend is in the overview asset's "
                       "`glw4:legend`" + (" and the README." if s["kind"] == "aggregate"
                                          else "."),
    }
    th = state["thumbnails"][cid]
    assets["thumbnail"] = {
        "href": "./thumbnail.png", "type": "image/png", "roles": ["thumbnail"],
        "title": f"{collection_title(s)} over {s['frame'][3]}, from the overview",
        "description": "1024 x 683 px PNG: the overview's colours over Esri's World Light "
                       "Gray canvas in Web Mercator, rendered by `tools/make_thumbnail.py`.",
        "file:size": th["size"], "file:checksum": multihash(th["md5"]),
    }
    links = [
        {"rel": "root", "href": "../catalog.json", "type": "application/json",
         "title": ROOT_TITLE},
        {"rel": "parent", "href": "../catalog.json", "type": "application/json",
         "title": ROOT_TITLE},
        *doc_links("Collection README", "Collection agent guide"),
        {"rel": "license", "href": LICENSE_URL, "type": "text/html", "title": LICENSE_TITLE},
        {"rel": "via", "href": FAO_RECORD, "type": "text/html",
         "title": "FAO catalog record: Gridded livestock density (Global - 2015 - 10 km) - GLW4"},
        {"rel": "via", "href": f"{GISMGR}/mapsets/{DENSITY}/rasters", "type": "application/json",
         "title": "FAO GISMGR raster records of the D-DA mapset"},
        {"rel": "describedby", "href": FAO_PAGE, "type": "text/html",
         "title": "FAO Livestock Systems: global distributions"},
    ]
    if s["kind"] == "species":
        links.insert(5, {"rel": "via", "href": f"{GISMGR}/mapsets/{NUMBER}/rasters",
                         "type": "application/json",
                         "title": "FAO GISMGR raster records of the N-DA-10KM mapset"})
        links.append({"rel": "cite-as", "href": f"https://doi.org/{s['dataverse_doi']}",
                      "type": "text/html",
                      "title": f"Dataset DOI: Global {s['plural']} distribution in 2015 "
                               "(Harvard Dataverse)"})
    links += [{"rel": "related", "href": f"../{o}/collection.json", "type": "application/json",
               "title": collection_title(next(c for c in colls if c["id"] == o))}
              for o in related(cid, colls)]
    if s["kind"] == "species":
        links += [{"rel": "item", "href": f"./{s['id']}-2015-{m}/{s['id']}-2015-{m}.json",
                   "type": "application/geo+json", "title": t}
                  for m, t in (("number", "Number per pixel"), ("density", "Density per km²"))]
    links += nav_links(f"{cid}/collection.json")
    ext = [SCHEMA, EXT["file"], EXT["proj"], EXT["sci"], EXT["contacts"]]
    if s["kind"] == "aggregate":
        ext.append(EXT["alternate"])
    else:
        ext.append(EXT["item_assets"])
    coll = {
        "type": "Collection",
        "stac_version": "1.1.0",
        "stac_extensions": ext,
        "id": cid,
        "title": collection_title(s),
        "description": collection_description(s, state),
        "keywords": keywords(s),
        "license": LICENSE,
        "providers": providers(s),
        "contacts": [{"name": "Portolan Mirrors", "organization": "Portolan Mirrors",
                      "roles": ["maintainer"], "emails": [{"value": CONTACT}]}],
        "extent": {"spatial": {"bbox": [grid_bbox(header)]},
                   "temporal": {"interval": [[START, END]]}},
        "updated": state["synced"],
        "glw4:source_updated": max(f["updated"] for _, f in files),
        "glw4:reference_year": 2015,
    }
    if s.get("dataverse_doi"):
        coll["sci:doi"] = s["dataverse_doi"]
        coll["sci:citation"] = dataset_citation(s)
    coll["sci:publications"] = PUBLICATIONS
    if s["kind"] == "species":
        coll["item_assets"] = {"data": {"type": COG, "roles": ["data"],
                                        "title": "FAO's GeoTIFF for the species and measure"}}
    coll["links"] = links
    coll["assets"] = assets
    return coll


def keywords(s: dict) -> list[str]:
    base = ["livestock", "GLW4", "Gridded Livestock of the World", "FAO", "2015",
            "5 arc minutes", "global", "dasymetric", "Random Forest"]
    if s["kind"] == "aggregate":
        return base + ["livestock units", "LSU"]
    return base + [s["plural"], s["fao_caption"].lower()] if \
        s["fao_caption"].lower() != s["plural"] else base + [s["plural"]]


def collection_description(s: dict, state: dict) -> str:
    if s["kind"] == "aggregate":
        return ("FAO's GLW4 `ALL-LU` layer for 2015: all livestock in livestock units (LSU) "
                "per km², on the 5 arc-minute grid. FAO does not document which species or "
                "conversion factors it adds up. One COG, linked in place on FAO's bucket, as a "
                "collection-level asset. Read the [agent guide](AGENTS.md) before you query.")
    return (f"Modelled distribution of {s['plural']} in 2015 from FAO's Gridded Livestock of "
            f"the World v4, at 5 arc minutes (about 10 km at the equator). Two items, both "
            "linked in place on FAO's bucket: the number of animals per pixel and the density "
            "per km². Read the [agent guide](AGENTS.md) before you query: sum the number layer, "
            "not the density layer.")


# ---------------------------------------------------------------- docs

def quickstart(s: dict) -> list[str]:
    """A Python recipe that prints the collection's global total."""
    if s["kind"] == "aggregate":
        src = f"{PUBLIC}/{s['id']}/collection.json"
        return [
            "```python",
            "import duckdb, rasterio",
            "href = duckdb.execute(\"\"\"",
            "    SELECT assets.data.href",
            f"    FROM read_json_auto('{src}')\"\"\").fetchone()[0]",
            "with rasterio.open(href) as ds:",
            "    lsu = ds.read(1, masked=True)",
            'print(f"{lsu.count()} pixels with data, max {lsu.max():.0f} LSU/km2")',
            "```",
        ]
    return [
        "```python",
        "import duckdb, rasterio",
        "href = duckdb.execute(\"\"\"",
        "    SELECT assets.data.href",
        f"    FROM read_parquet('{PUBLIC}/{s['id']}/items.parquet')",
        f"    WHERE id = '{s['id']}-2015-number'\"\"\").fetchone()[0]",
        "with rasterio.open(href) as ds:",
        "    head = ds.read(1, masked=True)",
        f'print(f"{{head.sum(dtype=\'float64\') / 1e6:,.1f}} million {s["unit_word"]} in 2015")',
        "```",
    ]


def region_box(s: dict) -> list[float]:
    """The thumbnail's frame in degrees, rounded outward to whole degrees."""
    import math

    from make_thumbnail import R, bounds

    x0, y0, x1, y1 = bounds(*s["frame"][:3])
    lat = lambda y: math.degrees(2 * math.atan(math.exp(y / R)) - math.pi / 2)  # noqa: E731
    lon = lambda x: math.degrees(x / R)  # noqa: E731
    # Round to 6 places first: the round trip through metres leaves noise that
    # would push a whole-degree edge a full degree outward.
    down = lambda v: math.floor(round(v, 6))  # noqa: E731
    up = lambda v: math.ceil(round(v, 6))  # noqa: E731
    return [down(lon(x0)), down(lat(y0)), up(lon(x1)), up(lat(y1))]


def region_recipe(s: dict) -> list[str]:
    w, so, e, n = region_box(s)
    return [
        "```python",
        "import duckdb, rasterio",
        "from rasterio.windows import from_bounds",
        f"parquet = '{PUBLIC}/{s['id']}/items.parquet'",
        f"box = ({w}, {so}, {e}, {n})  # west, south, east, north in degrees",
        "rows = duckdb.execute(f\"\"\"",
        '    SELECT "glw4:measure", assets.data.href',
        "    FROM read_parquet('{parquet}')\"\"\").fetchall()",
        "href = dict(rows)['number']",
        "with rasterio.open(href) as ds:",
        "    win = from_bounds(*box, ds.transform)",
        "    n = ds.read(1, window=win, masked=True)",
        'print(f"{n.sum(dtype=\'float64\') / 1e6:,.1f} million animals in lon {box[0]} to {box[2]}, "',
        '      f"lat {box[1]} to {box[3]}")',
        "```",
    ]


def upload_dates(state: dict, f: dict) -> str:
    """Where the aggregate's upload date sits among the species layers', per mapset."""
    def span(mapset: str) -> str:
        days = sorted({file_of(state, mapset, sp["code"])[1]["updated"][:10]
                       for sp in load_species() if sp["kind"] == "species"})
        return days[0] if len(days) == 1 else f"{days[0]} to {days[-1]}"
    return (f"FAO uploaded this layer on {f['updated'][:10]} (`glw4:source_updated`); the "
            f"species density layers on {span(DENSITY)} and the number layers on "
            f"{span(NUMBER)}. Whether it was recomputed from the current species layers is "
            "not stated.")


def legend_line(s: dict) -> str:
    lg = legend(s)
    return (f"Its {len(lg)} classes run from {lg[0]['label']} (`{lg[0]['color']}`) to "
            f"{lg[-1]['label']} (`{lg[-1]['color']}`); the overview asset's `glw4:legend` "
            "lists them all.")


def country_table(s: dict, state: dict) -> list[str]:
    c = state["countries"][s["code"]]
    rows = [f"The ten largest national totals in the number layer, by the catalog README's "
            f"[country recipe](../README.md#quick-start-cattle-per-country) with this "
            f"collection's `{s['id']}-2015-number` item:", "",
            f"| Country | {s['plural'].capitalize()} | Share |", "|---|---:|---:|"]
    rows += [f"| {name} | {millions(v)} | {pct(100 * v / c['total'])} |" for name, v in c["top"]]
    rows += ["", f"{c['countries_with_any']} countries hold any; {millions(c['no_country'])} "
             f"{s['plural']} fall outside every country polygon."]
    return rows


def legend_table(s: dict) -> list[str]:
    rows = ["| Colour | Class |", "|---|---|"]
    rows += [f"| `{c['color']}` | {c['label']} |" for c in legend(s)]
    return rows


def species_numbers(s: dict, state: dict) -> dict:
    _, n = file_of(state, NUMBER, s["code"])
    _, d = file_of(state, DENSITY, s["code"])
    ns, ds = n["stats"], d["stats"]
    cmp = d["compare"]
    return {
        "total": ns["sum"], "max": ns["maximum"], "valid": ns["valid_pixels"],
        "zero": ns["zero_pixels"], "dvalid": ds["valid_pixels"], "dmax": ds["maximum"],
        "dmin": ds["minimum"], "missing_px": cmp["number_only_pixels"],
        "missing_head": cmp["number_only_head"],
    }


def coverage_note(s: dict, state: dict) -> str:
    x = species_numbers(s, state)
    if x["missing_px"] == 0:
        return (f"The density layer has data wherever the number layer has data "
                f"({x['valid']:,} pixels), zero included.")
    share = 100 * x["missing_head"] / x["total"]
    return (f"The density layer leaves out {x['missing_px']:,} pixels that the number layer "
            f"fills, holding {millions(x['missing_head'])} {s['plural']} ({pct(share)} of the "
            f"total); its smallest value is {x['dmin']:g} {s['unit_word']}/km². Map the density, "
            "but sum the number layer.")


def collection_readme(s: dict, state: dict, colls: list[dict]) -> str:
    cid = s["id"]
    lines = [f"# {collection_title(s)}", "", nav_line(f"{cid}/collection.json"), ""]
    if s["kind"] == "aggregate":
        key, f = file_of(state, DENSITY, s["code"])
        st = f["stats"]
        lines += [
            "FAO's GISMGR workspace for GLW4 holds one layer beside the eight species: "
            "`GLW4.D-DA.ALL-LU`, captioned \"All LU\". FAO's style for it labels its classes "
            "in LSU/km² (livestock standard units per km²). This collection links that COG "
            "in place, as a collection-level asset with no items.",
            "",
            f"The layer has {st['valid_pixels']:,} pixels with data, from {st['minimum']:.2g} "
            f"to {st['maximum']:,.0f} LSU/km². FAO's [catalog record]({FAO_RECORD}) does not "
            "mention it, and FAO publishes neither the species it adds up nor the conversion "
            "factors. Treat it as a map layer, not as an input to an analysis that needs to know "
            "its weights.",
            "",
            "## Quick start",
            "",
            "Python, with `duckdb` and `rasterio`:",
            "",
            *quickstart(s),
            "",
            "## Map",
            "",
            f"The default style paints the overview COG over a grey basemap, in FAO's "
            f"`{s['style']}` colour map:",
            "",
            *legend_table(s),
            "",
            "## Limitations",
            "",
            "- The livestock-unit weights are undocumented; see above.",
            f"- {upload_dates(state, f)}",
            "- See the [catalog README](../README.md) for the licence question and the "
            "areal-weighted layers this mirror does not have.",
        ]
    else:
        x = species_numbers(s, state)
        word = s["unit_word"]
        lines += [
            f"Where {s['plural']} were kept in 2015, as modelled by FAO's Gridded Livestock of "
            f"the World v4 (GLW4) at 5 arc minutes (about 10 km at the equator). FAO describes "
            f"the species (from its GISMGR species list):",
            "",
            f"> {s['fao_description']}",
            "",
            "Two items, both FAO GeoTIFFs linked in place:",
            "",
            "| Item | FAO code | Values | Pixels with data | Largest value |",
            "|---|---|---|---|---|",
            f"| `{cid}-2015-number` | `{raster(state, NUMBER, s['code'])['code']}` | "
            f"{word} per pixel | {x['valid']:,} | {x['max']:,.0f} |",
            f"| `{cid}-2015-density` | `{raster(state, DENSITY, s['code'])['code']}` | "
            f"{word} per km² | {x['dvalid']:,} | {x['dmax']:,.0f} |",
            "",
            f"The number layer adds up to {millions(x['total'])} {s['plural']}; "
            f"{x['zero']:,} of its pixels are 0.",
            "",
            "## Quick start",
            "",
            "Python, with `duckdb` and `rasterio`. It prints the global total above:",
            "",
            *quickstart(s),
            "",
            "## Map",
            "",
            f"The default style paints the density overview over a grey basemap, in FAO's "
            f"`{s['style']}` colour map; the thumbnail frames {s['frame'][3]}. "
            f"{legend_line(s)} Zero and nodata are transparent.",
            "",
            "## Where they were kept",
            "",
            *country_table(s, state),
            "",
            "## Limitations",
            "",
            "- A model, not a census: FAO distributes sub-national census counts with Random "
            "Forest weights (see the [catalog README](../README.md#method)). A pixel value is "
            "an estimate.",
            "- One year, 2015. GLW4 has no time series in FAO's bucket.",
            f"- {coverage_note(s, state)}",
            "",
            "## Cite",
            "",
            f"Dataset: {dataset_citation(s)}",
            "",
            f"Method: {PUBLICATIONS[0]['citation']} https://doi.org/{PUBLICATIONS[0]['doi']}",
        ]
    lines += [
        "",
        "## Licence and provenance",
        "",
        f"[{LICENSE_TITLE}]({LICENSE_URL}), as FAO's [catalog record]({FAO_RECORD}) states; "
        "credit FAO. The files come from FAO's bucket `fao-gismgr-glw4-data`, found through "
        f"the [GISMGR API]({GISMGR}/mapsets). `tools/sync.py` reads the listing weekly; "
        f"`glw4:source_updated` in [collection.json](collection.json) is FAO's upload time.",
        "",
        "Agents: read [AGENTS.md](AGENTS.md).",
    ]
    return "\n".join(lines)


def country_line(s: dict, state: dict, n: int = 5) -> str:
    c = state["countries"][s["code"]]
    top = ", ".join(f"{name} ({millions(v)}, {pct(100 * v / c['total'])})"
                    for name, v in c["top"][:n])
    return (f"{c['countries_with_any']} Natural Earth countries hold any {s['plural']}; the "
            f"largest totals are {top}. {millions(c['no_country'])} {s['plural']} fall "
            "outside every country polygon.")


def collection_agents(s: dict, state: dict, colls: list[dict]) -> str:
    cid = s["id"]
    lines = [f"# {collection_title(s)}: agent guide", "",
             "Read the [catalog agent guide](../AGENTS.md) first: items, nodata, CRS and the "
             "country join are there.", ""]
    if s["kind"] == "aggregate":
        lines += [
            "- No items and no `items.parquet`: the COG is the collection's `data` asset.",
            "- Values are LSU/km², nodata -9999. FAO publishes no weights for the units, so "
            "do not convert back to animals.",
            "- To compare with the species, use their density items; summing "
            "the eight number layers gives animals, not livestock units.",
        ]
        return "\n".join(lines)
    word = s["unit_word"]
    w, so, e, n = region_box(s)
    lines += [
        f"- Totals come from `{cid}-2015-number` ({word} per pixel); "
        f"`{cid}-2015-density` ({word} per km²) is for maps.",
        f"- {coverage_note(s, state)}",
    ]
    if word == "birds":
        lines.append(f"- FAO's colour map for {s['plural']} counts birds, with classes up to "
                     "10,000 birds/km²; the mammals' map stops at 250 head/km².")
    lines += [
        f"- {country_line(s, state)}",
        f"- Recipe, {s['plural']} in {s['frame'][3]}: the catalog guide's "
        f"[window read](../AGENTS.md#read-a-region) with `parquet` set to "
        f"`{PUBLIC}/{cid}/items.parquet` and `box = ({w}, {so}, {e}, {n})`, the thumbnail's frame "
        "rounded out to whole degrees.",
    ]
    for o in related(cid, colls):
        oc = next(c for c in colls if c["id"] == o)
        lines.append(f"- Related: [{collection_title(oc)}](../{o}/AGENTS.md), "
                     f"{RELATED_WHY[(cid, o)]}.")
    return "\n".join(lines)


def collection_table(colls: list[dict], state: dict) -> list[str]:
    rows = ["| Collection | Contents | Docs |", "|---|---|---|"]
    for s in colls:
        rel = f"{s['id']}/collection.json"
        what = ("all livestock, LSU per km², one COG" if s["kind"] == "aggregate"
                else f"{s['plural']}: number per pixel and density per km²")
        rows.append(f"| [{collection_title(s)}]({browser(rel)}) | {what} | "
                    f"[README]({s['id']}/README.md) · [guide]({s['id']}/AGENTS.md) |")
    return rows


def country_recipe() -> list[str]:
    return [
        "```python",
        "import json, duckdb, numpy as np, rasterio",
        "from rasterio.features import rasterize",
        "con = duckdb.connect()",
        "con.sql('INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;')",
        "href = con.execute(\"\"\"SELECT assets.data.href",
        f"    FROM read_parquet('{PUBLIC}/cattle/items.parquet')",
        "    WHERE id = 'cattle-2015-number'\"\"\").fetchone()[0]",
        "countries = con.execute(\"\"\"SELECT NAME, ST_AsGeoJSON(geometry)",
        f"    FROM read_parquet('{NE_COUNTRIES}')\"\"\").fetchall()",
        "with rasterio.open(href) as ds:",
        "    head = ds.read(1, masked=True).filled(0).astype('float64')",
        "    zones = rasterize(((json.loads(g), i + 1) for i, (_, g) in enumerate(countries)),",
        "                      out_shape=head.shape, transform=ds.transform, dtype='int32')",
        "totals = np.bincount(zones.ravel(), weights=head.ravel(), minlength=len(countries) + 1)",
        "for i in np.argsort(totals[1:])[::-1][:10]:",
        "    print(f'{countries[i][0]:<26} {totals[i + 1] / 1e6:6.1f} M')",
        "print(f'no country                 {totals[0] / 1e6:6.1f} M')",
        "```",
    ]


def root_readme(colls: list[dict], state: dict) -> str:
    country_out = state.get("country_cattle_top10")
    lines = [
        f"# {ROOT_TITLE}", "", nav_line("catalog.json"), "",
        "Where the world's cattle, buffaloes, sheep, goats, pigs, chickens, ducks and horses "
        "were kept in 2015, one global grid per species at 5 arc minutes (about 10 km at the "
        "equator). This is a Portolan mirror of the Gridded Livestock of the World, version 4 "
        "(GLW4), produced by the Food and Agriculture Organization of the United Nations "
        "(FAO) with the Université libre de Bruxelles and partners. The GeoTIFFs stay in "
        "FAO's public bucket and are linked in place; this catalog adds STAC items, "
        "stac-geoparquet indexes, overviews, styles and documentation.",
        "",
        "## Collections",
        "",
        *collection_table(colls, state),
        "",
        "## Method",
        "",
        f"FAO's [catalog record]({FAO_RECORD}): \"The layers contain the density of animals "
        "per pixel, with weight estimated by the Random Forest model.\" The Harvard "
        f"Dataverse deposits add: \"The processing was carried out at 0.0083333 (approx. 1 km "
        "at the equator) and aggregated at 0.083333 (approx. 10 km at the equator) for "
        "distribution to account for the very high heterogeneity in the average spatial "
        "resolution of the input data.\"",
        "",
        "FAO's raster codes end in `DA`. In the GLW papers ([Gilbert et al. 2018]"
        "(https://doi.org/10.1038/sdata.2018.227)), DA names the dasymetric product, which "
        "spreads each census unit's count over its pixels by Random Forest weights; the "
        "areal-weighted (AW) product spreads it evenly. FAO's bucket has DA layers only, so "
        "this mirror has no AW layer.",
        "",
        "## Quick start: cattle per country",
        "",
        f"Join the cattle number layer to [Natural Earth countries]({NE_CATALOG}) (1:50m, "
        "another Portolan catalog). Python with `duckdb`, `numpy` and `rasterio`:",
        "",
        *country_recipe(),
        "",
    ]
    if country_out:
        lines += ["It printed, on the last build:", "", "```text", *country_out, "```", ""]
    lines += [
        "Each pixel goes to the country under its centre, so small countries and coasts are "
        "approximate; the \"no country\" line is what falls outside every polygon.",
        "",
        "## Licence",
        "",
        f"[{LICENSE_TITLE}]({LICENSE_URL}). FAO's [catalog record]({FAO_RECORD}) says \"All "
        "datasets are licensed through a Creative Commons Attribution 4.0 International "
        "License\", and so does FAO's GISMGR workspace description. The same species are also "
        f"deposited on [Harvard Dataverse]({DATAVERSE}), whose DataCite records give CC0 1.0. "
        "This mirror links FAO's files and applies FAO's licence, the more restrictive of the "
        "two: credit FAO.",
        "",
        "## Cite",
        "",
        f"Each collection README gives its dataset DOI (Harvard Dataverse, {AUTHORS}, 2022). "
        "Method papers:",
        "",
        *[f"- {p['citation']} https://doi.org/{p['doi']}" for p in PUBLICATIONS],
        "",
        "## How this mirror stays current",
        "",
        f"A weekly GitHub Actions job ([sync.yml]({REPO}/blob/main/.github/workflows/sync.yml)) "
        "lists FAO's bucket (one call) and reads the GISMGR raster records, and compares size, "
        "MD5 and generation with the state this catalog was built from "
        f"([sync/upstream.json]({PUBLIC}/sync/upstream.json)). With no change it stops. A "
        "changed file is downloaded, checked against its MD5 and described; only the "
        "collections it belongs to get a new overview and thumbnail; the tree is rebuilt, "
        "gated, and published. The catalog's and each collection's `updated` is the last such "
        "rebuild; items carry FAO's upload time as `glw4:source_updated`.",
        "",
        "## Gaps",
        "",
        "- Harvard Dataverse could not be read when this mirror was built (December 2026: its "
        "API redirected to a status page and its pages answered with a bot challenge), so its "
        "files were not inspected, and whether they hold AW layers is unknown.",
        "- FAO's GISMGR species list also has a `GLEAM3-ALL-LU` member (\"All GLEAM3 LU\") "
        "with no raster in either mapset; there is nothing to mirror.",
        "",
        "Agents: read [AGENTS.md](AGENTS.md). Data browser and download: "
        f"[{HOSTING}]({HOSTING}).",
    ]
    return "\n".join(lines)


def root_agents(colls: list[dict], state: dict) -> str:
    lines = [
        f"# {ROOT_TITLE}: agent guide",
        "",
        "Every claim here is quoted from FAO's metadata or measured from the files. Read a "
        "collection's guide for what differs there.",
        "",
        "## Layout",
        "",
        "One collection per species, plus `all-livestock`. A species collection has two items, "
        "`<collection>-2015-number` and `<collection>-2015-density`, and an `items.parquet` "
        "index. Every data href points at FAO's bucket "
        f"(`{HTTPS}/...`, CORS `*`, range requests); overviews, styles and indexes are under "
        f"`{PUBLIC}/`.",
        "",
        f"All {2 * sum(s['kind'] == 'species' for s in colls)} species items at once (DuckDB "
        "cannot glob over HTTPS, so list the files):",
        "",
        "```sql",
        "SELECT collection, id, assets.data.\"file:size\" AS bytes",
        "FROM read_parquet([",
        ",\n".join(f"  '{PUBLIC}/{s['id']}/items.parquet'" for s in colls
                   if s["kind"] == "species"),
        "])",
        "ORDER BY collection, id;",
        "```",
    ]
    gaps = [c["plural"] for c in colls if c["kind"] == "species"
            and species_numbers(c, state)["missing_px"]]
    clipped = ", ".join(gaps[:-1]) + " and " + gaps[-1] if len(gaps) > 1 else "".join(gaps)
    cattle = next(c for c in colls if c["id"] == "cattle")
    _, n_file = file_of(state, NUMBER, "CTL")
    _, d_file = file_of(state, DENSITY, "CTL")
    lines += [
        "",
        "## Grid and CRS",
        "",
        f"EPSG:4326, {n_file['header']['width']} x {n_file['header']['height']} pixels of "
        "1/12 degree, from -180 to 180 and -90 to 90, the same grid in every file. A pixel's "
        "area shrinks with the cosine of its latitude, so a density map and a number map look "
        "different near the poles. Reproject only for display.",
        "",
        "## Values",
        "",
        f"- `number` items (FAO mapset `{NUMBER}`): animals per pixel, "
        f"{n_file['header']['data_type']}, nodata {n_file['header']['nodata']!r}. Sum these "
        "for totals.",
        f"- `density` items (mapset `{DENSITY}`, unit `{state['mapsets'][DENSITY]['measure_unit']}`): "
        f"animals per km², {d_file['header']['data_type']}, nodata {d_file['header']['nodata']!r}. "
        "FAO's GISMGR description of this mapset repeats the \"number of animal per pixel\" "
        "sentence of the number mapset; the unit, not the sentence, is right. Measured by "
        "`tools/sync.py` on the cattle layers: density divided by (number / spherical pixel "
        f"area in km²) has a median of {d_file['compare']['density_ratio_median']:.4f}.",
        "- Chickens and ducks count birds; FAO's colour map labels them birds/km².",
        *([f"- For {clipped} the density layer leaves out pixels the number layer fills; "
           "each collection guide gives how many and how many animals."] if gaps else []),
        "- Read with `masked=True` (rasterio): the two nodata values differ.",
        "",
        "## Read a region",
        "",
        "A window read fetches only the tiles it needs. Cattle in the cattle thumbnail's "
        f"frame over {cattle['frame'][3]}, rounded out to whole degrees; set `parquet` and "
        "`box` for another collection:",
        "",
        *region_recipe(cattle),
        "",
        "## Join to countries",
        "",
        "No file carries a country code. Rasterize boundaries onto the grid, as the "
        "[README](README.md#quick-start-cattle-per-country) does with Natural Earth.",
        "",
        "## Provenance and sync",
        "",
        f"State: [{PUBLIC}/sync/upstream.json]({PUBLIC}/sync/upstream.json) holds FAO's listing "
        "(size, MD5, generation), the GISMGR records, each file's header and statistics, and "
        "the overview records. `file:checksum` is FAO's MD5 as a multihash. `updated` (catalog "
        "and collections only) is the last rebuild; `glw4:source_updated` (collections and "
        "items) is FAO's upload time. Licence: CC BY 4.0 (see the "
        "README for the Dataverse CC0 note).",
    ]
    return "\n".join(lines)


def root_catalog(colls: list[dict]) -> dict:
    return {
        "type": "Catalog",
        "stac_version": "1.1.0",
        "stac_extensions": [SCHEMA],
        "id": "glw4",
        "title": ROOT_TITLE,
        "description": (
            "A Portolan mirror of FAO's [Gridded Livestock of the World v4]"
            f"({FAO_RECORD}): modelled 2015 distributions of cattle, buffaloes, sheep, goats, "
            "pigs, chickens, ducks and horses at 5 arc minutes, as animals per pixel and per "
            "km², plus FAO's all-livestock layer in livestock units. The GeoTIFFs are linked "
            "in place on FAO's bucket. Read the [agent guide](AGENTS.md) before you query."),
        "updated": None,
        "links": [
            {"rel": "root", "href": "./catalog.json", "type": "application/json",
             "title": ROOT_TITLE},
            {"rel": "self", "href": f"{PUBLIC}/catalog.json", "type": "application/json"},
            *doc_links("Catalog README", "Catalog agent guide"),
            *[{"rel": "child", "href": f"./{s['id']}/collection.json",
               "type": "application/json", "title": collection_title(s)} for s in colls],
            {"rel": "license", "href": LICENSE_URL, "type": "text/html",
             "title": LICENSE_TITLE},
            {"rel": "via", "href": FAO_RECORD, "type": "text/html",
             "title": "FAO catalog record: Gridded livestock density (Global - 2015 - 10 km) - GLW4"},
            *nav_links("catalog.json"),
            {"rel": "icon", "href": "./_assets/icon.png", "type": "image/png",
             "title": "FAO's density colours over a globe outline (not an FAO logo)"},
        ],
    }


# ---------------------------------------------------------------- build

def build(from_published: bool = False) -> list[dict]:
    import rustac

    if from_published:
        download_published()
    state = json.loads(STATE_FILE.read_text())
    found = state_problems(state)
    if found:
        raise SystemExit(f"{STATE_FILE}: {found[:5]}; run tools/sync.py")
    stale = stale_derivatives(state)
    if stale:
        raise SystemExit("stale overviews or thumbnails: " + "; ".join(stale) +
                         ". Run tools/sync.py (CI: the sync workflow with force).")
    colls = load_species()
    for s in colls:
        cdir = CATALOG / s["id"]
        for sub in cdir.iterdir() if cdir.exists() else []:
            if sub.is_dir() and sub.name != "styles":
                shutil.rmtree(sub)
        dump(cdir / "styles" / f"{s['id']}.json", style_for(s))
        coll = collection_for(s, state, colls)
        if s["kind"] == "species":
            rows = []
            for m in measures(s):
                item = item_for(s, state, m)
                rel = f"{s['id']}/{item['id']}/{item['id']}.json"
                dump(CATALOG / rel, item)
                rows.append(absolute_links(item, rel))
            item_links = [lk for lk in coll["links"] if lk["rel"] == "item"]
            if len(rows) != 2 or len(item_links) != 2:
                raise SystemExit(f"{s['id']}: {len(rows)} items, {len(item_links)} item links")
            rows.sort(key=lambda r: r["id"])
            pq = cdir / "items.parquet"
            rustac.write_sync(str(pq), rows)
            coll["assets"]["items"].update({"file:size": pq.stat().st_size,
                                            "file:checksum": multihash(md5_file(pq))})
        else:
            pq = cdir / "items.parquet"
            if pq.exists():
                pq.unlink()
        sp = cdir / "styles" / f"{s['id']}.json"
        coll["assets"]["style"].update({"file:size": sp.stat().st_size,
                                        "file:checksum": multihash(md5_file(sp))})
        dump(cdir / "collection.json", coll)
        write_text(cdir / "README.md", collection_readme(s, state, colls))
        write_text(cdir / "AGENTS.md", collection_agents(s, state, colls))
    root = root_catalog(colls)
    root["updated"] = state["synced"]
    dump(CATALOG / "catalog.json", root)
    write_text(CATALOG / "README.md", root_readme(colls, state))
    write_text(CATALOG / "AGENTS.md", root_agents(colls, state))
    print(f"built {len(colls)} collections from {STATE_FILE.relative_to(ROOT)}")
    return colls


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from-published", action="store_true",
                    help="download the state from the bucket's sync/ folder first")
    args = ap.parse_args()
    build(args.from_published)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
