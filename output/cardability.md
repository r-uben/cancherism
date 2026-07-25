# Expected cards from foul context

Cards per foul treats every foul as equally cardable. This does not: for
each team, a logistic model of P(card | context) is fitted on *every other
team's* fouls and used to predict that team's own. Context is minute,
period, the player's nth foul of the match (persistent infringement), the
team's running foul count, and pitch position.

O/E below 1 means fewer cards than the same fouls drew for everyone else.

| Team | Fouls | Observed | Expected | O/E | z |
|---|---:|---:|---:|---:|---:|
| Czechia | 36 | 2 | 6.2 | 0.32 | -1.86 |
| Norway | 57 | 4 | 9.3 | 0.43 | -1.92 |
| Senegal | 39 | 3 | 6.8 | 0.44 | -1.63 |
| France | 81 | 7 | 13.8 | 0.51 | -2.03 |
| Germany | 51 | 5 | 9.4 | 0.53 | -1.62 |
| Netherlands | 40 | 4 | 7.0 | 0.57 | -1.26 |
| Türkiye | 30 | 3 | 5.2 | 0.57 | -1.09 |
| Morocco | 71 | 8 | 12.6 | 0.64 | -1.44 |
| Japan | 51 | 6 | 9.4 | 0.64 | -1.23 |
| Austria | 44 | 5 | 7.7 | 0.65 | -1.07 |
| Spain **<-** | 98 | 12 | 17.6 | 0.68 | -1.51 |
| Switzerland | 85 | 12 | 16.4 | 0.73 | -1.24 |
| Haiti | 54 | 8 | 10.7 | 0.75 | -0.93 |
| England | 79 | 10 | 13.1 | 0.76 | -0.95 |
| Argentina **<-** | 111 | 17 | 21.2 | 0.80 | -1.03 |
| Australia | 52 | 9 | 9.7 | 0.93 | -0.26 |
| New Zealand | 31 | 5 | 5.3 | 0.94 | -0.14 |
| Panama | 46 | 8 | 8.2 | 0.97 | -0.09 |
| Colombia | 68 | 12 | 12.3 | 0.97 | -0.11 |
| Belgium | 73 | 13 | 13.3 | 0.98 | -0.09 |
| Jordan | 34 | 6 | 6.1 | 0.98 | -0.05 |
| Croatia | 45 | 8 | 8.0 | 1.01 | +0.02 |
| Mexico | 58 | 10 | 9.6 | 1.04 | +0.15 |
| Uzbekistan | 43 | 8 | 7.6 | 1.06 | +0.17 |
| Congo DR | 44 | 9 | 7.5 | 1.20 | +0.60 |
| Ecuador | 51 | 11 | 9.0 | 1.23 | +0.75 |
| South Africa | 40 | 8 | 6.5 | 1.24 | +0.66 |
| Ghana | 56 | 13 | 10.5 | 1.24 | +0.87 |
| Qatar | 36 | 8 | 6.4 | 1.25 | +0.71 |
| Sweden | 39 | 8 | 6.3 | 1.28 | +0.76 |
| Egypt **<-** | 59 | 14 | 10.8 | 1.29 | +1.08 |
| Canada | 71 | 16 | 12.2 | 1.32 | +1.22 |
| Brazil | 51 | 12 | 8.8 | 1.37 | +1.22 |
| United States | 53 | 12 | 8.7 | 1.39 | +1.25 |
| Bosnia-Herzegovina | 58 | 15 | 10.7 | 1.41 | +1.49 |
| Curaçao | 33 | 8 | 5.6 | 1.42 | +1.11 |
| Paraguay | 69 | 19 | 12.9 | 1.47 | +1.91 |
| Portugal | 42 | 10 | 6.7 | 1.50 | +1.41 |
| Iran | 33 | 9 | 5.8 | 1.54 | +1.45 |
| Uruguay | 31 | 8 | 5.1 | 1.57 | +1.43 |
| Scotland | 43 | 14 | 7.9 | 1.76 | +2.41 |

## Where the finalists sit

- **Argentina**: rank 15 of 41 from most lenient. 17 cards against 21.2 expected (O/E 0.80, z -1.03).
- **Spain**: rank 11 of 41 from most lenient. 12 cards against 17.6 expected (O/E 0.68, z -1.51).
- **Egypt**: rank 31 of 41 from most lenient. 14 cards against 10.8 expected (O/E 1.29, z +1.08).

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
