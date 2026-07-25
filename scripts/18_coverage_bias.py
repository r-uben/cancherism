#!/usr/bin/env python3
"""Do journalists write about Argentina's fouls more than other teams' fouls?

This is the question the project needed a denominator for. Every called foul in
the tournament (step 10) is matched against Sky's live-blog posts for the same
match (step 17) within a minute window; a foul is "covered" when a nearby post
carries foul or severity language.

Both sides now exist for all 48 teams under one writer's conventions, so
Argentina's coverage rate can be compared with a population rather than
asserted. Cards are linked to fouls by same-match, same-team, +/-3' -- the step
05 rule, applied tournament-wide -- because coverage of an uncarded foul is the
quantity the under-carding claim is actually about.
"""

from __future__ import annotations

import csv
import importlib.util
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
ANA = ROOT / "data" / "analysis"
OUT = ROOT / "output"

WINDOW = 2.0  # minutes either side
CARD_WINDOW = 3.0
MIN_FOULS = 30  # teams below this are too noisy to rank


def _load(stem: str):
    path = Path(__file__).with_name(stem)
    spec = importlib.util.spec_from_file_location(f"pipeline_{stem[:2]}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


N = _load("08_path_minute_narration.py")


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> None:
    fouls = read(PROC / "tournament_fouls.csv")
    cards = read(PROC / "tournament_cards.csv")
    sky = read(ANA / "hf_narration_sky.csv")

    covered_events = {r["event_id"] for r in sky}

    # journalist posts with a minute, per match
    posts_by_event: dict[str, list[tuple[float, dict]]] = defaultdict(list)
    for r in sky:
        if r["minute_num"]:
            posts_by_event[r["event_id"]].append((float(r["minute_num"]), r))

    cards_by_event: dict[str, list[tuple[float, str]]] = defaultdict(list)
    for c in cards:
        m = N.parse_minute(c.get("minute_raw") or "")
        if m is not None:
            cards_by_event[c["event_id"]].append((m, (c.get("team") or "").strip()))

    stats: dict[str, dict[str, int]] = defaultdict(
        lambda: {"fouls": 0, "unc": 0, "cov": 0, "unc_cov": 0, "sev": 0}
    )
    # (ARG|OTH, is_knockout) -> [n_fouls, n_covered]
    bucket: dict[tuple[str, bool], list[int]] = defaultdict(lambda: [0, 0])
    stage_of = {r["event_id"]: r["stage"] for r in read(PROC / "tournament_fixtures.csv")}
    skipped = 0

    for f in fouls:
        eid = f["event_id"]
        if eid not in covered_events:
            skipped += 1
            continue
        team = (f.get("foul_team") or "").strip()
        mn = N.parse_minute(f.get("minute_raw") or "")
        if not team or mn is None:
            continue

        carded = any(
            abs(cm - mn) <= CARD_WINDOW and ct == team
            for cm, ct in cards_by_event.get(eid, ())
        )
        near = [p for pm, p in posts_by_event.get(eid, ()) if abs(pm - mn) <= WINDOW]
        cov = any(p["flag_foul"] == "1" for p in near)
        sev = any(p["flag_severity"] == "1" for p in near)

        ko = stage_of.get(eid, "") != "Group Stage"
        b = bucket[("ARG" if team == "Argentina" else "OTH", ko)]
        b[0] += 1
        b[1] += int(cov)

        s = stats[team]
        s["fouls"] += 1
        s["cov"] += int(cov)
        s["sev"] += int(sev)
        if not carded:
            s["unc"] += 1
            s["unc_cov"] += int(cov)

    ranked = sorted(
        (
            (t, v["fouls"], v["cov"], v["cov"] / v["fouls"], v["unc"],
             v["unc_cov"] / v["unc"] if v["unc"] else 0.0, v["sev"])
            for t, v in stats.items()
            if v["fouls"] >= MIN_FOULS
        ),
        key=lambda x: -x[3],
    )

    tot_f = sum(v["fouls"] for v in stats.values())
    tot_c = sum(v["cov"] for v in stats.values())

    def pct(x: float) -> str:
        return f"{100 * x:.1f}%"

    md = [
        "# Journalist coverage of fouls, by team",
        "",
        f"Sky live blogs for {len(covered_events)} matches joined to "
        f"{tot_f:,} called fouls within ±{WINDOW:g}'. "
        f"Overall coverage rate: **{pct(tot_c / tot_f)}** "
        f"({tot_c:,} fouls drew foul language in a nearby post).",
        "",
        f"Teams with ≥{MIN_FOULS} called fouls, ranked by share of their fouls "
        "that a journalist wrote about:",
        "",
        "| Rank | Team | Fouls | Covered | Rate | Uncarded rate | Severity |",
        "|---:|---|---:|---:|---:|---:|---:|",
    ]
    for i, (t, f_, c_, rate, unc, unc_rate, sev) in enumerate(ranked, 1):
        mark = " **<-**" if t in ("Argentina", "Spain") else ""
        md.append(
            f"| {i} | {t}{mark} | {f_} | {c_} | {pct(rate)} "
            f"| {pct(unc_rate)} | {sev} |"
        )

    pos = {t: i for i, (t, *_) in enumerate(ranked, 1)}
    md += ["", "## Where Argentina sits", ""]
    for t in ("Argentina", "Spain"):
        if t in pos:
            row = next(r for r in ranked if r[0] == t)
            md.append(
                f"- **{t}**: rank {pos[t]} of {len(ranked)}, "
                f"{pct(row[3])} of its fouls covered "
                f"({pct(row[5])} of its uncarded fouls)."
            )

    # --- tests, split by stage -------------------------------------------
    def two_prop(k1, n1, k2, n2) -> tuple[float, float, float, float]:
        p1, p2 = k1 / n1, k2 / n2
        p = (k1 + k2) / (n1 + n2)
        se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
        sed = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
        d = p1 - p2
        return d, d - 1.96 * sed, d + 1.96 * sed, (d / se if se else 0.0)

    md += [
        "",
        "## Is Argentina covered more than everyone else?",
        "",
        "Deep runs draw more words per foul, so the comparison is split by stage.",
        "",
        "| Comparison | Argentina | Others | Difference | 95% CI | z |",
        "|---|---:|---:|---:|---|---:|",
    ]
    for label, want_ko in (("Group stage", False), ("Knockouts", True)):
        a = [v for (t, ko), v in bucket.items() if t == "ARG" and ko == want_ko]
        b = [v for (t, ko), v in bucket.items() if t == "OTH" and ko == want_ko]
        if not a or not b:
            continue
        (n1, k1), (n2, k2) = a[0], b[0]
        d, lo, hi, z = two_prop(k1, n1, k2, n2)
        md.append(
            f"| {label} | {pct(k1 / n1)} (n={n1}) | {pct(k2 / n2)} (n={n2}) "
            f"| {100 * d:+.1f}pp | [{100 * lo:+.1f}, {100 * hi:+.1f}] | {z:.2f} |"
        )

    md += [
        "",
        "## Caveats",
        "",
        "- One outlet, one newsroom's habits. This is Sky, not \"the press\".",
        "- The stage split was chosen after seeing the pooled result; treat the",
        "  two rows as one finding needing replication, not two independent tests.",
        "- Coverage also tracks how eventful a match was, which is uncontrolled.",
        "- Seven matches have live blogs whose writer never mentions a foul at",
        "  all; those contribute zeros that are real, not missing data.",
        "",
    ]
    if skipped:
        md += [f"{skipped:,} fouls skipped: no Sky blog harvested for that match.", ""]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "coverage_bias.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
