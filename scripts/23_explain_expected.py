#!/usr/bin/env python3
"""Show the arithmetic behind one team-match's expected cards.

Expected cards is not a rate applied to a foul count. Each foul gets its own
probability of drawing a card, given the context a referee sees, and the
expectation is the sum of those probabilities. This prints the fitted
coefficients and then every foul's contribution, so any row in
match_cardability.md can be checked by hand.

Worked on the two rows the analysis turns on: Spain in the final, and Argentina
in the Egypt round of 16.
"""

from __future__ import annotations

import math
import sqlite3
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "cancherism.db"
OUT = ROOT / "output"

CASES = [("760517", "Spain"), ("760509", "Argentina")]

NAMES = [
    "intercept",
    "minute/90 (capped)",
    "extra time",
    "second half",
    "player's nth foul /5",
    "team's nth foul /20",
    "x/100 (own goal -> opp goal)",
    "|y-50|/50 (off centre)",
    "(x/100)^2",
]


def _load(stem: str):
    import importlib.util
    path = Path(__file__).with_name(stem)
    spec = importlib.util.spec_from_file_location(f"pipeline_{stem[:2]}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


M = _load("22_match_cardability.py")


def main() -> None:
    con = sqlite3.connect(DB)
    cols = ["foul_id", "event_id", "team", "player", "minute_num", "period",
            "x", "y", "carded"]
    rows = [dict(zip(cols, r)) for r in con.execute(M.QUERY)]
    for r in rows:
        r["carded"] = 1 if r["carded"] else 0
    sp: dict[tuple, int] = defaultdict(int)
    st: dict[tuple, int] = defaultdict(int)
    for r in rows:
        sp[(r["event_id"], r["player"])] += 1
        st[(r["event_id"], r["team"])] += 1
        r["nth_player"] = sp[(r["event_id"], r["player"])]
        r["nth_team"] = st[(r["event_id"], r["team"])]

    base = sum(r["carded"] for r in rows) / len(rows)
    md = [
        "# How expected cards is computed",
        "",
        f"Unit of analysis is one called foul. Outcome: did *this* foul draw a",
        f"card, using the one-to-one card->foul link. Base rate across the",
        f"tournament: **{100 * base:.1f}%** "
        f"({sum(r['carded'] for r in rows)} of {len(rows)} fouls).",
        "",
        "For a foul, log-odds of a card = sum of coefficient x feature. Expected",
        "cards for a team-match is the **sum of per-foul probabilities**, not a",
        "rate times a count — so 21 fouls in an eventful late game expect more",
        "than 21 fouls in a quiet first half.",
        "",
    ]

    for eid, team in CASES:
        others = [r for r in rows if r["event_id"] != eid]
        w = M.fit_irls([M.features(r) for r in others],
                       [r["carded"] for r in others])
        own = sorted(
            (r for r in rows if r["event_id"] == eid and r["team"] == team),
            key=lambda r: r["minute_num"],
        )
        date, stage = con.execute(
            "SELECT date, stage FROM match WHERE event_id=?", (eid,)
        ).fetchone()

        md += [
            f"## {team}, {stage}, {date}",
            "",
            "Fitted on every foul outside this match:",
            "",
            "| Feature | Coefficient |",
            "|---|---:|",
        ]
        for name, coef in zip(NAMES, w):
            md.append(f"| {name} | {coef:+.3f} |")

        md += [
            "",
            "Each of this side's fouls, and what the model gives it:",
            "",
            "| Min | Player nth | Team nth | x | p(card) | Carded? |",
            "|---:|---:|---:|---:|---:|:--:|",
        ]
        tot = 0.0
        for r in own:
            p = M.predict(w, M.features(r))
            tot += p
            md.append(
                f"| {r['minute_num']:.0f} | {r['nth_player']} | {r['nth_team']} "
                f"| {r['x']:.0f} | {p:.3f} | {'yes' if r['carded'] else ''} |"
            )
        obs = sum(r["carded"] for r in own)
        var = sum((p := M.predict(w, M.features(r))) * (1 - p) for r in own)
        z = (obs - tot) / math.sqrt(var) if var else 0.0
        md += [
            "",
            f"**Sum of probabilities = {tot:.2f} expected cards** from "
            f"{len(own)} fouls (a flat base rate would give "
            f"{len(own) * base:.2f}). Observed {obs}.",
            "",
            f"Variance = sum of p(1-p) = {var:.2f}, so SD = {math.sqrt(var):.2f} "
            f"and z = ({obs} - {tot:.2f}) / {math.sqrt(var):.2f} = **{z:+.2f}**.",
            "",
        ]

    md += [
        "## Why the variance matters",
        "",
        "Expected cards is a sum of coin flips with different biases, so its SD is",
        "large relative to its mean at these counts. Three expected cards carries",
        "an SD around 1.5 — seeing zero is roughly two SDs out, which sounds",
        "striking until you remember 195 team-matches were examined.",
        "",
        "The variance also assumes fouls are independent given context. Within a",
        "match they are not quite: a referee runs one threshold all game. That",
        "makes these z values slightly optimistic.",
        "",
    ]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "expected_explained.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
