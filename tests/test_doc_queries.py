#!/usr/bin/env python3
"""Run every SQL and Python fence in the published docs; fail on an error or
an empty result.

The docs under catalog/ are the only copy of the queries: this reads them
from the Markdown (the root and every collection README and AGENTS.md). SQL
runs in DuckDB with httpfs and spatial, Python in a subprocess with this
interpreter. A fence preceded by ``<!-- no-rows -->`` may return no rows.
The README's cattle-per-country output must equal what its recipe prints.

    python tests/test_doc_queries.py                      # the published URLs
    DOCS_BASE=catalog python tests/test_doc_queries.py    # the local tree
"""
import os
import re
import subprocess
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from build_catalog import PUBLIC  # noqa: E402

CATALOG = ROOT / "catalog"
LOCAL = os.environ.get("DOCS_BASE")
FENCE = re.compile(r"(<!-- no-rows -->\s*)?```(sql|python)\n(.*?)```", re.S)
PRINTED = re.compile(r"It printed, on the last build:\n\n```text\n(.*?)```", re.S)


def docs() -> list[Path]:
    out = [CATALOG / "README.md", CATALOG / "AGENTS.md"]
    for coll in sorted(CATALOG.glob("*/collection.json")):
        out += [coll.parent / "README.md", coll.parent / "AGENTS.md"]
    return [p for p in out if p.exists()]


def localize(code: str) -> str:
    """Point the catalog's own published URLs at the local tree; FAO's hrefs stay."""
    if not LOCAL:
        return code
    return code.replace(PUBLIC, str((ROOT / LOCAL).resolve()))


def run_sql(code: str) -> list:
    con = duckdb.connect()
    con.sql("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;")
    result = []
    for stmt in (s.strip() for s in code.split(";")):
        if not stmt or all(line.strip().startswith("--") for line in stmt.splitlines()):
            continue
        result = con.execute(stmt).fetchall()
        print("    " + repr(result[:3])[:300])
    return result


def run_python(code: str) -> str:
    # The recipes read public HTTPS URLs: a reader's AWS setup must not matter.
    env = {k: v for k, v in os.environ.items() if k != "AWS_PROFILE"}
    env.update(AWS_CONFIG_FILE=os.devnull, AWS_SHARED_CREDENTIALS_FILE=os.devnull,
               AWS_ACCESS_KEY_ID="invalid", AWS_SECRET_ACCESS_KEY="invalid")
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                          env=env, timeout=900)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip().splitlines()[-1] if proc.stderr else "failed")
    print("    " + proc.stdout.strip()[:300])
    return proc.stdout


failures, ran = [], 0
for path in docs():
    text = path.read_text()
    printed = PRINTED.search(text)
    for m in FENCE.finditer(text):
        allow_empty, lang, code = bool(m.group(1)), m.group(2), localize(m.group(3))
        where = f"{path.relative_to(ROOT)} ({lang}, line {text[:m.start()].count(chr(10)) + 1})"
        print(f"run {where}")
        ran += 1
        try:
            if lang == "sql":
                rows = len(run_sql(code))
            else:
                stdout = run_python(code)
                rows = len(stdout.strip().splitlines())
                if printed and m.end() <= printed.start() and \
                        text[m.end():printed.start()].count("```") == 0 and \
                        stdout != printed.group(1):
                    failures.append(f"{where}: printed output differs from the README's")
        except Exception as exc:  # noqa: BLE001 - report every failing fence
            failures.append(f"{where}: {exc}")
            continue
        if rows == 0 and not allow_empty:
            failures.append(f"{where}: returned no rows")

print(f"\n{ran} fence(s) run")
if ran == 0:
    failures.append("no SQL or Python fence found under catalog/")
if failures:
    print("\n".join(f"FAIL {f}" for f in failures))
    sys.exit(1)
print("every documented query ran")
