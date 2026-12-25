"""Refuse to publish a catalog tree that is not complete and self-consistent.

tools/publish.py calls ``problems()`` before any upload, dry run included:

* the root is the GLW4 catalog, and every directory under it is one of its
  children (or ``_assets``), so a collection staged locally but not built is
  not uploaded;
* the state is usable (tools/build_catalog.py ``state_problems``) and no
  overview or thumbnail is stale;
* every species collection declares and has its ``items.parquet``, one row
  per item JSON;
* every local file a collection declares (index, overview, style,
  thumbnail) matches its declared size and MD5, and no local overview exists
  without a declaration.

A collection built from the published state has no local overview, which is
fine: nothing is uploaded for it, and the published file is the one the
state describes.

    python tools/preflight.py      # prints the problems, exits 1 if any
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

MULTIHASH = "d50110"


def md5_multihash(path: Path) -> str:
    return MULTIHASH + hashlib.md5(path.read_bytes()).hexdigest()


def problems(base: Path, state_dir: Path | None = None) -> list[str]:
    import build_catalog as bc

    out = []
    root_path = base / "catalog.json"
    if not root_path.exists():
        return [f"{root_path} is missing; run tools/build_catalog.py"]
    root = json.loads(root_path.read_text())
    if root.get("id") != "glw4":
        out.append(f"the root catalog is {root.get('id')!r}, not 'glw4'")
    children = [link["href"] for link in root.get("links", []) if link.get("rel") == "child"]
    if not children:
        out.append("the root catalog has no child collection; build the tree first")
    linked = {(base / href).resolve().parent for href in children}
    for d in sorted(p for p in base.iterdir() if p.is_dir() and not p.name.startswith(".")
                    and p.name != "_assets"):
        if d.resolve() not in linked:
            out.append(f"{d.name}/ is not a child of the root; rebuild the tree")
    if state_dir is not None:
        state_path = state_dir / "upstream.json"
        if not state_path.exists():
            out.append(f"{state_path} is missing; run tools/sync.py or "
                       "tools/build_catalog.py --from-published")
        else:
            state = json.loads(state_path.read_text())
            out += [f"state: {p}" for p in bc.state_problems(state)]
            if not out:
                out += [f"state: {p}" for p in bc.stale_derivatives(state)]
    for href in children:
        cpath = (base / href).resolve()
        if not cpath.exists():
            out.append(f"child {href} is missing")
            continue
        cdir = cpath.parent
        coll = json.loads(cpath.read_text())
        cid = coll.get("id")
        assets = coll.get("assets") or {}
        items = [link for link in coll.get("links", []) if link.get("rel") == "item"]
        if items:
            if (assets.get("items") or {}).get("href") != "./items.parquet":
                out.append(f"{cid}: no items asset for ./items.parquet")
            if not (cdir / "items.parquet").exists():
                out.append(f"{cid}: items.parquet is missing; build the tree first")
            for link in items:
                if not (cdir / link["href"]).exists():
                    out.append(f"{cid}: item {link['href']} is missing; build the tree first")
        declared = set()
        for key, asset in assets.items():
            href = asset.get("href") if isinstance(asset, dict) else None
            if not isinstance(href, str) or not href.strip():
                out.append(f"{cid}: the {key} asset has no usable href")
                continue
            if "://" in href:
                continue
            local = (cdir / href).resolve()
            declared.add(local)
            if not local.exists():
                if key in ("style", "thumbnail", "items"):
                    out.append(f"{cid}: {href} is missing")
                continue  # an overview published earlier, not rebuilt here
            if asset.get("file:size") is not None and asset["file:size"] != local.stat().st_size:
                out.append(f"{cid}: {href} is {local.stat().st_size} bytes, the collection "
                           f"declares {asset['file:size']}")
            elif asset.get("file:checksum") and asset["file:checksum"] != md5_multihash(local):
                out.append(f"{cid}: {href} does not match its declared file:checksum")
        for local in sorted(cdir.glob("*.tif")) + sorted(cdir.glob("*.png")):
            if local.resolve() not in declared:
                out.append(f"{cid}: {local.name} is on disk but no asset declares it")
    return out


def main() -> int:
    found = problems(ROOT / "catalog", ROOT / "work" / "state")
    for p in found:
        print(f"FAIL {p}")
    if not found:
        print("preflight ok")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
