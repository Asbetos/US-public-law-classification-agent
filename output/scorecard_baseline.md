# Baseline scorecard — agent vs SME gold (vol-95)

Joined rows: 525 | gold Q1=yes: 7 | Section rows: 361

## Binary questions (positive class = yes)

| question | scope | n | gold+ | pred+ | TP | FP | FN | precision | recall | F1 | kappa |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Q1 participation | all | 525 | 7 | 27 | 3 | 24 | 4 | 0.111 | 0.429 | 0.176 | 0.159 |
| Q1 participation | Section-only | 361 | 7 | 25 | 3 | 22 | 4 | 0.120 | 0.429 | 0.188 | 0.162 |
| Q6 construction | all | 525 | 51 | 71 | 44 | 27 | 7 | 0.620 | 0.863 | 0.721 | 0.686 |
| Q6 construction | Section-only | 361 | 28 | 38 | 24 | 14 | 4 | 0.632 | 0.857 | 0.727 | 0.701 |
| Q7 report-to-congress | all | 525 | 23 | 47 | 23 | 24 | 0 | 0.489 | 1.000 | 0.657 | 0.636 |
| Q7 report-to-congress | Section-only | 361 | 22 | 37 | 22 | 15 | 0 | 0.595 | 1.000 | 0.746 | 0.725 |
| Q3 exec-agency (cond.) | gold-Q1=yes | 7 | 6 | 1 | 1 | 0 | 5 | 1.000 | 0.167 | 0.286 | -0.135 |
| Q2 prohibit (cond.) | gold-Q1=yes | 7 | 0 | 0 | 0 | 0 | 0 |   nan |   nan |   nan |   nan |

## Multi-label questions (scored on gold-Q1=yes subset)

| question | n | micro-P | micro-R | micro-F1 | mean-Jaccard | exact |
|---|--:|--:|--:|--:|--:|--:|
| Q4 from-whom (cond.) | 7 | 0.667 | 0.200 | 0.308 | 0.214 | 0.143 |
| Q5 mechanism (cond.) | 7 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |

Q1 disagreements: 28 (FP=24, FN=4) -> scorecard_baseline_Q1_errors.csv
