#!/usr/bin/env python3
"""The generated tree is complete, and the generator is deterministic.

Run after a build (CI builds the tree from the published state first).
Fails when the root's children are not the collections tools/species.json
defines; when a collection that has items has no items.parquet, or the
parquet lacks a stac-geoparquet column, or its rows, the item files and the
item links disagree; when a file of the state is not exactly one data asset;
or when a second build writes different bytes. A collection whose data sits
at collection level with no items (``all-livestock``; PORTO-CORE-017, rashid
PTL-COL-001) needs no index, and must not have one.
"""
import hashlib
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_catalog as bc  # noqa: E402

REQUIRED = {"id", "stac_version", "assets", "bbox", "geometry", "collection", "links"}
failures = []
state = json.loads(bc.STATE_FILE.read_text())
species = bc.load_species()
root = json.loads((bc.CATALOG / "catalog.json").read_text())
children = [link["href"] for link in root["links"] if link["rel"] == "child"]
expected = [f"./{s['id']}/collection.json" for s in species]
if children != expected:
    failures.append(f"the root's children are {children}, expected {expected}")

hrefs = []
for s in species:
    cdir = bc.CATALOG / s["id"]
    coll = json.loads((cdir / "collection.json").read_text())
    item_files = sorted(p for p in cdir.glob("*/*.json") if p.stem == p.parent.name)
    links = sorted((cdir / lk["href"]).resolve() for lk in coll["links"] if lk["rel"] == "item")
    items = [json.loads(p.read_text()) for p in item_files]
    hrefs += [a["href"] for it in items for k, a in it["assets"].items() if "data" in a["roles"]]
    hrefs += [a["href"] for a in coll["assets"].values() if "data" in a.get("roles", [])]
    parquet = cdir / "items.parquet"
    if not item_files:
        if parquet.exists() or "items" in coll["assets"]:
            failures.append(f"{s['id']}: an items.parquet without items")
        if s["kind"] == "species":
            failures.append(f"{s['id']}: a species collection with no items")
        print(f"ok  {s['id']}: collection-level data, no items, no index needed")
        continue
    if links != [p.resolve() for p in item_files]:
        failures.append(f"{s['id']}: item links and item files differ")
    if not parquet.exists():
        failures.append(f"{s['id']}: items.parquet is missing")
        continue
    if coll["assets"].get("items", {}).get("roles") != ["collection-mirror"]:
        failures.append(f"{s['id']}: no collection-mirror asset for items.parquet")
    table = pq.read_table(parquet)
    missing = REQUIRED - set(table.column_names)
    if missing:
        failures.append(f"{s['id']}: items.parquet lacks {sorted(missing)}")
    ids = table.column("id").to_pylist()
    if sorted(ids) != sorted(it["id"] for it in items) or len(set(ids)) != len(ids):
        failures.append(f"{s['id']}: parquet rows and item files differ")
    print(f"ok  {s['id']}: {len(items)} items, {len(ids)} parquet rows")

want = sorted(f"{bc.HTTPS}/{key}" for key in state["files"])
if sorted(hrefs) != want:
    failures.append(f"data assets {len(hrefs)} do not cover the state's {len(want)} files "
                    "one to one")


def digest_tree() -> dict:
    return {str(p.relative_to(bc.CATALOG)): hashlib.md5(p.read_bytes()).hexdigest()
            for p in sorted(bc.CATALOG.rglob("*")) if p.is_file()}


before = digest_tree()
bc.build()
after = digest_tree()
if before != after:
    diff = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    failures.append(f"a second build changed {diff[:10]}")

if failures:
    print("\n".join(f"FAIL {f}" for f in failures))
    raise SystemExit(1)
print("OK: the generated tree is complete and reproducible")
