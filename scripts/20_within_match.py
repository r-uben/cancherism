#!/usr/bin/env python3
"""Within-match test: are Argentina's fouls covered more than their opponent's?

Step 18 compared Argentina's fouls to other teams' fouls and split by stage.
That does not settle it: opposition quality rises through a tournament, so a
side may genuinely foul harder in the knockouts than it did against weak group
opponents. Coverage rising with round is consistent with a real change in play.

Comparing the two teams *inside one match* removes that. Both sides share the
referee, the writer, the stakes, the broadcast and each other's quality; the
only thing that differs is who committed the foul. The question becomes whether
Argentina's within-match gap is unusual against every other team-match.

Two estimates:
  * Mantel-Haenszel odds ratio, strata = match, exposure = fouled-by-Argentina.
    A direct within-match test over Argentina's eight games.
  * The distribution of within-match coverage gaps over all team-matches, so
    Argentina's gaps can be read against a population rather than a hunch.

Opponent strength is reported alongside (rounds the opponent reached), since
that is the confound the design is meant to absorb.
"""

from __future__ import annotations

import csv
import math
import sqlite3
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "cancherism.db"
OUT = ROOT / "output"

WINDOW = 2.0
ARG = "Argentina"
MIN_SIDE = 5  # fouls per side for a match to enter the distribution

FOUL_COVERAGE = """
WITH cov AS (
  SELECT f.foul_id, f.event_id, f.foul_team,
         MAX(CASE WHEN t.flag_foul = 1 THEN 1 ELSE 0 END) AS covered
  FROM foul f
  JOIN attempt a ON a.event_id = f.event_id AND a.outlet_id = 'sky'
                AND a.kind = 'transcript' AND a.status = 'ok'
  LEFT JOIN transcript t ON t.event_id = f.event_id AND t.outlet_id = 'sky'
       AND t.minute_num IS NOT NULL
       AND ABS(t.minute_num - f.minute_num) <= ?
  WHERE f.minute_num IS NOT NULL AND f.foul_team IS NOT NULL
  GROUP BY f.foul_id
)
SELECT c.event_id, m.stage, m.date, c.foul_team, COUNT(*), SUM(c.covered)
FROM cov c JOIN match m ON m.event_id = c.event_id
GROUP BY c.event_id, c.foul_team
"""


def main() -> None:
    con = sqlite3.connect(DB)

    # rounds reached, as an opponent-strength proxy
    order = {
        "Group Stage": 1, "Round of 32": 2, "Round of 16": 3,
        "Quarterfinals": 4, "Semifinals": 5, "3rd-Place Match": 5, "Final": 6,
    }
    depth: dict[str, int] = defaultdict(int)
    for team, stage in con.execute("SELECT team, stage FROM team_match tm"
                                   " JOIN match m USING(event_id)"):
        depth[team] = max(depth[team], order.get(stage, 1))

    sides: dict[str, dict[str, tuple[int, int]]] = defaultdict(dict)
    meta: dict[str, tuple[str, str]] = {}
    for eid, stage, date, team, n, k in con.execute(FOUL_COVERAGE, (WINDOW,)):
        sides[eid][team] = (n, k or 0)
        meta[eid] = (stage, date)

    # --- Mantel-Haenszel over Argentina's matches ------------------------
    num = den = 0.0
    var_num = 0.0
    rows_arg = []
    for eid, by_team in sides.items():
        if ARG not in by_team or len(by_team) != 2:
            continue
        opp = next(t for t in by_team if t != ARG)
        n1, k1 = by_team[ARG]          # Argentina fouls, covered
        n2, k2 = by_team[opp]
        a, b = k1, n1 - k1             # ARG covered / not
        c, d = k2, n2 - k2             # OPP covered / not
        tot = a + b + c + d
        if tot == 0 or (a + c) == 0 or (b + d) == 0:
            continue
        num += a * d / tot
        den += b * c / tot
        # Robins-Breslow-Greenland variance components
        p, q = (a + d) / tot, (b + c) / tot
        var_num += (p * (a * d) + q * (b * c)) / (2 * tot * tot) if tot else 0
        rows_arg.append(
            (meta[eid][1], meta[eid][0], opp, depth[opp], n1, k1, n2, k2)
        )

    or_mh = num / den if den else float("nan")

    # --- distribution of within-match gaps over all team-matches ---------
    gaps: list[tuple[float, str, str]] = []
    for eid, by_team in sides.items():
        if len(by_team) != 2:
            continue
        t1, t2 = list(by_team)
        for a_t, b_t in ((t1, t2), (t2, t1)):
            n1, k1 = by_team[a_t]
            n2, k2 = by_team[b_t]
            if n1 < MIN_SIDE or n2 < MIN_SIDE:
                continue
            gaps.append((k1 / n1 - k2 / n2, a_t, eid))
    gaps.sort(reverse=True)
    arg_gaps = [g for g in gaps if g[1] == ARG]
    mean_arg = sum(g[0] for g in arg_gaps) / len(arg_gaps) if arg_gaps else 0.0
    allv = [g[0] for g in gaps]
    mean_all = sum(allv) / len(allv)
    sd = math.sqrt(sum((v - mean_all) ** 2 for v in allv) / (len(allv) - 1))
    pctile = 100 * sum(1 for v in allv if v < mean_arg) / len(allv)

    md = [
        "# Within-match coverage: Argentina vs its own opponent",
        "",
        "Both sides of a match share the referee, the writer, the stakes and each",
        "other's quality, so comparing them removes the rising-opposition confound",
        "that the stage split in `coverage_bias.md` cannot.",
        "",
        "## Argentina's eight matches",
        "",
        "| Date | Stage | Opponent | Opp rounds | ARG fouls | covered | Opp fouls | covered |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for date, stage, opp, dep, n1, k1, n2, k2 in sorted(rows_arg):
        md.append(
            f"| {date} | {stage} | {opp} | {dep} | {n1} | {k1} "
            f"({100 * k1 / n1:.0f}%) | {n2} | {k2} ({100 * k2 / n2:.0f}%) |"
        )

    md += [
        "",
        f"**Mantel-Haenszel odds ratio, stratified by match: {or_mh:.2f}.**",
        "",
        "Above 1 means an Argentine foul was likelier to be written about than an",
        "opponent's foul in the same game.",
        "",
        "## Against every other team-match",
        "",
        f"Across {len(gaps)} team-match observations (both sides with ≥{MIN_SIDE} "
        f"fouls), the mean within-match coverage gap is {100 * mean_all:+.1f}pp "
        f"with SD {100 * sd:.1f}pp — centred on zero by construction.",
        "",
        f"Argentina's mean gap is **{100 * mean_arg:+.1f}pp**, at the "
        f"**{pctile:.0f}th percentile** of that distribution.",
        "",
        "| Rank | Team | Match | Gap |",
        "|---:|---|---|---:|",
    ]
    for i, (g, t, eid) in enumerate(gaps[:8], 1):
        st, dt = meta[eid]
        md.append(f"| {i} | {t} | {dt} {st} | {100 * g:+.1f}pp |")
    for g, t, eid in arg_gaps:
        st, dt = meta[eid]
        r = gaps.index((g, t, eid)) + 1
        md.append(f"| {r} | **{t}** | {dt} {st} | {100 * g:+.1f}pp |")

    md += [
        "",
        "## Reading it",
        "",
        "The MH odds ratio and the percentile answer the same question two ways.",
        "If both sit near 1.0 and the 50th percentile, journalists were not",
        "singling out Argentina's fouls relative to the team it was playing, and",
        f"the stage pattern in `coverage_bias.md` is better explained by who",
        "Argentina met than by how Argentina played.",
        "",
        "Still one outlet, and eight matches is a thin stratum set.",
        "",
    ]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "within_match.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
