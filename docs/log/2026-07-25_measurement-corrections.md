# Four corrections that inverted the project's conclusions

Date: 2026-07-25

One session. Started by widening the data from Argentina's 8 matches to the full
tournament; ended with the thesis unsupported. Recording the sequence because
each correction came from a specific objection, and the *order* matters — every
headline finding survived until the next control was applied.

## What the project claimed at the start of the day

Argentina were under-carded on the path to the final; F01 (Mac Allister on Olmo,
14′) and F02 (Tagliafico on Yamal) drew multi-country journalist agreement that
a card was warranted; the Egypt R16 was the sharpest notebook asymmetry. The
write-up was published to the personal site.

## Correction 1 — the comparison had no denominator

Called foul rates, card rates and referee behaviour were all measured on
Argentina's 8 matches with nothing to compare against. Widening to all 104
fixtures (steps 10–11) put Argentina at rank 26/48 on cards per foul — median —
and put **Spain** 2nd-most-lenient among deep-run teams. The final ran hard
against the thesis: 8 carded Argentine fouls to Spain's 0.

Also established here: BBC replaces its live blog with a match report at full
time. The archived BBC pages in this repo are reports, which is why 870 "BBC
narration" lines contained 15 foul mentions. That data is gone from the web and
absent from the Internet Archive.

## Correction 2 — coverage was compared across matches, not within

Step 18 found Argentina's fouls drew 15.8pp more journalist comment than other
teams' in the knockouts, and read the group-stage null as evidence against a
severity explanation.

**Objection (RFF):** opposition quality rises through a tournament, so a side may
genuinely foul harder in the knockouts. Control for who they played.

Comparing the two teams *inside* one match removes it — both share referee,
writer, stakes and each other's quality. Mantel-Haenszel OR = **0.93**;
Argentina's mean within-match coverage gap −5.2pp, 35th percentile of 168
team-matches. The salience reading of the multi-country consensus lost its
systematic support. See `output/within_match.md`.

## Correction 3 — cards per foul is a biased estimator

**Objection (RFF):** a team can commit 500 fouls deserving none. Favouritism is
cardable fouls going uncarded, so identify the cardable ones.

Correct, and it invalidated every card-rate number computed to that point.
Step 21 models P(card | context) — minute, period, player's nth foul, team's
running foul count, pitch position — fitted leave-one-team-out. Argentina O/E
0.94; Spain 0.55.

Limit that stands: force, recklessness and intent are not in an event feed. This
measures tactical and positional cardability only. The *recadito* half of the
cancherismo claim remains unmeasured by anything in this repo.

## Correction 4 — "expected cards" was not counting cards

**Objection (RFF):** 4.9 expected cards for 21 fouls is not plausible.

It wasn't. The modelled outcome was "a card was shown to this team within ±3′ of
this foul", which fires 418 times for 283 real cards, so summed probabilities
were inflated ~1.5×. Compounding it, the final ran to 120′ where the minute
feature sat outside its fitted range and extrapolated upward — 10 of Spain's 21
fouls were in that region.

Fixed by assigning each card to exactly one foul (`card.foul_id`, 261/283 link)
and capping the minute term with a separate extra-time indicator.

## Where it landed

- Argentina: 12 cards against 12.9 expected. O/E 0.93, mean z −0.24, 46th
  percentile of 195 team-matches.
- Across all 195 team-matches, **zero** fall below z = −1.96 against ~5 expected
  by chance. No under-carding outlier exists anywhere in the tournament.
- Spain remains the more leniently treated finalist on every measure, and is not
  significant either.
- Journalists did not write about Argentina's fouls more than their opponents'.
- Egypt R16, context-adjusted: Argentina 0 cards against 1.2 expected, z = −1.14.
  Egypt's own cards were exactly as predicted, so "Letexier was harsh on Egypt"
  was an artefact of the raw rate.

Werning's conclusion survives the day. His *test* still could not identify the
parameter — called fouls are a joint product of play and refereeing — and that
criticism stands. But the better-identified analysis reaches the same answer.

## Two errors of mine worth not repeating

1. I asserted that a group-stage null argued against a severity explanation.
   It doesn't, and RFF caught it. Coverage rising with round is equally
   consistent with genuinely harder fouling against better opposition.
2. I pushed the salience reading of the multi-country consensus hard for hours
   before testing it. When tested (correction 2) it did not hold. The F06
   observation — Spain's 21 fouls / 0 cards drawing 0/5 media hits — remains a
   valid criticism of the *coding rule*, but not evidence about attention.

## Open

- `output/writeup_cancherism.md` is uncommitted and still leans on the salience
  argument. It needs rewriting against this log, not against the morning's state.
- The published site post contradicts every measurement here.
- The article layer is empty; multi-country evidence still rests on 23 hand-coded
  claim rows.
- L3 video is the only instrument that can reach force and intent, and it should
  not be coded by the author alone (see `docs/reference/EXHAUSTIVENESS.md` on
  dual coding).
- Step 25 is coding 917 transcript posts with mistral-small:24b. A single weak
  coder is the same single-coder problem; a second model would give a reliability
  statistic.
