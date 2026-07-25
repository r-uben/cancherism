#!/usr/bin/env python3
"""Context-adjusted cards for every team-match, not just every team.

Step 21 pooled each team's fouls across its whole run, which can average away a
single anomalous match -- and a single match is exactly what the under-carding
claim is about. Here the same expected-cards model is applied per team-match,
fitting on every foul *outside that match* so neither side informs its own
prediction.

Fitting is Newton/IRLS rather than gradient descent: 104 leave-one-match-out
fits are otherwise too slow.

The multiple-comparisons point is load-bearing. With ~200 team-match rows, about
ten will clear |z| > 1.96 by chance alone. Any single suspicious match has to be
read against that, which is why the report counts how many rows exceed the
threshold and compares it with the number chance predicts.
"""

from __future__ import annotations

import math
import sqlite3
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "cancherism.db"
OUT = ROOT / "output"

L2 = 1.0
MIN_FOULS = 6      # a side needs some fouls before O/E means anything
ARG = "Argentina"

QUERY = """
SELECT f.foul_id, f.event_id, f.foul_team, f.foul_player,
       f.minute_num, f.period, f.x, f.y,
       (SELECT COUNT(*) FROM card c
         WHERE c.event_id = f.event_id AND c.team = f.foul_team
           AND c.minute_num IS NOT NULL
           AND ABS(c.minute_num - f.minute_num) <= 3) AS carded
FROM foul f
WHERE f.minute_num IS NOT NULL AND f.foul_team IS NOT NULL
ORDER BY f.event_id, f.minute_num
"""


def features(r: dict) -> list[float]:
    x, y = r["x"], r["y"]
    return [
        1.0,
        r["minute_num"] / 90.0,
        1.0 if r["period"] and r["period"] > 1 else 0.0,
        min(r["nth_player"], 5) / 5.0,
        min(r["nth_team"], 20) / 20.0,
        x / 100.0,
        abs(y - 50.0) / 50.0,
        (x / 100.0) ** 2,
    ]


def solve(A: list[list[float]], b: list[float]) -> list[float]:
    """Gaussian elimination with partial pivoting."""
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-12:
            continue
        M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r == c:
                continue
            f = M[r][c] / M[c][c]
            for k in range(c, n + 1):
                M[r][k] -= f * M[c][k]
    return [M[i][n] / M[i][i] if abs(M[i][i]) > 1e-12 else 0.0 for i in range(n)]


def fit_irls(X: list[list[float]], y: list[int], iters: int = 12) -> list[float]:
    d = len(X[0])
    w = [0.0] * d
    for _ in range(iters):
        g = [0.0] * d
        H = [[0.0] * d for _ in range(d)]
        for xi, yi in zip(X, y):
            z = sum(wj * xj for wj, xj in zip(w, xi))
            p = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))
            wt = max(p * (1 - p), 1e-6)
            e = yi - p
            for j in range(d):
                g[j] += e * xi[j]
                for k in range(j, d):
                    H[j][k] += wt * xi[j] * xi[k]
        for j in range(1, d):          # ridge, intercept unpenalised
            g[j] -= L2 * w[j]
            H[j][j] += L2
        for j in range(d):
            for k in range(j):
                H[j][k] = H[k][j]
        step = solve(H, g)
        w = [wj + sj for wj, sj in zip(w, step)]
        if max(abs(s) for s in step) < 1e-8:
            break
    return w


def predict(w: list[float], xi: list[float]) -> float:
    z = sum(wj * xj for wj, xj in zip(w, xi))
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))


def main() -> None:
    con = sqlite3.connect(DB)
    cols = ["foul_id", "event_id", "team", "player", "minute_num", "period",
            "x", "y", "carded"]
    rows = [dict(zip(cols, r)) for r in con.execute(QUERY)]
    for r in rows:
        r["carded"] = 1 if r["carded"] else 0

    sp: dict[tuple, int] = defaultdict(int)
    st: dict[tuple, int] = defaultdict(int)
    for r in rows:
        sp[(r["event_id"], r["player"])] += 1
        st[(r["event_id"], r["team"])] += 1
        r["nth_player"] = sp[(r["event_id"], r["player"])]
        r["nth_team"] = st[(r["event_id"], r["team"])]

    meta = {
        eid: (date, stage, ref)
        for eid, date, stage, ref in con.execute(
            "SELECT event_id, date, stage, referee FROM match"
        )
    }

    by_match: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_match[r["event_id"]].append(r)

    out: list[tuple] = []
    for eid, fouls in by_match.items():
        others = [r for r in rows if r["event_id"] != eid]
        w = fit_irls([features(r) for r in others], [r["carded"] for r in others])
        for team in {r["team"] for r in fouls}:
            own = [r for r in fouls if r["team"] == team]
            if len(own) < MIN_FOULS:
                continue
            ps = [predict(w, features(r)) for r in own]
            exp = sum(ps)
            obs = sum(r["carded"] for r in own)
            var = sum(p * (1 - p) for p in ps)
            z = (obs - exp) / math.sqrt(var) if var > 0 else 0.0
            date, stage, ref = meta[eid]
            out.append((z, obs - exp, eid, date, stage, ref, team, len(own), obs, exp))

    out.sort()
    n = len(out)
    exceed_lo = sum(1 for r in out if r[0] < -1.96)
    exceed_hi = sum(1 for r in out if r[0] > 1.96)
    chance = 0.025 * n

    def block(rowset, title) -> list[str]:
        md = [f"### {title}", "",
              "| Date | Stage | Team | Referee | Fouls | Cards | Expected | z |",
              "|---|---|---|---|---:|---:|---:|---:|"]
        for z, _d, _e, date, stage, ref, team, nf, obs, exp in rowset:
            mark = " **<-**" if team == ARG else ""
            md.append(
                f"| {date} | {stage} | {team}{mark} | {ref} | {nf} | {obs} "
                f"| {exp:.1f} | {z:+.2f} |"
            )
        return md + [""]

    md = [
        "# Context-adjusted cards, per team-match",
        "",
        "Expected cards from foul context (minute, period, the player's nth foul,",
        "the team's running foul count, pitch position), fitted on every foul",
        "outside the match in question. Negative z = fewer cards than comparable",
        "fouls drew elsewhere.",
        "",
        f"{n} team-matches with ≥{MIN_FOULS} fouls.",
        "",
        "## How many outliers should there be anyway?",
        "",
        f"At the 5% level, chance alone predicts about **{chance:.0f}** rows below",
        f"z = −1.96 and **{chance:.0f}** above. Observed: **{exceed_lo}** below and",
        f"**{exceed_hi}** above.",
        "",
        "Any individual suspicious match has to be read against that. Picking the",
        "most extreme row out of two hundred and treating its z as a p-value is",
        "the error this section exists to prevent.",
        "",
    ]
    md += block(out[:12], "Most under-carded relative to context")
    md += block(list(reversed(out[-8:])), "Most over-carded relative to context")

    arg = [r for r in out if r[6] == ARG]
    arg.sort(key=lambda r: r[3])
    md += ["## Argentina's matches", ""]
    md += block(arg, "All eight, chronological")[1:]

    mean_z = sum(r[0] for r in arg) / len(arg) if arg else 0.0
    tot_obs = sum(r[8] for r in arg)
    tot_exp = sum(r[9] for r in arg)
    ranks = sorted(r[0] for r in out)
    pos = sum(1 for z in ranks if z < mean_z)
    md += [
        f"Across the eight, Argentina drew **{tot_obs} cards against "
        f"{tot_exp:.1f} expected** (O/E {tot_obs / tot_exp:.2f}); mean z "
        f"{mean_z:+.2f}, around the {100 * pos / n:.0f}th percentile of all "
        "team-matches.",
        "",
        "## Limits",
        "",
        "- Tactical and positional cardability only. Force, recklessness and",
        "  intent are not in an event feed, so this cannot see a *recadito*.",
        "- Expected cards come from how referees actually behaved, so z measures",
        "  deviation from average treatment, not from the Laws.",
        "- Cards link to fouls by same-team ±3′; a card with no nearby foul by",
        "  that team is not attributed to one.",
        "",
    ]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "match_cardability.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
