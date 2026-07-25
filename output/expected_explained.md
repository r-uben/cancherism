# How expected cards is computed

Unit of analysis is one called foul. Outcome: did *this* foul draw a
card, using the one-to-one card->foul link. Base rate across the
tournament: **11.0%** (261 of 2376 fouls).

For a foul, log-odds of a card = sum of coefficient x feature. Expected
cards for a team-match is the **sum of per-foul probabilities**, not a
rate times a count — so 21 fouls in an eventful late game expect more
than 21 fouls in a quiet first half.

## Spain, Final, 2026-07-19

Fitted on every foul outside this match:

| Feature | Coefficient |
|---|---:|
| intercept | -1.778 |
| minute/90 (capped) | +0.429 |
| extra time | +0.303 |
| second half | +0.161 |
| player's nth foul /5 | -0.618 |
| team's nth foul /20 | +0.185 |
| x/100 (own goal -> opp goal) | +0.277 |
| |y-50|/50 (off centre) | -0.583 |
| (x/100)^2 | -1.364 |

Each of this side's fouls, and what the model gives it:

| Min | Player nth | Team nth | x | p(card) | Carded? |
|---:|---:|---:|---:|---:|:--:|
| 2 | 1 | 1 | 65 | 0.076 |  |
| 8 | 1 | 2 | 17 | 0.088 |  |
| 16 | 1 | 3 | 35 | 0.128 |  |
| 20 | 1 | 4 | 88 | 0.044 |  |
| 24 | 1 | 5 | 61 | 0.098 |  |
| 33 | 2 | 6 | 66 | 0.060 |  |
| 45 | 1 | 7 | 31 | 0.136 |  |
| 50 | 2 | 8 | 77 | 0.067 |  |
| 51 | 3 | 9 | 40 | 0.093 |  |
| 54 | 2 | 10 | 59 | 0.092 |  |
| 54 | 4 | 11 | 78 | 0.053 |  |
| 90 | 1 | 12 | 42 | 0.198 |  |
| 90 | 1 | 13 | 35 | 0.219 |  |
| 92 | 3 | 14 | 27 | 0.188 |  |
| 93 | 1 | 15 | 70 | 0.194 |  |
| 96 | 1 | 16 | 88 | 0.154 |  |
| 108 | 2 | 17 | 44 | 0.218 |  |
| 114 | 1 | 18 | 43 | 0.194 |  |
| 119 | 2 | 19 | 39 | 0.195 |  |
| 120 | 1 | 20 | 46 | 0.253 |  |
| 120 | 1 | 21 | 63 | 0.187 |  |

**Sum of probabilities = 2.94 expected cards** from 21 fouls (a flat base rate would give 2.31). Observed 0.

Variance = sum of p(1-p) = 2.44, so SD = 1.56 and z = (0 - 2.94) / 1.56 = **-1.88**.

## Argentina, Round of 16, 2026-07-07

Fitted on every foul outside this match:

| Feature | Coefficient |
|---|---:|
| intercept | -1.743 |
| minute/90 (capped) | +0.384 |
| extra time | +0.266 |
| second half | +0.160 |
| player's nth foul /5 | -0.659 |
| team's nth foul /20 | +0.262 |
| x/100 (own goal -> opp goal) | +0.293 |
| |y-50|/50 (off centre) | -0.633 |
| (x/100)^2 | -1.361 |

Each of this side's fouls, and what the model gives it:

| Min | Player nth | Team nth | x | p(card) | Carded? |
|---:|---:|---:|---:|---:|:--:|
| 5 | 1 | 1 | 60 | 0.070 |  |
| 7 | 1 | 2 | 78 | 0.048 |  |
| 11 | 2 | 3 | 58 | 0.079 |  |
| 13 | 1 | 4 | 39 | 0.133 |  |
| 21 | 1 | 5 | 60 | 0.070 |  |
| 23 | 1 | 6 | 41 | 0.103 |  |
| 45 | 1 | 7 | 56 | 0.104 |  |
| 45 | 2 | 8 | 61 | 0.088 |  |
| 46 | 2 | 9 | 56 | 0.098 |  |
| 48 | 3 | 10 | 97 | 0.065 |  |
| 48 | 2 | 11 | 60 | 0.097 |  |
| 87 | 1 | 12 | 64 | 0.111 |  |
| 90 | 2 | 13 | 72 | 0.112 |  |

**Sum of probabilities = 1.18 expected cards** from 13 fouls (a flat base rate would give 1.43). Observed 0.

Variance = sum of p(1-p) = 1.06, so SD = 1.03 and z = (0 - 1.18) / 1.03 = **-1.14**.

## Why the variance matters

Expected cards is a sum of coin flips with different biases, so its SD is
large relative to its mean at these counts. Three expected cards carries
an SD around 1.5 — seeing zero is roughly two SDs out, which sounds
striking until you remember 195 team-matches were examined.

The variance also assumes fouls are independent given context. Within a
match they are not quite: a referee runs one threshold all game. That
makes these z values slightly optimistic.
