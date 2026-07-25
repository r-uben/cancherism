"""Entry point for the numbered pipeline scripts: `uv run cancherism 09`.

The scripts keep their `NN_name.py` filenames because the numbering encodes
pipeline order. Those names are not valid module identifiers, so they are
loaded by path rather than imported.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


def _scripts_dir() -> Path:
    here = Path(__file__).resolve().parents[1] / "scripts"
    return here if here.is_dir() else Path.cwd() / "scripts"


def _load(path: Path):
    spec = importlib.util.spec_from_file_location(f"pipeline_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    scripts = _scripts_dir()
    steps = sorted(scripts.glob("[0-9][0-9]_*.py"))
    if len(sys.argv) != 2:
        print("usage: cancherism <NN>\n\nsteps:")
        for p in steps:
            print(f"  {p.name[:2]}  {p.stem[3:].replace('_', ' ')}")
        return 1

    want = sys.argv[1].zfill(2)
    match = [p for p in steps if p.name.startswith(f"{want}_")]
    if not match:
        print(f"no step {want} in {scripts}", file=sys.stderr)
        return 1

    _load(match[0]).main()
    return 0
