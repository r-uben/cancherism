# Expected cards from foul context

Cards per foul treats every foul as equally cardable. This does not: for
each team, a logistic model of P(card | context) is fitted on *every other
team's* fouls and used to predict that team's own. Context is minute,
period, the player's nth foul of the match (persistent infringement), the
team's running foul count, and pitch position.

O/E below 1 means fewer cards than the same fouls drew for everyone else.

| Team | Fouls | Observed | Expected | O/E | z |
|---|---:|---:|---:|---:|---:|
| Czechia | 36 | 1 | 3.7 | 0.27 | -1.47 |
| Norway | 57 | 2 | 6.1 | 0.33 | -1.80 |
| Germany | 51 | 3 | 5.8 | 0.52 | -1.25 |
| Switzerland | 85 | 5 | 9.5 | 0.53 | -1.55 |
| Spain **<-** | 98 | 6 | 11.0 | 0.55 | -1.62 |
| Türkiye | 30 | 2 | 3.4 | 0.59 | -0.81 |
| Senegal | 39 | 3 | 4.9 | 0.61 | -0.92 |
| France | 81 | 6 | 9.1 | 0.66 | -1.09 |
| Netherlands | 40 | 3 | 4.5 | 0.66 | -0.77 |
| Mexico | 58 | 4 | 6.0 | 0.67 | -0.86 |
| Croatia | 45 | 4 | 5.5 | 0.72 | -0.70 |
| Japan | 51 | 4 | 5.4 | 0.74 | -0.66 |
| Australia | 52 | 5 | 6.2 | 0.81 | -0.52 |
| Austria | 44 | 4 | 4.9 | 0.82 | -0.44 |
| England | 79 | 7 | 8.5 | 0.82 | -0.55 |
| Haiti | 54 | 5 | 5.8 | 0.87 | -0.33 |
| Belgium | 73 | 7 | 8.0 | 0.87 | -0.39 |
| Uzbekistan | 43 | 4 | 4.5 | 0.90 | -0.23 |
| Morocco | 71 | 7 | 7.7 | 0.91 | -0.25 |
| Ghana | 56 | 6 | 6.5 | 0.92 | -0.23 |
| Argentina **<-** | 111 | 12 | 12.8 | 0.94 | -0.24 |
| Jordan | 34 | 4 | 4.2 | 0.95 | -0.11 |
| Colombia | 68 | 7 | 7.3 | 0.95 | -0.14 |
| Panama | 46 | 5 | 4.8 | 1.03 | +0.08 |
| Scotland | 43 | 5 | 4.8 | 1.04 | +0.09 |
| New Zealand | 31 | 4 | 3.5 | 1.13 | +0.26 |
| Paraguay | 69 | 10 | 8.5 | 1.18 | +0.57 |
| Sweden | 39 | 5 | 4.1 | 1.22 | +0.46 |
| Bosnia-Herzegovina | 58 | 8 | 6.4 | 1.25 | +0.68 |
| Congo DR | 44 | 6 | 4.7 | 1.27 | +0.64 |
| Egypt **<-** | 59 | 10 | 7.2 | 1.39 | +1.13 |
| South Africa | 40 | 6 | 4.2 | 1.43 | +0.93 |
| Brazil | 51 | 8 | 5.6 | 1.43 | +1.09 |
| Ecuador | 51 | 8 | 5.4 | 1.48 | +1.19 |
| Qatar | 36 | 6 | 4.1 | 1.48 | +1.03 |
| United States | 53 | 8 | 5.2 | 1.53 | +1.28 |
| Iran | 33 | 6 | 3.8 | 1.56 | +1.18 |
| Curaçao | 33 | 6 | 3.8 | 1.56 | +1.18 |
| Portugal | 42 | 7 | 4.4 | 1.61 | +1.35 |
| Canada | 71 | 11 | 6.8 | 1.63 | +1.72 |
| Uruguay | 31 | 6 | 3.3 | 1.80 | +1.56 |

## Where the finalists sit

- **Argentina**: rank 21 of 41 from most lenient. 12 cards against 12.8 expected (O/E 0.94, z -0.24).
- **Spain**: rank 5 of 41 from most lenient. 6 cards against 11.0 expected (O/E 0.55, z -1.62).
- **Egypt**: rank 31 of 41 from most lenient. 10 cards against 7.2 expected (O/E 1.39, z +1.13).

## What this can and cannot see

Observable cardability only. Persistent infringement is a count, stopping
play in a dangerous area has a positional signature, and late-game
accumulation is in the clock. Force, recklessness and intent are not in an
event feed — a stamp and a shirt-pull look identical here.

That matters for this project specifically: the *recadito* and intensity
part of the cancherismo claim is exactly the part this model is blind to.
It can test whether a team's tactical fouling was under-punished; it
cannot test whether their fouls were nastier. Only L3 video can.

The model is also trained on referee behaviour, so O/E measures deviation
from how referees actually treated comparable fouls — not from how the
Laws say they should have.
