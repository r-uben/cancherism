#!/usr/bin/env python3
"""Fetch ESPN/Opta data for the FULL WC2026 fixture list (all 104 matches).

Produces the tournament-wide population that Argentina's path is measured
against, plus referee identity per match — the crossing structure needed to
separate referee strictness from team foul propensity.

Foul/card/boxscore extraction is imported from 01_fetch_opta_path.py so the
tournament panel and the ARG-path tables share one definition. Do not
re-implement the parsers here: divergent definitions would make the ARG
numbers non-comparable to the baseline, which is the whole point.
"""

from __future__ import annotations

import importlib.util
import json
import time
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "opta"
PROC = ROOT / "data" / "processed"

# WC2026: opening match to final (inclusive). Scoreboard caps at 100 events per
# request, so days are queried one at a time and deduped by event id.
FIRST_DAY = date(2026, 6, 11)
LAST_DAY = date(2026, 7, 19)

SCOREBOARD = (
    "https://site.api.espn.com/apis/site/v2/sports/soccer/"
    "fifa.world/scoreboard?dates={ymd}"
)


def _load_fetcher():
    """Import the numeric-prefixed sibling module (plain `import` can't)."""
    path = Path(__file__).with_name("01_fetch_opta_path.py")
    spec = importlib.util.spec_from_file_location("opta_fetch", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


F = _load_fetcher()


def list_fixtures() -> list[dict]:
    """Every WC2026 event id, one scoreboard call per day."""
    seen: dict[str, dict] = {}
    day = FIRST_DAY
    while day <= LAST_DAY:
        data = F.get_json(SCOREBOARD.format(ymd=day.strftime("%Y%m%d")))
        for ev in data.get("events") or []:
            eid = ev.get("id")
            if not eid or eid in seen:
                continue
            comp = (ev.get("competitions") or [{}])[0]
            home = away = None
            for c in comp.get("competitors") or []:
                name = (c.get("team") or {}).get("displayName")
                if c.get("homeAway") == "home":
                    home = name
                else:
                    away = name
            seen[eid] = {
                "event_id": int(eid),
                "date": (ev.get("date") or "")[:10],
                "home": home,
                "away": away,
                "label": ev.get("shortName"),
            }
        day += timedelta(days=1)
        time.sleep(0.2)
    return sorted(seen.values(), key=lambda r: (r["date"], r["event_id"]))


def match_meta(summary: dict) -> dict:
    """Referee, round label, venue, attendance."""
    info = summary.get("gameInfo") or {}
    referee = None
    for off in info.get("officials") or []:
        if ((off.get("position") or {}).get("name") or "") == "Referee":
            referee = off.get("fullName") or off.get("displayName")
            break
    season_name = ((summary.get("header") or {}).get("season") or {}).get("name") or ""
    # "2026 FIFA World Cup, Final" -> "Final"
    stage = season_name.split(",")[-1].strip() if "," in season_name else season_name
    return {
        "referee": referee,
        "stage": stage,
        "venue": ((info.get("venue") or {}).get("fullName")),
        "attendance": info.get("attendance"),
    }


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)

    fixtures = list_fixtures()
    print(f"fixtures: {len(fixtures)}")

    fixture_rows: list[dict] = []
    all_fouls: list[dict] = []
    all_cards: list[dict] = []
    panel: list[dict] = []

    for i, fx in enumerate(fixtures, 1):
        eid, label, dt = fx["event_id"], fx["label"], fx["date"]
        cache = RAW / f"summary_{eid}.json"
        if cache.exists():
            s = json.loads(cache.read_text(encoding="utf-8"))
        else:
            s = F.fetch_summary(eid)
            cache.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
            time.sleep(0.35)

        meta = match_meta(s)
        fixture_rows.append({**fx, **meta})

        all_fouls.extend(F.extract_fouls(s, eid, label, dt))
        all_cards.extend(F.extract_cards(s, eid, label, dt))

        box = F.boxscore_discipline(s, eid, label)
        names = [b["team"] for b in box]
        for b in box:
            opp = next((n for n in names if n != b["team"]), None)
            panel.append(
                {
                    "event_id": eid,
                    "date": dt,
                    "stage": meta["stage"],
                    "referee": meta["referee"],
                    "team": b["team"],
                    "opponent": opp,
                    "is_home": int(b["team"] == fx["home"]),
                    "fouls": b["fouls"],
                    "yc": b["yc"],
                    "rc": b["rc"],
                    "poss": b["poss"],
                    "tackles": b["tackles"],
                }
            )
        print(f"[{i}/{len(fixtures)}] {eid} {label} ref={meta['referee']}")

    F.write_csv(PROC / "tournament_fixtures.csv", fixture_rows)
    F.write_csv(PROC / "tournament_fouls.csv", all_fouls)
    F.write_csv(PROC / "tournament_cards.csv", all_cards)
    F.write_csv(PROC / "tournament_match_team.csv", panel)

    refs = {r["referee"] for r in fixture_rows if r["referee"]}
    missing_ref = [r["event_id"] for r in fixture_rows if not r["referee"]]
    print(
        f"done: {len(fixture_rows)} matches, {len(all_fouls)} fouls, "
        f"{len(all_cards)} cards, {len(refs)} referees"
    )
    if missing_ref:
        print(f"WARNING no referee for {len(missing_ref)} matches: {missing_ref}")


if __name__ == "__main__":
    main()
