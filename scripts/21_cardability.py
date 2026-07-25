#!/usr/bin/env python3
"""Cards per foul is biased. Model expected cards from foul context instead.

A team can commit 500 fouls and deserve no card; a low card rate is then correct
officiating, not favouritism. The quantity that identifies leniency is
P(card | the foul warranted one), and every card-rate figure in this repo so far
has computed P(card | foul), treating all fouls as interchangeable.

Cardability is not fully observable without video -- force, recklessness and
intent are not in an event feed. But three cautionable situations leave traces
that are:

  * persistent infringement -> a player's nth foul in the match
  * stopping play in a dangerous position -> pitch coordinates
  * accumulating game state -> minute, period, the team's running foul count

So: fit P(card | context) by logistic regression, leave one team out, and
predict that team's fouls from how referees treated everybody else's. Observed
minus expected is the residual of interest.

Read O/E as deviation from *average* treatment, not from correct treatment: the
model is trained on referee behaviour, so it inherits whatever the average
referee does. And it cannot see a stamp -- what it measures is tactical and
positional cardability, not violent conduct.
"""

from __future__ import annotations

import math
import sqlite3
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "cancherism.db"
OUT = ROOT / "output"

MIN_FOULS = 30
L2 = 1.0          # ridge penalty
ITERS = 4000
LR = 0.25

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
    """Context a referee can see, scaled to comparable magnitudes."""
    x, y = r["x"], r["y"]
    return [
        1.0,
        r["minute_num"] / 90.0,
        1.0 if r["period"] and r["period"] > 1 else 0.0,
        min(r["nth_player"], 5) / 5.0,
        min(r["nth_team"], 20) / 20.0,
        x / 100.0,
        abs(y - 50.0) / 50.0,          # distance from the centre lane
        (x / 100.0) ** 2,
    ]


def fit(X: list[list[float]], y: list[int]) -> list[float]:
    """Ridge-penalised logistic regression, batch gradient descent."""
    d = len(X[0])
    w = [0.0] * d
    n = len(X)
    for _ in range(ITERS):
        g = [0.0] * d
        for xi, yi in zip(X, y):
            z = sum(wj * xj for wj, xj in zip(w, xi))
            p = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))
            e = p - yi
            for j in range(d):
                g[j] += e * xi[j]
        for j in range(d):
            reg = 0.0 if j == 0 else L2 * w[j]
            w[j] -= LR * (g[j] + reg) / n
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

    seen_p: dict[tuple, int] = defaultdict(int)
    seen_t: dict[tuple, int] = defaultdict(int)
    for r in rows:
        kp = (r["event_id"], r["player"])
        kt = (r["event_id"], r["team"])
        seen_p[kp] += 1
        seen_t[kt] += 1
        r["nth_player"] = seen_p[kp]
        r["nth_team"] = seen_t[kt]

    by_team: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_team[r["team"]].append(r)

    results = []
    for team, own in sorted(by_team.items()):
        if len(own) < MIN_FOULS:
            continue
        others = [r for r in rows if r["team"] != team]
        w = fit([features(r) for r in others], [r["carded"] for r in others])
        exp = sum(predict(w, features(r)) for r in own)
        obs = sum(r["carded"] for r in own)
        # variance of a sum of independent Bernoullis
        var = sum((p := predict(w, features(r))) * (1 - p) for r in own)
        z = (obs - exp) / math.sqrt(var) if var > 0 else 0.0
        results.append((team, len(own), obs, exp, obs / exp if exp else 0.0, z))

    results.sort(key=lambda t: t[4])

    md = [
        "# Expected cards from foul context",
        "",
        "Cards per foul treats every foul as equally cardable. This does not: for",
        "each team, a logistic model of P(card | context) is fitted on *every other",
        "team's* fouls and used to predict that team's own. Context is minute,",
        "period, the player's nth foul of the match (persistent infringement), the",
        "team's running foul count, and pitch position.",
        "",
        "O/E below 1 means fewer cards than the same fouls drew for everyone else.",
        "",
        "| Team | Fouls | Observed | Expected | O/E | z |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for team, n, obs, exp, oe, z in results:
        mark = " **<-**" if team in ("Argentina", "Spain", "Egypt") else ""
        md.append(
            f"| {team}{mark} | {n} | {obs} | {exp:.1f} | {oe:.2f} | {z:+.2f} |"
        )

    pos = {t: i for i, (t, *_) in enumerate(results, 1)}
    md += ["", "## Where the finalists sit", ""]
    for t in ("Argentina", "Spain", "Egypt"):
        if t in pos:
            _, n, obs, exp, oe, z = next(r for r in results if r[0] == t)
            md.append(
                f"- **{t}**: rank {pos[t]} of {len(results)} from most lenient. "
                f"{obs} cards against {exp:.1f} expected (O/E {oe:.2f}, z {z:+.2f})."
            )

    md += [
        "",
        "## What this can and cannot see",
        "",
        "Observable cardability only. Persistent infringement is a count, stopping",
        "play in a dangerous area has a positional signature, and late-game",
        "accumulation is in the clock. Force, recklessness and intent are not in an",
        "event feed — a stamp and a shirt-pull look identical here.",
        "",
        "That matters for this project specifically: the *recadito* and intensity",
        "part of the cancherismo claim is exactly the part this model is blind to.",
        "It can test whether a team's tactical fouling was under-punished; it",
        "cannot test whether their fouls were nastier. Only L3 video can.",
        "",
        "The model is also trained on referee behaviour, so O/E measures deviation",
        "from how referees actually treated comparable fouls — not from how the",
        "Laws say they should have.",
        "",
    ]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cardability.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
