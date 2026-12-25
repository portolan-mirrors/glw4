# GLW4: git-backed Portolan mirror

The tools and the tracked metadata of a Portolan catalog of FAO's Gridded
Livestock of the World v4 (GLW4, reference year 2015), published to Source
Cooperative at `s3://portolan-mirrors/glw4` and served at
<https://data.source.coop/portolan-mirrors/glw4/catalog.json>.
Tracking issue: [portolan-data#156](https://github.com/portolan-sdi/portolan-data/issues/156).
Contact: nissim@radiant.earth.

FAO's GeoTIFFs (17 files, about 170 MB, in the public Cloud Storage bucket
`fao-gismgr-glw4-data`) are never copied: they are COGs upstream and are
linked in place. The overviews, the thumbnails, the item indexes, the
metadata and the sync state are the only bytes this repository publishes.

Use conventional commits. Every claim in a `catalog/**/AGENTS.md` or README
is quoted from a source or measured from the data.

### Edit the generator, not its output

`tools/build_catalog.py` writes every STAC object, every `README.md` and
`AGENTS.md` under `catalog/`, and the styles; `tools/make_overview.py` and
`tools/make_thumbnail.py` build the overviews and thumbnails;
`tools/make_icon.py` draws `catalog/_assets/icon.png`. Nothing under
`catalog/` is hand-written. The collections, FAO's species descriptions, FAO's
colour maps and the thumbnail frames live in `tools/species.json`. Item JSON,
`items.parquet` and `overview.tif` are git-ignored: built and published, never
committed. Thumbnails are tracked.

### State

`work/state/upstream.json` holds FAO's listing (size, MD5, generation,
update time), the GISMGR raster records, each file's header and statistics,
the number-versus-density comparison per species, the overview and thumbnail
records, and the output of the README's country recipe. It is published at
`sync/upstream.json` in the bucket. `tools/build_catalog.py --from-published`
rebuilds the whole tree from it, with no download. Never hand-edit it.

The build refuses a state whose overview or thumbnail no longer matches its
source file, colour map or frame. After changing `palettes` or a `frame` in
`tools/species.json`, run `tools/sync.py` (CI: the sync workflow with force),
which rebuilds only the affected collections.

If FAO removes a mirrored raster, `tools/sync.py` stops with an error and the
sync opens an issue: decide whether the collection goes, then edit
`tools/species.json`. A file FAO adds is reported in the sync summary
(`unmirrored_files`, and `undocumented_codes` for a new GISMGR raster record)
and left out until `tools/species.json` describes it.

### Publishing

CI publishes: `.github/workflows/sync.yml` (weekly, after a change upstream)
and `.github/workflows/publish.yml` (on every push to main, while that commit
is still the tip), both with the org's OIDC role. To publish by hand from the
VM:

```bash
eval "$(~/.cargo/bin/source-coop creds --format env)"
env -u AWS_PROFILE .venv/bin/python tools/publish.py --via-proxy --confirm \
  && env -u AWS_PROFILE .venv/bin/python tools/publish_state.py --via-proxy --confirm
```

`tools/publish.py` runs `tools/preflight.py` first, uploads only changed files
and never deletes. Publish the state only after the catalog. This repository
does not use `portolan push`.

### Validation

`python3 tests/run_all.py` after a build. `tests/test_doc_queries.py` runs the
documented queries (published URLs, or `DOCS_BASE=catalog` before a publish).
`rashid check catalog/` with data probes reports PTL-DAT-009 and PTL-DAT-010 on
FAO's files (no embedded band statistics); the item assets carry the
statistics instead, and PORTO-CORE-073 exempts upstream hosts.

### Upstream facts that are easy to get wrong

- Two nodata values: about -3.4e38 (number layers) and -9999
  (density layers).
- For cattle, buffaloes, sheep and goats the density layer leaves out pixels
  the number layer fills; sum the number layer.
- FAO's description of the `D-DA` mapset says "number of animal per pixel";
  its unit, head/km², is the right one.
- Harvard Dataverse (CC0 1.0 per DataCite) and FAO's record (CC BY 4.0)
  disagree on the licence; this mirror follows FAO.
