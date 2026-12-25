#!/usr/bin/env python3
"""Run every gate. Exit non-zero if any fails.

The list is explicit rather than globbed so that the gates are visible in one
place and adding one is a deliberate edit. Run from anywhere, after a build
(tools/sync.py, or tools/build_catalog.py --from-published):

    python3 tests/run_all.py

tests/test_doc_queries.py is not in the list: it reads the published
catalog, so CI runs it after a publish and on a schedule.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

TESTS = [
    "test_links.py",
    "test_publish.py",
    "test_generated.py",
    "test_sync.py",
    "test_stac_valid.py",
    "test_conformance.py",
]

failed = []
for name in TESTS:
    path = HERE / name
    if not path.exists():
        print(f"missing gate: {path}")
        failed.append(name)
        continue
    print(f"\n=== {name} " + "=" * (60 - len(name)), flush=True)
    if subprocess.run([sys.executable, str(path)]).returncode != 0:
        failed.append(name)

print()
if failed:
    print("FAILED: " + ", ".join(failed))
    raise SystemExit(1)
print("all gates passed")
