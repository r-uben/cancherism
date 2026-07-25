# Context-adjusted cards, per team-match

Expected cards from foul context (minute, period, the player's nth foul,
the team's running foul count, pitch position), fitted on every foul
outside the match in question. Negative z = fewer cards than comparable
fouls drew elsewhere.

195 team-matches with ≥6 fouls.

## How many outliers should there be anyway?

At the 5% level, chance alone predicts about **5** rows below
z = −1.96 and **5** above. Observed: **6** below and
**23** above.

Any individual suspicious match has to be read against that. Picking the
most extreme row out of two hundred and treating its z as a p-value is
the error this section exists to prevent.

### Most under-carded relative to context

| Date | Stage | Team | Referee | Fouls | Cards | Expected | z |
|---|---|---|---|---:|---:|---:|---:|
| 2026-07-19 | Final | Spain | Slavko Vincici | 21 | 0 | 4.9 | -2.60 |
| 2026-06-24 | Group Stage | Switzerland | Ramon Abatti Abel | 21 | 0 | 4.5 | -2.44 |
| 2026-06-14 | Group Stage | Germany | Jalal Jayed | 18 | 0 | 3.5 | -2.09 |
| 2026-06-14 | Group Stage | Australia | Jesús Valenzuela | 16 | 0 | 3.2 | -2.02 |
| 2026-06-12 | Group Stage | Czechia | Amin Omar | 17 | 0 | 3.2 | -2.02 |
| 2026-07-01 | Round of 32 | Belgium | Martínez, Héctor | 21 | 1 | 4.7 | -1.99 |
| 2026-06-21 | Group Stage | Japan | Istvan Kovacs | 16 | 0 | 3.0 | -1.94 |
| 2026-06-30 | Round of 32 | Netherlands | Wilton Pereira Sampaio | 15 | 0 | 2.9 | -1.94 |
| 2026-07-04 | Round of 16 | Paraguay | Ilgiz Tantashev | 15 | 0 | 2.9 | -1.91 |
| 2026-07-18 | 3rd-Place Match | France | Jesús Valenzuela | 14 | 0 | 2.6 | -1.78 |
| 2026-07-03 | Round of 32 | Australia | Gustavo Tejera | 13 | 0 | 2.5 | -1.77 |
| 2026-06-17 | Group Stage | Argentina **<-** | Szymon Marciniak | 13 | 0 | 2.4 | -1.75 |

### Most over-carded relative to context

| Date | Stage | Team | Referee | Fouls | Cards | Expected | z |
|---|---|---|---|---:|---:|---:|---:|
| 2026-06-13 | Group Stage | Paraguay | Danny Makkelie | 16 | 11 | 3.0 | +5.15 |
| 2026-06-21 | Group Stage | Curaçao | Ma Ning | 10 | 7 | 1.7 | +4.41 |
| 2026-06-27 | Group Stage | Congo DR | Felix Zwayer | 6 | 4 | 0.7 | +4.06 |
| 2026-06-11 | Group Stage | Mexico | Wilton Pereira Sampaio | 15 | 8 | 2.6 | +3.67 |
| 2026-07-04 | Round of 32 | Ghana | Clément Turpin | 10 | 6 | 1.7 | +3.61 |
| 2026-06-14 | Group Stage | Netherlands | Ismail Elfath | 7 | 4 | 1.2 | +2.81 |
| 2026-06-14 | Group Stage | Ivory Coast | Francois Letexier | 11 | 5 | 1.7 | +2.73 |
| 2026-06-11 | Group Stage | South Africa | Wilton Pereira Sampaio | 11 | 5 | 1.7 | +2.71 |

## Argentina's matches


| Date | Stage | Team | Referee | Fouls | Cards | Expected | z |
|---|---|---|---|---:|---:|---:|---:|
| 2026-06-17 | Group Stage | Argentina **<-** | Szymon Marciniak | 13 | 0 | 2.4 | -1.75 |
| 2026-06-22 | Group Stage | Argentina **<-** | Amin Omar | 12 | 2 | 2.3 | -0.19 |
| 2026-06-28 | Group Stage | Argentina **<-** | Istvan Kovacs | 7 | 0 | 1.1 | -1.12 |
| 2026-07-03 | Round of 32 | Argentina **<-** | Drew Fischer | 12 | 1 | 2.2 | -0.92 |
| 2026-07-07 | Round of 16 | Argentina **<-** | Francois Letexier | 13 | 0 | 2.1 | -1.58 |
| 2026-07-12 | Quarterfinals | Argentina **<-** | João Pinheiro | 14 | 2 | 2.8 | -0.56 |
| 2026-07-15 | Semifinals | Argentina **<-** | Ismail Elfath | 15 | 3 | 2.5 | +0.37 |
| 2026-07-19 | Final | Argentina **<-** | Slavko Vincici | 25 | 9 | 5.9 | +1.48 |

Across the eight, Argentina drew **17 cards against 21.3 expected** (O/E 0.80); mean z -0.53, around the 44th percentile of all team-matches.

## Limits

- Tactical and positional cardability only. Force, recklessness and
  intent are not in an event feed, so this cannot see a *recadito*.
- Expected cards come from how referees actually behaved, so z measures
  deviation from average treatment, not from the Laws.
- Cards link to fouls by same-team ±3′; a card with no nearby foul by
  that team is not attributed to one.
