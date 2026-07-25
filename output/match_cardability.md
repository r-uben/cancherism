# Context-adjusted cards, per team-match

Expected cards from foul context (minute, period, the player's nth foul,
the team's running foul count, pitch position), fitted on every foul
outside the match in question. Negative z = fewer cards than comparable
fouls drew elsewhere.

195 team-matches with ≥6 fouls.

## How many outliers should there be anyway?

At the 5% level, chance alone predicts about **5** rows below
z = −1.96 and **5** above. Observed: **0** below and
**12** above.

Any individual suspicious match has to be read against that. Picking the
most extreme row out of two hundred and treating its z as a p-value is
the error this section exists to prevent.

### Most under-carded relative to context

| Date | Stage | Team | Referee | Fouls | Cards | Expected | z |
|---|---|---|---|---:|---:|---:|---:|
| 2026-07-19 | Final | Spain | Slavko Vincici | 21 | 0 | 2.9 | -1.88 |
| 2026-06-24 | Group Stage | Switzerland | Ramon Abatti Abel | 21 | 0 | 2.2 | -1.58 |
| 2026-06-14 | Group Stage | Australia | Jesús Valenzuela | 16 | 0 | 2.0 | -1.52 |
| 2026-07-04 | Round of 16 | Paraguay | Ilgiz Tantashev | 15 | 0 | 2.0 | -1.51 |
| 2026-06-12 | Group Stage | Czechia | Amin Omar | 17 | 0 | 1.9 | -1.46 |
| 2026-07-03 | Round of 32 | Australia | Gustavo Tejera | 13 | 0 | 1.7 | -1.45 |
| 2026-06-14 | Group Stage | Germany | Jalal Jayed | 18 | 0 | 1.8 | -1.43 |
| 2026-06-21 | Group Stage | Japan | Istvan Kovacs | 16 | 0 | 1.8 | -1.42 |
| 2026-06-27 | Group Stage | Colombia | Alireza Faghani | 12 | 0 | 1.7 | -1.41 |
| 2026-07-18 | 3rd-Place Match | France | Jesús Valenzuela | 14 | 0 | 1.7 | -1.40 |
| 2026-06-30 | Round of 32 | Netherlands | Wilton Pereira Sampaio | 15 | 0 | 1.7 | -1.40 |
| 2026-06-17 | Group Stage | Argentina **<-** | Szymon Marciniak | 13 | 0 | 1.6 | -1.35 |

### Most over-carded relative to context

| Date | Stage | Team | Referee | Fouls | Cards | Expected | z |
|---|---|---|---|---:|---:|---:|---:|
| 2026-06-27 | Group Stage | Congo DR | Felix Zwayer | 6 | 3 | 0.5 | +3.95 |
| 2026-06-21 | Group Stage | Curaçao | Ma Ning | 10 | 5 | 1.2 | +3.69 |
| 2026-06-11 | Group Stage | South Africa | Wilton Pereira Sampaio | 11 | 4 | 1.1 | +2.84 |
| 2026-06-13 | Group Stage | Paraguay | Danny Makkelie | 16 | 5 | 1.9 | +2.44 |
| 2026-06-14 | Group Stage | Netherlands | Ismail Elfath | 7 | 3 | 0.9 | +2.35 |
| 2026-06-14 | Group Stage | Ivory Coast | Francois Letexier | 11 | 3 | 0.9 | +2.34 |
| 2026-06-27 | Group Stage | Egypt | Szymon Marciniak | 10 | 3 | 1.0 | +2.19 |
| 2026-06-17 | Group Stage | Portugal | Abdulrahman Al-Jassim | 9 | 3 | 1.0 | +2.17 |

## Argentina's matches


| Date | Stage | Team | Referee | Fouls | Cards | Expected | z |
|---|---|---|---|---:|---:|---:|---:|
| 2026-06-17 | Group Stage | Argentina **<-** | Szymon Marciniak | 13 | 0 | 1.6 | -1.35 |
| 2026-06-22 | Group Stage | Argentina **<-** | Amin Omar | 12 | 1 | 1.5 | -0.47 |
| 2026-06-28 | Group Stage | Argentina **<-** | Istvan Kovacs | 7 | 0 | 0.7 | -0.86 |
| 2026-07-03 | Round of 32 | Argentina **<-** | Drew Fischer | 12 | 1 | 1.6 | -0.55 |
| 2026-07-07 | Round of 16 | Argentina **<-** | Francois Letexier | 13 | 0 | 1.2 | -1.14 |
| 2026-07-12 | Quarterfinals | Argentina **<-** | João Pinheiro | 14 | 2 | 1.7 | +0.21 |
| 2026-07-15 | Semifinals | Argentina **<-** | Ismail Elfath | 15 | 2 | 1.4 | +0.59 |
| 2026-07-19 | Final | Argentina **<-** | Slavko Vincici | 25 | 6 | 3.2 | +1.67 |

Across the eight, Argentina drew **12 cards against 12.9 expected** (O/E 0.93); mean z -0.24, around the 46th percentile of all team-matches.

## Limits

- Tactical and positional cardability only. Force, recklessness and
  intent are not in an event feed, so this cannot see a *recadito*.
- Expected cards come from how referees actually behaved, so z measures
  deviation from average treatment, not from the Laws.
- Cards link to fouls by same-team ±3′; a card with no nearby foul by
  that team is not attributed to one.
