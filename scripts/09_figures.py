#!/usr/bin/env python3
"""Static figures for the cancherism write-up (dark site theme)."""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = ROOT / "data" / "analysis"
OUT = ROOT / "figures"

# Site-ish palette (minimal-coder dark)
BG = "#0f1419"
PANEL = "#1a222d"
TEXT = "#e6edf3"
MUTED = "#8b9bb0"
ACCENT = "#6aa7ff"
ARG = "#6aa7ff"
OPP = "#e0a458"
CARD = "#f0c14a"
NOCARD = "#4a5568"
F01 = "#ff6b6b"
F02 = "#c084fc"
GRID = "#2a3544"


def _style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": BG,
            "axes.facecolor": PANEL,
            "axes.edgecolor": GRID,
            "axes.labelcolor": TEXT,
            "text.color": TEXT,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "axes.titlecolor": TEXT,
            "font.family": "sans-serif",
            "font.size": 11,
            "axes.titlesize": 13,
            "axes.labelsize": 11,
            "legend.fontsize": 9,
            "savefig.facecolor": BG,
            "savefig.edgecolor": BG,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )


def _read(name: str) -> list[dict]:
    with (ANALYSIS / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fig_path_card_rates() -> Path:
    """Cards per foul by match — path dependence."""
    rows = _read("hf_match_summary.csv")
    # Chronological order as in file
    labels = []
    arg_rates = []
    opp_rates = []
    arg_n = []
    opp_n = []
    for r in rows:
        short = r["match"].replace("ARG-", "").replace("-ARG", "").replace(" GS", "").replace(" R32", " R32").replace(" R16", " R16").replace(" QF", " QF").replace(" SF", " SF").replace(" Final", " Final")
        # cleaner short labels
        m = r["match"]
        if "ALG" in m:
            short = "ALG\nGS"
        elif "AUT" in m:
            short = "AUT\nGS"
        elif "JOR" in m:
            short = "JOR\nGS"
        elif "CPV" in m:
            short = "CPV\nR32"
        elif "EGY" in m:
            short = "EGY\nR16"
        elif "SUI" in m:
            short = "SUI\nQF"
        elif "ENG" in m:
            short = "ENG\nSF"
        elif "ESP" in m or "Final" in m:
            short = "ESP\nFinal"
        labels.append(short)
        arg_rates.append(float(r["arg_card_rate"]) * 100)
        opp_rates.append(float(r["opp_card_rate"]) * 100)
        arg_n.append(int(r["arg_fouls"]))
        opp_n.append(int(r["opp_fouls"]))

    x = np.arange(len(labels))
    w = 0.38

    fig, ax = plt.subplots(figsize=(10.5, 5.2), dpi=160)
    bars_a = ax.bar(x - w / 2, arg_rates, w, color=ARG, label="Argentina", zorder=3)
    bars_o = ax.bar(x + w / 2, opp_rates, w, color=OPP, label="Opponent", zorder=3)

    ax.set_ylabel("Cards per called foul (%)")
    ax.set_title("Path dependence: card rate on called fouls (ARG WC2026 path)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0, max(max(arg_rates), max(opp_rates), 5) * 1.25)
    ax.axhline(0, color=GRID, lw=0.8)
    ax.yaxis.grid(True, color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper left")

    # Annotate soft stretch
    ax.annotate(
        "soft notebook\n(JOR · EGY)",
        xy=(2, arg_rates[2]),
        xytext=(2.2, max(arg_rates) * 0.55),
        color=MUTED,
        fontsize=9,
        ha="center",
        arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.9),
    )
    ax.annotate(
        "once cards start\n(ESP 0 cards)",
        xy=(7, arg_rates[7]),
        xytext=(5.6, arg_rates[7] * 0.72),
        color=MUTED,
        fontsize=9,
        ha="center",
        arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.9),
    )

    # Foul counts as small numbers above each bar
    ymax = max(max(arg_rates), max(opp_rates), 5) * 1.25
    for i, (a, o, ar, orr) in enumerate(zip(arg_n, opp_n, arg_rates, opp_rates)):
        ax.text(
            i - w / 2,
            (ar if ar > 0 else 0) + ymax * 0.02,
            str(a),
            ha="center",
            va="bottom",
            color=MUTED,
            fontsize=7,
        )
        ax.text(
            i + w / 2,
            (orr if orr > 0 else 0) + ymax * 0.02,
            str(o),
            ha="center",
            va="bottom",
            color=MUTED,
            fontsize=7,
        )

    ax.text(
        0.0,
        -0.16,
        "Numbers on bars = called fouls (ARG left, opponent right). Source: Opta/ESPN · n=217 · cancherism",
        transform=ax.transAxes,
        ha="left",
        va="top",
        color=MUTED,
        fontsize=8,
    )

    fig.tight_layout()
    out = OUT / "01_path_card_rates.png"
    fig.savefig(out, bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)
    return out


def fig_final_minute_strip() -> Path:
    """Final: ARG fouls on a minute axis, F01/F02 marked."""
    fouls = [r for r in _read("hf_fouls.csv") if r["event_id"] == "760517"]
    cards = [r for r in _read("hf_cards.csv") if r["event_id"] == "760517"]

    def minute(r: dict) -> float:
        try:
            return float(r["minute_num"])
        except (TypeError, ValueError):
            return float("nan")

    arg = [r for r in fouls if r["is_argentina"] == "1"]
    opp = [r for r in fouls if r["is_argentina"] != "1"]

    fig, axes = plt.subplots(
        3,
        1,
        figsize=(11, 5.8),
        dpi=160,
        sharex=True,
        gridspec_kw={"height_ratios": [1.1, 1.1, 0.55], "hspace": 0.18},
    )

    def strip(ax, rows, title, y_label_team):
        ax.set_facecolor(PANEL)
        ax.set_ylim(-0.6, 0.6)
        ax.set_yticks([])
        ax.axhline(0, color=GRID, lw=1, zorder=1)
        ax.set_ylabel(y_label_team, rotation=0, ha="right", va="center", labelpad=28, color=TEXT, fontsize=10)
        for r in rows:
            m = minute(r)
            if np.isnan(m):
                continue
            carded = r.get("carded") == "1"
            color = CARD if carded else NOCARD
            size = 90 if carded else 55
            marker = "D" if carded else "o"
            ax.scatter(m, 0, s=size, c=color, marker=marker, zorder=3, edgecolors=BG, linewidths=0.6)
            # label F01 / F02
            panel = ""
            # from known foul ids / minutes
            if r.get("foul_player") == "Alexis Mac Allister" and abs(m - 14) < 1.5 and not carded:
                panel = "F01"
            if r.get("foul_player") == "Nicolás Tagliafico" and m in (18.0, 29.0, 36.0) and not carded:
                panel = "F02"
            # also check coverage file via panel - load once outside? use minutes
            if panel == "F01":
                ax.annotate(
                    "F01 Mac Allister",
                    xy=(m, 0),
                    xytext=(m, 0.42),
                    ha="center",
                    color=F01,
                    fontsize=9,
                    fontweight="bold",
                    arrowprops=dict(arrowstyle="-", color=F01, lw=1),
                )
            elif panel == "F02" and abs(m - 29) < 0.5:
                ax.annotate(
                    "F02 pattern (29′)",
                    xy=(m, 0),
                    xytext=(m + 8, 0.42),
                    ha="center",
                    color=F02,
                    fontsize=9,
                    fontweight="bold",
                    arrowprops=dict(arrowstyle="-", color=F02, lw=1),
                )
            elif panel == "F02":
                ax.scatter(m, 0, s=70, facecolors="none", edgecolors=F02, linewidths=1.5, zorder=4)

        ax.set_title(title, loc="left", fontsize=11, pad=6)

    strip(axes[0], arg, "Final (ESP–ARG) — called fouls by minute", "ARG")
    strip(axes[1], opp, "", "ESP")

    # Card events row
    axc = axes[2]
    axc.set_facecolor(PANEL)
    axc.set_ylim(-0.5, 0.5)
    axc.set_yticks([])
    axc.axhline(0, color=GRID, lw=1)
    axc.set_ylabel("Cards", rotation=0, ha="right", va="center", labelpad=28, color=TEXT, fontsize=10)
    # Stagger card labels to reduce overlap
    card_sorted = sorted(cards, key=minute)
    for i, r in enumerate(card_sorted):
        m = minute(r)
        if np.isnan(m):
            continue
        is_arg = r.get("is_argentina") == "1"
        axc.scatter(
            m,
            0,
            s=110,
            marker="s",
            c=CARD if is_arg else OPP,
            edgecolors=BG,
            linewidths=0.6,
            zorder=3,
        )
        # last name only
        who = (r.get("player") or "").split()[-1][:10]
        y_off = 0.32 if (i % 2 == 0) else -0.35
        axc.text(m, y_off, who, ha="center", va="bottom" if y_off > 0 else "top", fontsize=7, color=MUTED)

    for ax in axes:
        ax.set_xlim(-2, 100)
        ax.axvline(45, color=GRID, ls="--", lw=0.8, zorder=0)
        ax.spines["left"].set_visible(False)
        ax.spines["bottom"].set_color(GRID)

    axes[-1].set_xlabel("Match minute")
    axes[-1].set_xticks([0, 15, 30, 45, 60, 75, 90])

    # legend
    handles = [
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=NOCARD, markersize=8, label="Foul, no card"),
        plt.Line2D([0], [0], marker="D", color="w", markerfacecolor=CARD, markersize=8, label="Foul + card"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="none", markeredgecolor=F02, markersize=8, label="F02 pattern foul"),
        mpatches.Patch(facecolor=CARD, edgecolor=BG, label="ARG card"),
        mpatches.Patch(facecolor=OPP, edgecolor=BG, label="ESP card"),
    ]
    axes[0].legend(handles=handles, loc="upper right", frameon=False, ncol=3, fontsize=8)

    fig.suptitle("Final minute strip: called fouls and cards", color=TEXT, fontsize=13, y=0.995)
    fig.text(
        0.5,
        0.005,
        "F01/F02 = multi-country under-carding panels · diamonds = carded foul · Spain: 21 fouls, 0 cards · cancherism",
        ha="center",
        va="bottom",
        color=MUTED,
        fontsize=8,
    )

    fig.subplots_adjust(left=0.1, right=0.98, top=0.90, bottom=0.10, hspace=0.22)
    out = OUT / "02_final_minute_strip.png"
    fig.savefig(out, bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)
    return out


def fig_coverage_matrix() -> Path:
    """Honest scope: match × analysis depth."""
    inv = {r["event_id"]: r for r in _read("hf_narration_inventory.csv")}
    matches = _read("hf_match_summary.csv")

    # layers as columns
    layers = [
        "Opta fouls",
        "Opta stream",
        "BBC live",
        "Guardian",
        "ES live",
        "AR live",
        "Multi-country\npanel",
        "L3 video",
    ]
    # depth values 0 empty, 1 partial, 2 full
    data = []
    ylabels = []
    annot = []
    for r in matches:
        eid = r["event_id"]
        inv_r = inv.get(eid, {})
        m = r["match"]
        if "ALG" in m:
            lab = "ALG GS"
        elif "AUT" in m:
            lab = "AUT GS"
        elif "JOR" in m:
            lab = "JOR GS"
        elif "CPV" in m:
            lab = "CPV R32"
        elif "EGY" in m:
            lab = "EGY R16"
        elif "SUI" in m:
            lab = "SUI QF"
        elif "ENG" in m:
            lab = "ENG SF"
        else:
            lab = "ESP Final"
        ylabels.append(lab)

        opta_fouls = 2  # all matches
        opta_stream = 2 if int(inv_r.get("opta_lines") or 0) > 0 else 0
        bbc = 2 if inv_r.get("has_bbc") == "1" else 0
        guardian = 2 if inv_r.get("has_guardian") == "1" else 0
        es = 2 if int(inv_r.get("es_lines") or 0) > 0 else 0
        ar = 2 if int(inv_r.get("ar_lines") or 0) > 0 else 0
        # multi-country: EGY aggregate = 1, final F01/F02 = 2, else 0
        if eid == "760517":
            multi = 2
            multi_txt = "F01·F02"
        elif eid == "760509":
            multi = 1
            multi_txt = "E01 agg"
        else:
            multi = 0
            multi_txt = ""
        l3 = 0  # empty everywhere

        row = [opta_fouls, opta_stream, bbc, guardian, es, ar, multi, l3]
        data.append(row)
        n_fouls = int(r["arg_fouls"]) + int(r["opp_fouls"])
        annot.append(
            [
                str(n_fouls),
                str(inv_r.get("opta_lines") or ""),
                "✓" if bbc else "",
                "✓" if guardian else "",
                str(inv_r.get("es_lines") or "") if es else "",
                str(inv_r.get("ar_lines") or "") if ar else "",
                multi_txt,
                "",
            ]
        )

    mat = np.array(data, dtype=float)
    # colors: 0 dark, 1 amber partial, 2 blue full
    cmap_colors = [NOCARD, OPP, ARG]
    from matplotlib.colors import ListedColormap

    cmap = ListedColormap(cmap_colors)

    fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=160)
    im = ax.imshow(mat, aspect="auto", cmap=cmap, vmin=0, vmax=2)

    ax.set_xticks(range(len(layers)))
    ax.set_xticklabels(layers, fontsize=9)
    ax.set_yticks(range(len(ylabels)))
    ax.set_yticklabels(ylabels)
    ax.set_title("Analysis depth by match (honest scope)")
    ax.tick_params(top=True, bottom=False, labeltop=True, labelbottom=False)

    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            txt = annot[i][j]
            if not txt:
                continue
            color = BG if mat[i, j] >= 1 else MUTED
            ax.text(j, i, txt, ha="center", va="center", color=color, fontsize=8, fontweight="medium")

    # legend
    handles = [
        mpatches.Patch(facecolor=NOCARD, edgecolor=GRID, label="Not done"),
        mpatches.Patch(facecolor=OPP, edgecolor=GRID, label="Partial / aggregate"),
        mpatches.Patch(facecolor=ARG, edgecolor=GRID, label="Done"),
    ]
    ax.legend(handles=handles, loc="lower right", frameon=False, bbox_to_anchor=(1.0, -0.12), ncol=3)

    fig.text(
        0.01,
        0.01,
        "L1 Opta is path-wide. Multi-country under-carding is final (F01/F02) + Egypt aggregate only. L3 video empty.",
        color=MUTED,
        fontsize=8,
    )

    fig.tight_layout(rect=[0, 0.06, 1, 1])
    out = OUT / "03_coverage_matrix.png"
    fig.savefig(out, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)
    return out


def main() -> None:
    _style()
    OUT.mkdir(parents=True, exist_ok=True)
    paths = [
        fig_path_card_rates(),
        fig_final_minute_strip(),
        fig_coverage_matrix(),
    ]
    for p in paths:
        print(p, p.stat().st_size)


if __name__ == "__main__":
    main()
