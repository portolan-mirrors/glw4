#!/usr/bin/env python3
"""Upload the state the published catalog was built from.

Writes work/state/upstream.json to <write_prefix>/sync/upstream.json, beside
the catalog: FAO's listing, the GISMGR records, each file's header and
statistics, and the overview and thumbnail records. tools/sync.py compares
the next listing with it, and tools/build_catalog.py --from-published
rebuilds the tree from it. Run it only after tools/publish.py --confirm
succeeded: the state must never get ahead of the published catalog, or the
next sync would see no change and skip a republish.

Run: .venv/bin/python tools/publish_state.py [--via-proxy] --confirm
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish  # noqa: E402

STATE_FILE = Path(__file__).resolve().parent.parent / "work" / "state" / "upstream.json"


def checked_state(path: Path = STATE_FILE) -> Path:
    """The state file, after the checks that make it safe to publish."""
    from build_catalog import stale_derivatives, state_problems
    if not path.exists():
        sys.exit(f"missing {path}; run tools/sync.py first")
    state = json.loads(path.read_text())
    found = state_problems(state)
    if not found:
        found = stale_derivatives(state)
    if found:
        sys.exit(f"{path.name} is not publishable: {found[:5]}")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--confirm", action="store_true", help="actually upload")
    parser.add_argument("--via-proxy", action="store_true",
                        help="write through data.source.coop (see publish.py)")
    args = parser.parse_args()
    config = publish.load_config()
    if args.via_proxy:
        config = publish.via_proxy(config)
    bucket, prefix = publish.split_s3_uri(config["write_prefix"])
    path = checked_state()
    key = f"{prefix}/sync/{path.name}"
    print(f"  {'upload' if args.confirm else 'would upload'}  s3://{bucket}/{key}")
    if not args.confirm:
        print("dry run. re-run with --confirm to upload.")
        return 0
    client = publish.s3_client(publish.aws_session(config), config)
    client.upload_file(str(path), bucket, key, ExtraArgs={"ContentType": "application/json"})
    print("uploaded the sync state")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
