#!/usr/bin/env python3
"""Parse harvested Sky live blogs into narration rows.

Each Sky post repeats the running score as its first line and ends with share
links; the substance is the middle, usually prefixed with a match minute
("90+6: ..."). Output matches hf_narration_media.csv's schema so Sky rows stack
with the hand-collected outlets and with the Opta stream.

Unlike the archived BBC pages -- which are post-match reports, not live blogs --
these are journalist prose written during the match, which is what the media
layer needed.
"""

from __future__ import annotations

import csv
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAWSKY = ROOT / "data" / "raw" / "liveblogs" / "sky"
PROC = ROOT / "data" / "processed"
OUT = ROOT / "data" / "analysis"

SHARE = re.compile(r"^(Share on \w+|Share by email|Copy link)$", re.I)
SCORELINE = re.compile(r"^.{2,40}\s\d+-\d+\s.{2,40}$")
MINUTE = re.compile(r"^(\d{1,3})(?:\s*\+\s*(\d{1,2}))?\s*:\s*(.*)$", re.S)


def _load(stem: str):
    path = Path(__file__).with_name(stem)
    spec = importlib.util.spec_from_file_location(f"pipeline_{stem[:2]}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


N = _load("08_path_minute_narration.py")


def clean_post(text: str) -> tuple[str, str, float | None]:
    """Strip score header and share links; pull the leading match minute."""
    lines = [ln.strip() for ln in (text or "").replace("\xa0", " ").split("\n")]
    lines = [ln for ln in lines if ln and not SHARE.match(ln)]
    if lines and SCORELINE.match(lines[0]):
        lines = lines[1:]
    if not lines:
        return "", "", None

    body = "\n".join(lines).strip()
    m = MINUTE.match(body)
    if not m:
        return body, "", None
    base, extra, rest = m.group(1), m.group(2), m.group(3).strip()
    minute_raw = f"{base}+{extra}'" if extra else f"{base}'"
    minute_num = float(base) + (int(extra) / 100.0 if extra else 0.0)
    return rest or body, minute_raw, minute_num


def main() -> None:
    refs = {}
    fx_path = PROC / "tournament_fixtures.csv"
    if fx_path.exists():
        with fx_path.open(encoding="utf-8") as f:
            refs = {r["event_id"]: r for r in csv.DictReader(f)}

    rows: list[dict] = []
    files = sorted(RAWSKY.glob("*.json"))
    for path in files:
        d = json.loads(path.read_text(encoding="utf-8"))
        eid = d["event_id"]
        meta = refs.get(eid, {})
        # Sky renders newest-first; reverse so seq runs with the match.
        for i, post in enumerate(reversed(d.get("posts") or [])):
            text, minute_raw, minute_num = clean_post(post.get("text", ""))
            if len(text) < 15:
                continue
            rows.append(
                {
                    "narration_id": f"sky_{eid}_{i}",
                    "source_type": "media_mbm",
                    "source": "sky",
                    "country_family": "UK",
                    "event_id": eid,
                    "match": d["match"],
                    "date": d["date"],
                    "stage": d.get("stage") or meta.get("stage", ""),
                    "referee": meta.get("referee", ""),
                    "seq": i,
                    "minute_raw": minute_raw,
                    "minute_num": minute_num if minute_num is not None else "",
                    "text": text,
                    **N.flag_text(text),
                }
            )

    OUT.mkdir(parents=True, exist_ok=True)
    N.write_csv(OUT / "hf_narration_sky.csv", rows)

    matches = len({r["event_id"] for r in rows})
    timed = sum(1 for r in rows if r["minute_num"] != "")
    foul = sum(r["flag_foul"] for r in rows)
    card = sum(r["flag_card"] for r in rows)
    sev = sum(r["flag_severity"] for r in rows)
    print(
        f"{len(rows):,} Sky posts over {matches} matches "
        f"({timed:,} minute-stamped)\n"
        f"  foul-flagged: {foul:,}   card-flagged: {card:,}   severity: {sev:,}"
    )
    per = len(rows) / matches if matches else 0
    print(f"  mean posts/match: {per:.0f}   mean foul mentions/match: {foul / matches:.1f}")


if __name__ == "__main__":
    main()
