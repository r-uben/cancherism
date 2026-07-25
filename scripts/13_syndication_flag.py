#!/usr/bin/env python3
"""Flag journalist narration lines that are republished Opta feed text.

Liveblogs routinely carry the official event feed verbatim. Counting those lines
as independent country-family observation double-counts Opta under a masthead —
the same failure the codebook avoids for UK reprints, one level down.

Per line, exact-match the normalised text against the Opta narration for the
same match. Conservative by construction: only verbatim republication is
flagged, so the counts are a floor, not an estimate of total wire dependence.
"""

from __future__ import annotations

import csv
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANA = ROOT / "data" / "analysis"
OUT = ROOT / "output"


def norm(text: str) -> str:
    t = re.sub(r"\s+", " ", (text or "")).strip().casefold()
    return t.strip(" .,:;–—-")


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> None:
    media = read(ANA / "hf_narration_media.csv")

    opta_by_event: dict[str, set[str]] = defaultdict(set)
    for name in ("hf_narration_tournament.csv", "hf_narration_opta.csv"):
        p = ANA / name
        if p.exists():
            for r in read(p):
                n = norm(r["text"])
                if n:
                    opta_by_event[r["event_id"]].add(n)

    for r in media:
        n = norm(r["text"])
        r["is_syndicated"] = int(bool(n) and n in opta_by_event.get(r["event_id"], ()))

    if media:
        keys = [k for k in media[0] if k != "is_syndicated"] + ["is_syndicated"]
        with (ANA / "hf_narration_media_flagged.csv").open(
            "w", newline="", encoding="utf-8"
        ) as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            w.writerows(media)

    by_src: dict[tuple[str, str], list[int]] = defaultdict(list)
    for r in media:
        by_src[(r["source"], r["country_family"])].append(r["is_syndicated"])

    md = [
        "# Syndicated feed text in journalist narration",
        "",
        "Share of each outlet's minute-by-minute lines that are verbatim Opta",
        "feed text for the same match. Verbatim only — a floor on wire dependence.",
        "",
        "| Source | Family | Lines | Syndicated | Share |",
        "|---|---|---:|---:|---:|",
    ]
    for (src, fam), vals in sorted(by_src.items(), key=lambda kv: -sum(kv[1])):
        n, s = len(vals), sum(vals)
        md.append(f"| {src} | {fam} | {n} | {s} | {100 * s / n:.0f}% |")

    total = sum(r["is_syndicated"] for r in media)
    md += [
        "",
        f"**{total} of {len(media)} lines ({100 * total / len(media):.0f}%) are "
        "republished Opta text.**",
        "",
        "Any source at a high share is not an independent observer of the events",
        "it repeats; its country family should not count toward multi-country",
        "consensus on the strength of those lines. Independence has to come from",
        "the outlet's own prose.",
        "",
    ]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "syndication_report.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
