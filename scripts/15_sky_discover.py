#!/usr/bin/env python3
"""Map Sky Sports live-blog IDs to WC2026 fixtures.

Sky ignores the team slug in /football/<slug>/live/<id> -- the numeric id alone
resolves the match, ids run sequentially through the tournament, and the page
title carries both teams and the date. So discovery is a plain id walk; no
browser needed.

Writes data/processed/sky_match_ids.csv, which step 16 consumes. Sky keeps its
live blogs after the final whistle (BBC replaces them with a match report), so
this is the route to journalist minute-by-minute for the whole tournament.
"""

from __future__ import annotations

import csv
import re
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"

UA = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    )
}
URL = "https://www.skysports.com/football/x/live/{id}"
TITLE = re.compile(
    r"<title>\s*Live Commentary\s*-\s*(.+?)\s+vs\s+(.+?)\s*\|\s*(\d{2})\.(\d{2})\.(\d{4})",
    re.I,
)

# Observed anchors: 549770 = 13 Jun, 549790 = 18 Jun. Tournament runs 11 Jun-19 Jul.
ID_START, ID_END = 549_735, 549_910


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z]", "", s)


def tokens(name: str) -> set[str]:
    """Sky abbreviates ('Czech Rep', 'S. Africa'); compare on prefixes."""
    parts = [p for p in re.split(r"[^A-Za-z]+", name or "") if len(p) > 1]
    return {norm(p)[:4] for p in parts if norm(p)}


def fetch_title(mid: int) -> tuple[str, str, str] | None:
    req = urllib.request.Request(URL.format(id=mid), headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            head = r.read(60_000).decode("utf-8", "replace")
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
        return None
    m = TITLE.search(head)
    if not m:
        return None
    home, away, dd, mm, yyyy = m.groups()
    return home.strip(), away.strip(), f"{yyyy}-{mm}-{dd}"


def main() -> None:
    with (PROC / "tournament_fixtures.csv").open(encoding="utf-8") as f:
        fixtures = list(csv.DictReader(f))
    by_date: dict[str, list[dict]] = {}
    for fx in fixtures:
        by_date.setdefault(fx["date"], []).append(fx)

    rows: list[dict] = []
    matched: set[str] = set()
    misses = 0

    for mid in range(ID_START, ID_END + 1):
        got = fetch_title(mid)
        time.sleep(0.25)
        if not got:
            misses += 1
            continue
        home, away, date = got

        # Sky's kickoff date can sit a day either side of the ESPN date (US times).
        cands: list[dict] = []
        y, mo, d = (int(x) for x in date.split("-"))
        for delta in (0, -1, 1):
            key = f"{y:04d}-{mo:02d}-{d + delta:02d}"
            cands += by_date.get(key, [])

        best, score, same_day = None, 0, False
        st = tokens(home) | tokens(away)
        for fx in cands:
            s = len(st & (tokens(fx["home"]) | tokens(fx["away"])))
            if s > score:
                best, score, same_day = fx, s, fx["date"] == date
        # Two tokens is the safe bar, but Sky renames some sides outright
        # ("USA" for United States), so one token plus an exact date is enough.
        if not best or score < (1 if same_day else 2):
            continue

        rows.append(
            {
                "event_id": best["event_id"],
                "sky_id": mid,
                "date": best["date"],
                "sky_date": date,
                "match": f"{best['home']} v {best['away']}",
                "sky_title": f"{home} vs {away}",
                "stage": best["stage"],
                "match_tokens": score,
            }
        )
        matched.add(best["event_id"])
        print(f"  {mid} -> {best['event_id']}  {home} vs {away}  ({best['stage']})")

    rows.sort(key=lambda r: (r["date"], r["event_id"]))
    with (PROC / "sky_match_ids.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["event_id"])
        w.writeheader()
        w.writerows(rows)

    missing = [fx for fx in fixtures if fx["event_id"] not in matched]
    print(
        f"\nmatched {len(matched)}/{len(fixtures)} fixtures "
        f"({len(rows)} sky pages, {misses} ids with no live blog)"
    )
    if missing:
        print(f"UNMATCHED ({len(missing)}):")
        for fx in missing[:15]:
            print(f"  {fx['event_id']} {fx['date']} {fx['home']} v {fx['away']}")


if __name__ == "__main__":
    main()
