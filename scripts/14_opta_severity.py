#!/usr/bin/env python3
"""Does the official Opta feed use harsher language for some teams than others?

The feed is the one severity signal written to a single convention for all 48
teams, so it is the only cross-team comparison available before journalist
coverage is scraped tournament-wide.

First question is whether it is an instrument at all: if the feed's severity
vocabulary only ever appears alongside a card, it measures the referee's
decision rather than the action, and cannot be used to detect uncarded
severity. That check runs before any ranking.
"""

from __future__ import annotations

import csv
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANA = ROOT / "data" / "analysis"
OUT = ROOT / "output"

TEAM = re.compile(r"\(([^)]+)\)")


def team_of(text: str) -> str | None:
    """Opta phrasing: 'Foul by Player (Team).' — first parenthetical is the actor."""
    m = TEAM.search(text or "")
    return m.group(1).strip() if m else None


def main() -> None:
    with (ANA / "hf_narration_tournament.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    sev = [r for r in rows if r["flag_severity"] == "1"]
    sev_carded = [r for r in sev if r["flag_card"] == "1"]
    sev_clean = [r for r in sev if r["flag_card"] != "1"]

    md = ["# Severity language in the Opta feed (all 104 matches)", ""]
    md += [
        f"- narration lines: **{len(rows):,}**",
        f"- foul-flagged: **{sum(r['flag_foul'] == '1' for r in rows):,}**",
        f"- severity-flagged: **{len(sev)}**",
        f"- severity **and** card: **{len(sev_carded)}** "
        f"({100 * len(sev_carded) / len(sev):.0f}% of severity lines)",
        f"- severity **without** card: **{len(sev_clean)}**",
        "",
    ]

    if len(sev_clean) < 30:
        md += [
            "## Verdict: not an instrument",
            "",
            "Almost all severity vocabulary in the feed co-occurs with a card — it is",
            "reporting the referee's decision, not describing the action. Only",
            f"**{len(sev_clean)}** lines across the whole tournament use severity",
            "language on an uncarded event, which is far too few to compare 48 teams.",
            "",
            "So the feed cannot detect uncarded severity, and no team ranking is",
            "produced here. The severity signal has to come from journalist prose or",
            "from L3 video; there is no free substitute.",
            "",
        ]
        if sev_clean:
            md += ["Every uncarded severity line, for inspection:", ""]
            for r in sorted(sev_clean, key=lambda r: (r["date"], r["seq"])):
                md.append(
                    f"- `{r['match']}` {r['minute_raw']} — {r['text'][:120]}"
                )
            md.append("")
    else:
        by_team_f: dict[str, int] = defaultdict(int)
        by_team_s: dict[str, int] = defaultdict(int)
        for r in rows:
            t = team_of(r["text"])
            if not t:
                continue
            if r["flag_foul"] == "1":
                by_team_f[t] += 1
            if r["flag_severity"] == "1" and r["flag_card"] != "1":
                by_team_s[t] += 1
        ranked = sorted(
            ((t, by_team_f[t], by_team_s[t], by_team_s[t] / by_team_f[t])
             for t in by_team_f if by_team_f[t] >= 30),
            key=lambda x: -x[3],
        )
        md += [
            "## Uncarded severity language per foul-flagged line",
            "",
            "| Team | Foul lines | Severity (uncarded) | Rate |",
            "|---|---:|---:|---:|",
        ]
        for t, f_, s_, rt in ranked:
            mark = " **<-**" if t in ("Argentina", "Spain") else ""
            md.append(f"| {t}{mark} | {f_} | {s_} | {100 * rt:.1f}% |")
        md.append("")

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "opta_severity.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
