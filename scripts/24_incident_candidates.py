#!/usr/bin/env python3
"""Pull every transcript post that describes a challenge, decision or complaint.

The severity signal this project needs is in the prose, not in pitch
coordinates. A live writer saw the incident and characterised it -- "leaves the
Spaniard in a heap", "very fortunate not to get a card", "denied a free-kick" --
and those descriptions cover the two things the event feed structurally cannot:
how bad a foul was, and fouls that were never given.

This step only *selects* candidates; it deliberately does not judge them. The
recall filter is broad and lexical, because the alternative -- deciding severity
with a keyword list -- is exactly the mistake that made flag_severity useless.
Classification happens in step 25, by reading each post.

Output: data/analysis/incident_candidates.csv, one row per candidate post, with
the nearest Opta foul (if any) already attached. Posts with no nearby foul are
the uncalled-foul channel and are kept, not dropped.
"""

from __future__ import annotations

import csv
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "cancherism.db"
OUT = ROOT / "data" / "analysis"

NEAR = 2.0  # minutes, for attaching an Opta foul

# Broad recall net. Anything that might be a challenge, a decision, a protest or
# a piece of card talk. Precision is step 25's job.
PATTERNS = re.compile(
    r"\b("
    r"foul|free[- ]kick|challenge|tackle|booking|booked|yellow|red card|card\b|"
    r"penalt|handball|var\b|referee|official|whistle|advantage|"
    r"clatter|hack|scythe|lunge|studs|elbow|shove|barge|push|pull(?:ed|s)? back|"
    r"drag(?:ged|s)? (?:him|down)|trip|late|reckless|cynical|dangerous|nasty|"
    r"off the ball|dissent|simulat|dive|dives|dived|protest|furious|angry|"
    r"appeal|complain|let(?:s|ting)? (?:him|that) go|no card|should have|"
    r"lucky|fortunate|get away with|melee|scuffle|afters|square up"
    r")\b",
    re.I,
)


def main() -> None:
    con = sqlite3.connect(DB)

    fouls: dict[str, list[tuple]] = {}
    for eid, fid, mn, team, player in con.execute(
        "SELECT event_id, foul_id, minute_num, foul_team, foul_player FROM foul"
        " WHERE minute_num IS NOT NULL"
    ):
        fouls.setdefault(eid, []).append((mn, fid, team, player))

    carded = {
        fid for (fid,) in con.execute(
            "SELECT foul_id FROM card WHERE foul_id IS NOT NULL"
        )
    }

    rows: list[dict] = []
    q = """
    SELECT t.narration_id, t.event_id, t.outlet_id, t.minute_num, t.text,
           m.date, m.stage, m.home, m.away, m.referee
    FROM transcript t JOIN match m ON m.event_id = t.event_id
    WHERE t.outlet_id != 'espn_opta' AND t.is_syndicated = 0
    ORDER BY t.event_id, t.seq
    """
    for nid, eid, oid, mn, text, date, stage, home, away, ref in con.execute(q):
        flat = " ".join((text or "").split())
        if len(flat) < 25 or not PATTERNS.search(flat):
            continue

        near_id = near_team = near_player = None
        near_gap = None
        if mn is not None:
            cands = [
                (abs(fm - mn), fid, tm, pl)
                for fm, fid, tm, pl in fouls.get(eid, ())
                if abs(fm - mn) <= NEAR
            ]
            if cands:
                cands.sort()
                near_gap, near_id, near_team, near_player = cands[0]

        rows.append(
            {
                "narration_id": nid,
                "event_id": eid,
                "date": date,
                "stage": stage,
                "fixture": f"{home} v {away}",
                "referee": ref,
                "outlet_id": oid,
                "minute_num": mn if mn is not None else "",
                "opta_foul_id": near_id or "",
                "opta_foul_team": near_team or "",
                "opta_foul_player": near_player or "",
                "opta_gap_min": f"{near_gap:.2f}" if near_gap is not None else "",
                "opta_carded": int(near_id in carded) if near_id else "",
                "text": flat,
            }
        )

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "incident_candidates.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    timed = [r for r in rows if r["minute_num"] != ""]
    matched = [r for r in timed if r["opta_foul_id"]]
    unmatched = [r for r in timed if not r["opta_foul_id"]]
    print(f"{len(rows):,} candidate posts over "
          f"{len({r['event_id'] for r in rows})} matches")
    print(f"  minute-stamped:            {len(timed):,}")
    print(f"  with an Opta foul within {NEAR:g}': {len(matched):,}")
    print(f"  with NO nearby Opta foul:  {len(unmatched):,}  "
          f"<- candidate uncalled fouls / non-foul decisions")
    print(f"  of the matched, uncarded:  "
          f"{sum(1 for r in matched if r['opta_carded'] == 0):,}")


if __name__ == "__main__":
    main()
