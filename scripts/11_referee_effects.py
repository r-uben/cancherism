#!/usr/bin/env python3
"""Referee-adjusted discipline: is Argentina's soft notebook team- or referee-specific?

Uses the full-tournament team-match panel (step 10). For every Argentina match,
compares Argentina's cards-per-foul against the same referee's behaviour in
their *other* matches (leave-one-out). If the gap survives that subtraction it
is Argentina-specific; if it vanishes, the referee was lenient to everyone.

Cards here are boxscore yc+rc, not the +/-3' foul link used in step 05 — so the
rates are internally consistent tournament-wide but not identical to the
path-file numbers.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
OUT = ROOT / "output"

ARG = "Argentina"


def norm_referee(name: str) -> str:
    """ESPN gives most officials as 'First Last' but at least one as 'Last, First'."""
    if "," in name:
        last, _, first = name.partition(",")
        return f"{first.strip()} {last.strip()}".strip()
    return name


def load_panel() -> list[dict]:
    rows = []
    with (PROC / "tournament_match_team.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                r["fouls"] = float(r["fouls"] or 0)
                r["cards"] = float(r["yc"] or 0) + float(r["rc"] or 0)
            except ValueError:
                continue
            r["referee"] = norm_referee(r["referee"] or "")
            if r["fouls"] > 0:
                rows.append(r)
    return rows


def rate(cards: float, fouls: float) -> float | None:
    return cards / fouls if fouls else None


def main() -> None:
    panel = load_panel()

    # --- team totals -----------------------------------------------------
    tf, tc, tm = defaultdict(float), defaultdict(float), defaultdict(int)
    for r in panel:
        tf[r["team"]] += r["fouls"]
        tc[r["team"]] += r["cards"]
        tm[r["team"]] += 1
    teams = sorted(
        ((t, tm[t], tf[t], tc[t], rate(tc[t], tf[t])) for t in tf),
        key=lambda x: x[4],
    )
    arg_rank = [i for i, t in enumerate(teams, 1) if t[0] == ARG][0]

    # --- referee totals --------------------------------------------------
    rf, rc, rmatch = defaultdict(float), defaultdict(float), defaultdict(set)
    for r in panel:
        rf[r["referee"]] += r["fouls"]
        rc[r["referee"]] += r["cards"]
        rmatch[r["referee"]].add(r["event_id"])

    # --- Argentina path, referee-adjusted --------------------------------
    arg_rows = [r for r in panel if r["team"] == ARG]
    arg_rows.sort(key=lambda r: r["date"])
    lines = []
    for r in arg_rows:
        ref, eid = r["referee"], r["event_id"]
        opp = next(
            (o for o in panel if o["event_id"] == eid and o["team"] != ARG), None
        )
        # leave-one-out referee baseline: this referee's other matches
        lo_f = rf[ref] - sum(
            x["fouls"] for x in panel if x["event_id"] == eid and x["referee"] == ref
        )
        lo_c = rc[ref] - sum(
            x["cards"] for x in panel if x["event_id"] == eid and x["referee"] == ref
        )
        lines.append(
            {
                "match": f"{r['team']} v {opp['team'] if opp else '?'}",
                "stage": r["stage"],
                "referee": ref,
                "ref_matches": len(rmatch[ref]),
                "arg_fouls": r["fouls"],
                "arg_cards": r["cards"],
                "arg_rate": rate(r["cards"], r["fouls"]),
                "opp_rate": rate(opp["cards"], opp["fouls"]) if opp else None,
                "ref_other_rate": rate(lo_c, lo_f),
            }
        )

    # --- report ----------------------------------------------------------
    def pct(v):
        return "n/a" if v is None else f"{100 * v:.1f}%"

    md = ["# Referee-adjusted discipline (full tournament)", ""]
    md.append(
        f"Panel: {len({r['event_id'] for r in panel})} matches, "
        f"{int(sum(tf.values()))} fouls, {int(sum(tc.values()))} cards, "
        f"{len(rf)} referees (mean {len(panel) / 2 / len(rf):.1f} matches each)."
    )
    md += [
        "",
        "## Where Argentina sits (cards per called foul, all teams)",
        "",
        f"Argentina ranks **{arg_rank} of {len(teams)}** from most lenient "
        f"notebook to strictest: {pct(rate(tc[ARG], tf[ARG]))} "
        f"({int(tc[ARG])} cards / {int(tf[ARG])} fouls over {tm[ARG]} matches).",
        "",
        "| Rank | Team | M | Fouls | Cards | Cards/foul |",
        "|---:|---|---:|---:|---:|---:|",
    ]
    for i, (t, m, f_, c_, rt) in enumerate(teams, 1):
        if i <= 5 or i > len(teams) - 3 or t == ARG:
            mark = " **<-**" if t == ARG else ""
            md.append(f"| {i} | {t}{mark} | {m} | {int(f_)} | {int(c_)} | {pct(rt)} |")

    # deep-run teams only: 3-match group-stage exits are too noisy to rank
    deep = [t for t in teams if t[1] >= 5]
    arg_deep = [i for i, t in enumerate(deep, 1) if t[0] == ARG][0]
    md += [
        "",
        "## Deep-run teams only (5+ matches)",
        "",
        f"Restricted to teams with comparable exposure, Argentina ranks "
        f"**{arg_deep} of {len(deep)}**.",
        "",
        "| Rank | Team | M | Fouls | Cards | Cards/foul |",
        "|---:|---|---:|---:|---:|---:|",
    ]
    for i, (t, m, f_, c_, rt) in enumerate(deep, 1):
        mark = " **<-**" if t in (ARG, "Spain") else ""
        md.append(f"| {i} | {t}{mark} | {m} | {int(f_)} | {int(c_)} | {pct(rt)} |")

    md += [
        "",
        "## Argentina's path, against the same referee elsewhere",
        "",
        "`ref elsewhere` = that referee's cards/foul across both teams in their",
        "other matches. If `ARG` is far below it, the leniency is Argentina-specific.",
        "",
        "| Match | Stage | Referee | Ref M | ARG | Opp | Ref elsewhere |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for r in lines:
        md.append(
            f"| {r['match']} | {r['stage']} | {r['referee']} | {r['ref_matches']} "
            f"| {pct(r['arg_rate'])} | {pct(r['opp_rate'])} "
            f"| {pct(r['ref_other_rate'])} |"
        )

    md += [
        "",
        "## Caveat",
        "",
        f"{len(rf)} referees over {len({r['event_id'] for r in panel})} matches means "
        f"~{len(panel) / 2 / len(rf):.1f} matches each. Leave-one-out referee means rest on",
        "one or two matches and are correspondingly noisy; read them as a direction",
        "check, not an estimate. Proper referee fixed effects need shrinkage or a",
        "multi-tournament panel.",
        "",
    ]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "referee_effects.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
