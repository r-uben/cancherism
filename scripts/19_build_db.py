#!/usr/bin/env python3
"""Build cancherism.db -- one relational store for stats, transcripts and claims.

Twenty-odd CSVs joined by naming convention let two silent failures through:
Marca's English feed (an Opta republication) counted as Spanish journalism, and
BBC match reports counted as live transcripts. Real keys plus an explicit
`attempt` table make both visible.

The design decisions worth knowing:

* `claim` is a first-class table. A called foul has an Opta id; an *uncalled*
  foul does not exist in Opta at all, so it can only be represented as a
  writer's assertion carrying a match, a minute and a name. Half the thesis is
  about uncalled fouls, so they need somewhere to live.
* `claim_foul` is many-to-many. A pattern claim ("he's kicked Yamal all half")
  maps onto several foul rows without being several independent claims.
* `attempt` records what was tried per match x outlet. Without it, "this outlet
  didn't mention the foul" is indistinguishable from "we never fetched this
  outlet for this match" -- the two look identical and mean opposite things.
* `outlet.desk_scope` marks whether an outlet covers the whole tournament or
  only its own nation's matches. The gap is a finding about football coverage,
  not a scraping backlog.
* `transcript.is_syndicated` survives from step 13: wire text republished under
  a masthead is not independent observation.
"""

from __future__ import annotations

import csv
import importlib.util
from collections import defaultdict
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
ANA = ROOT / "data" / "analysis"
DB = ROOT / "data" / "cancherism.db"

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE match (
  event_id    TEXT PRIMARY KEY,
  date        TEXT NOT NULL,
  stage       TEXT,
  home        TEXT,
  away        TEXT,
  referee     TEXT,
  venue       TEXT,
  attendance  INTEGER
);

CREATE TABLE team_match (
  event_id  TEXT NOT NULL REFERENCES match(event_id),
  team      TEXT NOT NULL,
  opponent  TEXT,
  is_home   INTEGER,
  fouls     REAL, yc REAL, rc REAL, poss REAL, tackles REAL,
  PRIMARY KEY (event_id, team)
);

CREATE TABLE foul (
  foul_id     TEXT PRIMARY KEY,
  event_id    TEXT NOT NULL REFERENCES match(event_id),
  minute_raw  TEXT,
  minute_num  REAL,
  period      INTEGER,
  foul_team   TEXT,
  foul_player TEXT,
  fk_zone     TEXT,
  x REAL, y REAL,
  text        TEXT
);
CREATE INDEX ix_foul_event ON foul(event_id, minute_num);

CREATE TABLE card (
  card_id     INTEGER PRIMARY KEY,
  event_id    TEXT NOT NULL REFERENCES match(event_id),
  minute_raw  TEXT,
  minute_num  REAL,
  card_type   TEXT,
  player      TEXT,
  team        TEXT,
  text        TEXT,
  -- Exactly one foul per card (nearest same-team foul within +/-3', same player
  -- preferred). A many-to-many link makes "expected cards" count fouls-near-a-card
  -- instead of cards: 283 cards flag 418 fouls under the loose rule.
  foul_id     TEXT REFERENCES foul(foul_id)
);
CREATE INDEX ix_card_event ON card(event_id, minute_num);

CREATE TABLE outlet (
  outlet_id      TEXT PRIMARY KEY,
  name           TEXT,
  country_family TEXT,
  language       TEXT,
  -- 'official' feed, 'global' desk (covers every match), 'national' (own team only)
  desk_scope     TEXT
);

-- What we tried, per match x outlet. The denominator for every coverage claim.
CREATE TABLE attempt (
  event_id  TEXT NOT NULL REFERENCES match(event_id),
  outlet_id TEXT NOT NULL REFERENCES outlet(outlet_id),
  kind      TEXT NOT NULL,       -- 'transcript' | 'article'
  -- 'ok', 'report_only', 'deleted_by_publisher', 'not_published', 'not_attempted'
  status    TEXT NOT NULL,
  n_items   INTEGER DEFAULT 0,
  note      TEXT,
  PRIMARY KEY (event_id, outlet_id, kind)
);

CREATE TABLE transcript (
  narration_id   TEXT PRIMARY KEY,
  event_id       TEXT NOT NULL REFERENCES match(event_id),
  outlet_id      TEXT NOT NULL REFERENCES outlet(outlet_id),
  seq            INTEGER,
  minute_raw     TEXT,
  minute_num     REAL,
  text           TEXT NOT NULL,
  is_syndicated  INTEGER DEFAULT 0,
  flag_foul INTEGER, flag_card INTEGER, flag_severity INTEGER,
  flag_var INTEGER, flag_penalty INTEGER
);
CREATE INDEX ix_tr_event ON transcript(event_id, minute_num);
CREATE INDEX ix_tr_outlet ON transcript(outlet_id);

CREATE TABLE article (
  article_id INTEGER PRIMARY KEY,
  event_id   TEXT REFERENCES match(event_id),
  outlet_id  TEXT REFERENCES outlet(outlet_id),
  path       TEXT,
  published  TEXT,
  text       TEXT
);

-- One writer asserting something about one moment. May or may not resolve to
-- an Opta foul: uncalled fouls exist only here.
CREATE TABLE claim (
  claim_id     INTEGER PRIMARY KEY,
  event_id     TEXT REFERENCES match(event_id),
  outlet_id    TEXT REFERENCES outlet(outlet_id),
  incident_id  TEXT,     -- project label: F01, F02, E01...
  claim_class  TEXT,     -- under_carded | uncalled_foul | over_carded | spoiling_style | ...
  stance       TEXT,     -- supports | opposes | silent
  minute_num   REAL,
  team         TEXT,
  player       TEXT,
  strength     TEXT,     -- strong | weak
  source_ref   TEXT,
  note         TEXT
);

CREATE TABLE claim_foul (
  claim_id  INTEGER NOT NULL REFERENCES claim(claim_id),
  foul_id   TEXT NOT NULL REFERENCES foul(foul_id),
  link_type TEXT,        -- 'exact' | 'pattern' | 'weak'
  PRIMARY KEY (claim_id, foul_id)
);
"""

OUTLETS = [
    # outlet_id, name, country_family, language, desk_scope
    ("espn_opta", "ESPN / Opta feed", "OFFICIAL", "en", "official"),
    ("sky", "Sky Sports", "UK", "en", "global"),
    ("bbc", "BBC Sport", "UK", "en", "global"),
    ("guardian", "The Guardian", "UK", "en", "global"),
    ("marca", "Marca (English ed.)", "ES", "en", "national"),
    ("marca_es", "Marca", "ES", "es", "national"),
    ("as_marca", "AS / Marca (articles)", "ES", "es", "national"),
    ("ole", "Olé", "AR", "es", "national"),
    ("clarin", "Clarín", "AR", "es", "national"),
]


def _load(stem: str):
    path = Path(__file__).with_name(stem)
    spec = importlib.util.spec_from_file_location(f"pipeline_{stem[:2]}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# The Opta fetch writes minute_raw only ("90'+3"). Every join in this database
# is on minutes, so parse it once here rather than in each consumer.
N = _load("08_path_minute_narration.py")


# Foul rows carry ESPN's team field; card rows are parsed out of commentary
# text, which uses FIFA's names. Six teams differ, and every card-to-foul join
# is on team name, so they silently scored zero cards until this map existed.
CARD_TEAM_ALIAS = {
    "Bosnia and Herzegovina": "Bosnia-Herzegovina",
    "Cabo Verde": "Cape Verde",
    "IR Iran": "Iran",
    "Korea Republic": "South Korea",
    "Côte d'Ivoire": "Ivory Coast",
    "USA": "United States",
}


def read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(v, cast=float):
    try:
        return cast(v)
    except (TypeError, ValueError):
        return None


def main() -> None:
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)

    # --- matches, teams, fouls, cards ---------------------------------
    fixtures = read(PROC / "tournament_fixtures.csv")
    con.executemany(
        "INSERT INTO match VALUES (?,?,?,?,?,?,?,?)",
        [
            (
                r["event_id"], r["date"], r["stage"], r["home"], r["away"],
                r["referee"], r["venue"], num(r["attendance"], int),
            )
            for r in fixtures
        ],
    )
    known = {r["event_id"] for r in fixtures}

    con.executemany(
        "INSERT OR IGNORE INTO team_match VALUES (?,?,?,?,?,?,?,?,?)",
        [
            (
                r["event_id"], r["team"], r["opponent"], num(r["is_home"], int),
                num(r["fouls"]), num(r["yc"]), num(r["rc"]),
                num(r["poss"]), num(r["tackles"]),
            )
            for r in read(PROC / "tournament_match_team.csv")
            if r["event_id"] in known
        ],
    )

    con.executemany(
        "INSERT OR IGNORE INTO foul VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        [
            (
                f"{r['event_id']}_{r['play_id']}", r["event_id"], r["minute_raw"],
                N.parse_minute(r.get("minute_raw") or ""), num(r.get("period"), int),
                r.get("foul_team"), r.get("foul_player"), r.get("fk_zone"),
                num(r.get("x")), num(r.get("y")), r.get("text"),
            )
            for r in read(PROC / "tournament_fouls.csv")
            if r["event_id"] in known
        ],
    )

    con.executemany(
        "INSERT INTO card (event_id,minute_raw,minute_num,card_type,player,team,text)"
        " VALUES (?,?,?,?,?,?,?)",
        [
            (
                r["event_id"], r["minute_raw"],
                N.parse_minute(r.get("minute_raw") or ""),
                r["card_type"], r.get("player"),
                CARD_TEAM_ALIAS.get((r.get("team") or "").strip(), (r.get("team") or "").strip()),
                r.get("text"),
            )
            for r in read(PROC / "tournament_cards.csv")
            if r["event_id"] in known
        ],
    )

    # --- one-to-one card -> foul assignment -----------------------------
    # Greedy nearest match, same player preferred, then same team within +/-3'.
    fouls_by = defaultdict(list)
    for fid, eid, tm, pl, mn in con.execute(
        "SELECT foul_id,event_id,foul_team,foul_player,minute_num FROM foul"
        " WHERE minute_num IS NOT NULL"
    ):
        fouls_by[(eid, tm)].append((mn, fid, (pl or "").strip()))
    taken: set[str] = set()
    links: list[tuple] = []
    for cid, eid, tm, pl, mn in con.execute(
        "SELECT card_id,event_id,team,player,minute_num FROM card"
        " WHERE minute_num IS NOT NULL ORDER BY event_id, minute_num"
    ):
        cands = [
            (abs(fm - mn), 0 if (pl or "").strip() == fpl else 1, fid)
            for fm, fid, fpl in fouls_by.get((eid, (tm or "").strip()), ())
            if abs(fm - mn) <= 3.0 and fid not in taken
        ]
        if not cands:
            continue
        # same player first, then closest in time
        cands.sort(key=lambda c: (c[1], c[0]))
        taken.add(cands[0][2])
        links.append((cands[0][2], cid))
    con.executemany("UPDATE card SET foul_id=? WHERE card_id=?", links)

    con.executemany("INSERT INTO outlet VALUES (?,?,?,?,?)", OUTLETS)
    valid_outlets = {o[0] for o in OUTLETS}

    # --- transcripts ---------------------------------------------------
    def tr_rows(rows: list[dict], outlet_of) -> list[tuple]:
        out = []
        for r in rows:
            oid = outlet_of(r)
            if r["event_id"] not in known or oid not in valid_outlets:
                continue
            out.append(
                (
                    r["narration_id"], r["event_id"], oid, num(r.get("seq"), int),
                    r.get("minute_raw"), num(r.get("minute_num")), r["text"],
                    num(r.get("is_syndicated"), int) or 0,
                    num(r.get("flag_foul"), int), num(r.get("flag_card"), int),
                    num(r.get("flag_severity"), int), num(r.get("flag_var"), int),
                    num(r.get("flag_penalty"), int),
                )
            )
        return out

    hand = read(ANA / "hf_narration_media_flagged.csv")
    # BBC swaps its live blog for a match report at full time, so the archived
    # BBC pages are reports. Their lines are article prose, not live posts, and
    # filing them as transcripts is what made 870 "narration" lines yield 15
    # foul mentions. Route them to `article`, one row per match.
    bbc_lines = [r for r in hand if r["source"] == "bbc"]
    hand = [r for r in hand if r["source"] != "bbc"]

    batches = [
        tr_rows(read(ANA / "hf_narration_tournament.csv"), lambda r: "espn_opta"),
        tr_rows(read(ANA / "hf_narration_sky.csv"), lambda r: "sky"),
        tr_rows(hand, lambda r: r["source"]),
    ]
    for b in batches:
        con.executemany(
            "INSERT OR IGNORE INTO transcript VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", b
        )

    by_match: dict[str, list[str]] = {}
    for r in bbc_lines:
        if r["event_id"] in known:
            by_match.setdefault(r["event_id"], []).append(r["text"])
    con.executemany(
        "INSERT INTO article (event_id,outlet_id,path,published,text)"
        " VALUES (?,?,?,?,?)",
        [
            (eid, "bbc", "data/raw/liveblogs/path/", None, "\n".join(txt))
            for eid, txt in by_match.items()
        ],
    )
    bbc_articles = set(by_match)

    # --- claims from the hand-coded consensus files ---------------------
    fam_outlet = {"ES": "as_marca", "AR": "clarin", "UK": "bbc"}
    claims: list[tuple] = []
    for inc in ("F01", "F02", "E01"):
        for r in read(PROC / f"country_consensus_{inc}.csv"):
            stance_raw = (r.get("stance") or "").strip()
            stance = (
                "opposes" if "oppose" in stance_raw
                else "silent" if "silent" in stance_raw
                else "supports"
            )
            claims.append(
                (
                    None, r.get("event_id"), fam_outlet.get(r.get("country_family")),
                    inc, stance_raw or None, stance,
                    num(r.get("foul_minute")), None, r.get("player"),
                    None, r.get("country_family"), r.get("notes"),
                )
            )
    con.executemany(
        "INSERT INTO claim (claim_id,event_id,outlet_id,incident_id,claim_class,"
        "stance,minute_num,team,player,strength,source_ref,note)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        claims,
    )

    # --- attempts: what we actually tried, per match x outlet ------------
    counts: dict[tuple[str, str], int] = {}
    for eid, oid, n in con.execute(
        "SELECT event_id, outlet_id, COUNT(*) FROM transcript GROUP BY 1,2"
    ):
        counts[(eid, oid)] = n

    sky_fetched = {p.stem for p in (ROOT / "data/raw/liveblogs/sky").glob("*.json")}

    attempts = []
    for eid in known:
        for oid, _n, fam, _lang, scope in OUTLETS:
            n = counts.get((eid, oid), 0)
            if oid == "bbc":
                # The live text is gone from BBC's servers and absent from the
                # Internet Archive; what we hold is the replacement report.
                status = "report_only" if eid in bbc_articles else "deleted_by_publisher"
                note = "BBC replaces the live blog with a match report at full time"
                n = 0
            elif n:
                status, note = "ok", None
            elif oid == "sky" and eid in sky_fetched:
                # Page exists, Sky simply ran no blog -- all twelve are
                # simultaneous final-round group games. Attempted, not published.
                status = "not_published"
                note = "match page exists; Sky published no live blog"
            elif scope == "national":
                status = "not_attempted"
                note = "national desk; covers own team's matches only"
            else:
                status, note = "not_attempted", None
            attempts.append((eid, oid, "transcript", status, n, note))
    con.executemany(
        "INSERT INTO attempt VALUES (?,?,?,?,?,?)", attempts
    )

    con.commit()

    # --- report ----------------------------------------------------------
    print(f"built {DB.relative_to(ROOT)}")
    for t in (
        "match", "team_match", "foul", "card", "outlet",
        "transcript", "article", "claim", "claim_foul", "attempt",
    ):
        n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  {t:12s} {n:>7,}")

    print("\ntranscript coverage by outlet:")
    for oid, fam, scope, matches, lines in con.execute(
        "SELECT o.outlet_id, o.country_family, o.desk_scope,"
        " COUNT(DISTINCT t.event_id), COUNT(*)"
        " FROM outlet o JOIN transcript t USING(outlet_id)"
        " GROUP BY 1 ORDER BY 4 DESC"
    ):
        print(f"  {oid:11s} {fam:8s} {scope:9s} {matches:>4} matches  {lines:>7,} lines")

    print("\nattempt status (transcripts):")
    for status, n in con.execute(
        "SELECT status, COUNT(*) FROM attempt WHERE kind='transcript'"
        " GROUP BY 1 ORDER BY 2 DESC"
    ):
        print(f"  {status:22s} {n:>5}")
    con.close()


if __name__ == "__main__":
    main()
