#!/usr/bin/env python3
"""Extract Opta narration for all 104 WC2026 matches from the step-10 cache.

Step 08 builds `hf_narration_opta.csv` for Argentina's eight matches only. This
writes the same schema for the whole tournament, so media coverage of Argentine
fouls has a denominator: how often does *any* foul, by any team, draw comment.

Minute parsing and event flags are imported from step 08 so the tournament rows
and the path rows are flagged by one definition.
"""

from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "opta"
PROC = ROOT / "data" / "processed"
OUT = ROOT / "data" / "analysis"


def _load(stem: str):
    path = Path(__file__).with_name(stem)
    spec = importlib.util.spec_from_file_location(f"pipeline_{stem[:2]}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


N = _load("08_path_minute_narration.py")


def fixtures() -> dict[str, dict]:
    with (PROC / "tournament_fixtures.csv").open(encoding="utf-8") as f:
        return {r["event_id"]: r for r in csv.DictReader(f)}


def main() -> None:
    fx = fixtures()
    rows: list[dict] = []
    missing: list[str] = []

    for eid, meta in sorted(fx.items(), key=lambda kv: kv[1]["date"]):
        cache = RAW / f"summary_{eid}.json"
        if not cache.exists():
            missing.append(eid)
            continue
        summary = json.loads(cache.read_text(encoding="utf-8"))
        label = meta["label"] or f"{meta['home']} v {meta['away']}"
        for i, it in enumerate(summary.get("commentary") or []):
            text = (it.get("text") or "").strip()
            if not text:
                continue
            minute_raw = ((it.get("time") or {}).get("displayValue") or "").strip()
            mn = N.parse_minute(minute_raw)
            rows.append(
                {
                    "narration_id": f"opta_{eid}_{i}",
                    "source_type": "opta",
                    "source": "espn_opta",
                    "country_family": "OFFICIAL",
                    "event_id": eid,
                    "match": label,
                    "date": meta["date"],
                    "stage": meta["stage"],
                    "referee": meta["referee"],
                    "seq": i,
                    "minute_raw": minute_raw,
                    "minute_num": mn if mn is not None else "",
                    "text": text,
                    **N.flag_text(text),
                }
            )

    OUT.mkdir(parents=True, exist_ok=True)
    N.write_csv(OUT / "hf_narration_tournament.csv", rows)

    matches = len({r["event_id"] for r in rows})
    fouls = sum(r["flag_foul"] for r in rows)
    sev = sum(r["flag_severity"] for r in rows)
    print(
        f"{len(rows):,} narration lines over {matches} matches "
        f"({fouls:,} foul-flagged, {sev:,} severity-flagged)"
    )
    if missing:
        print(f"WARNING no cached summary for {len(missing)} matches: {missing}")
        print("run step 10 first")


if __name__ == "__main__":
    main()
