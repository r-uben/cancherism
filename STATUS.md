# STATUS

Last updated: 2026-07-25

## Repo

- Local: `~/repos/other/cancherism`
- Remote: https://github.com/r-uben/cancherism
- Branch: `feat/full-tournament-panel` @ `134c1c4` (unpushed; `main` @ `f2510e8`)
- Public note: https://rubenfernandezfuertes.com/posts/2026/july/cancherism-fouls-cards-and-the-wrong-p-value.html
  — **published version is now superseded by the local write-up; site needs redeploy**

## Stage

**Thesis unsupported after four measurement corrections.** See
`docs/log/2026-07-25_measurement-corrections.md` for the full sequence.

Full tournament in a relational store (104 matches, 2,376 fouls, 283 cards,
referee per match). Sky live transcripts for 90 matches — the only outlet that
retains them; BBC's are gone from the web. Context-adjusted cards say Argentina
were officiated within normal bounds (O/E 0.93, 46th percentile of 195
team-matches) and no team-match anywhere is an under-carding outlier once
multiple comparisons are accounted for.

**The published site post contradicts every measurement in this repo.**


## Live drafts / artefacts

| Path | Role |
|------|------|
| `output/writeup_cancherism.md` | Locked public note (source markdown) |
| `figures/01_path_card_rates.png` | Path card-rate bars |
| `figures/02_final_minute_strip.png` | Final foul/card timeline |
| `figures/03_coverage_matrix.png` | Honest analysis-depth heatmap |
| `scripts/09_figures.py` | Rebuild figures |
| Site post | `website/posts/2026/july/cancherism-fouls-cards-and-the-wrong-p-value.html` |
| `output/multicountry_consensus_summary.md` | Country-family scorecard |
| `data/analysis/` | **Analysis-ready HF pack** |
| `data/analysis/DATA_DICTIONARY.md` | Schema + joins |
| `data/analysis/NARRATION_COVERAGE.md` | MbM inventory / gaps |
| `coding/SOURCE_PANEL.md` | Multi-country rules |
| `coding/L3_VIDEO_SHEET.md` | Video protocol (uncoded) |
| `coding/CODEBOOK.md` | Foul unit + claim classes |

### High-frequency tables (`data/analysis/`)

| File | Unit | Notes |
|------|------|-------|
| `hf_fouls.csv` | foul (~217) | Primary event stream |
| `hf_cards.csv` | card (~28) | |
| `hf_coverage_long.csv` | media hit | Multi-country panels + MbM |
| `hf_coverage_by_foul.csv` | foul × media | F01=6 families, F02 pattern=5 |
| `hf_narration_opta.csv` | Opta line (~996) | All 8 matches |
| `hf_narration_media.csv` | journalist line (~1.2k) | BBC×8 + Guardian×2 + ES/AR final |
| `hf_narration_long.csv` | stacked narration | |
| `hf_foul_narration_join.csv` | foul × nearby lines | 53/95 ARG uncarded have media nearby |
| `hf_minute_grid_path.csv` | match × minute | Full path |
| `hf_minute_grid_final.csv` | minute (final) | |

Rebuild:

```bash
uv run cancherism 07     # HF pack
uv run cancherism 08     # path minute narration
uv run cancherism 10     # full tournament panel (104 matches + referees)
uv run cancherism 11     # referee-adjusted discipline
```

## Headline scorecard (2026-07-25, context-adjusted)

Superseded twice today. These are the numbers after correction 4; the raw
cards-per-foul figures previously here were biased (see the log).

| Exhibit | Status | Note |
|---------|--------|------|
| **F01** Mac Allister 14′ | media consensus, contemporaneous | Sky live: "very fortunate not to get a card"; but ARG carded 6–0 in that match |
| **F02** Tagliafico–Yamal 1H | media consensus only | ARG took the only 1H card (41′) |
| **E01** Egypt R16 (Letexier) | **does not survive** | ARG 0 cards vs 1.2 expected, z −1.14; Egypt's own cards exactly as predicted |
| Argentina, tournament | **within normal bounds** | O/E 0.93, mean z −0.24, 46th pct of 195 team-matches |
| Spain, tournament | more leniently treated, n.s. | O/E 0.55, z −1.62 |
| Any under-carded outlier | **none exists** | 0 of 195 team-matches below z −1.96, vs ~5 expected by chance |
| Media singling-out ARG | **not found** | within-match MH odds ratio 0.93 |
| Collina | FIFA institutional | defends VAR/integrity; not independent |


## Recent decisions

- Unit of analysis = **foul** (`foul_id`), not match fouls/90.
- Multi-country scored by **country family**, not UK clone count; AR oppose counts as oppose.
- Collina coded as **FIFA defence**, not neutral audit.
- E01 stays **aggregate** (not 13 foul-level multi-source events).
- **Referee identity is now a covariate** — leave-one-out baselines per official
  (`output/referee_effects.md`). Argentina-specific leniency must clear the
  referee's own norm, not just the opponent's rate.
- **Cards per foul is a biased estimator** and is retired. Fouls are not equally
  cardable; the quantity is P(card | the foul warranted one). Use context-adjusted
  O/E (`output/cardability.md`, `output/match_cardability.md`).
- **Each card links to exactly one foul** (`card.foul_id`). The loose ±3′ rule
  flagged 418 fouls for 283 cards and inflated every expectation ~1.5×.
- **Comparisons are within-match** where possible: both sides share referee,
  writer, stakes and opponent quality.
- **Multiple comparisons are reported**, not just extremes. 195 team-matches
  produce ~5 rows past z −1.96 by chance; picking the most extreme and quoting
  its z is the error to avoid.
- **E01 demoted.** Egypt's cards were exactly as context predicted; the earlier
  "Letexier was harsh on Egypt" reading was a raw-rate artefact.
- Scripts now run via `uv run cancherism NN` (pyproject + `cancherism.cli`).
- **Publish path:** personal site post + news blurb + RSS (not a journal submission).

## Outstanding TODOs

1. **Redeploy site post** — live version carries superseded conclusions
2. Push `feat/full-tournament-panel`; merge to `main` when approved
3. L3 video on **E01** (Egypt), matched ARG/EGY fouls, rubric-blind — `l3_video_codes.csv`
4. Media baseline beyond ARG's path, so F01/F02 have a denominator
5. Referee effects with shrinkage / multi-tournament panel (≈2.5 matches per official is thin)
6. Archive the primary Werning post — §1 still attributes a conclusion from recollection only

## Next action

**Rewrite `output/writeup_cancherism.md` against
`docs/log/2026-07-25_measurement-corrections.md`.** The uncommitted revision in
the working tree is itself stale — it asserts the salience finding that
correction 2 overturned. Do not commit it as-is.

Then decide on the live site post, which still carries the original claims.
