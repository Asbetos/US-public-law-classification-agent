# Baseline scorecard — agent vs SME gold (vol-95)

Joined rows: 600 | gold Q1=yes: 14 | Section rows: 407

## Binary questions (positive class = yes)

| question | scope | n | gold+ | pred+ | TP | FP | FN | precision | recall | F1 | kappa |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Q1 participation | all | 600 | 14 | 17 | 7 | 10 | 7 | 0.412 | 0.500 | 0.452 | 0.437 |
| Q1 participation | Section-only | 407 | 14 | 16 | 7 | 9 | 7 | 0.438 | 0.500 | 0.467 | 0.446 |
| Q6 construction | all | 600 | 60 | 65 | 50 | 15 | 10 | 0.769 | 0.833 | 0.800 | 0.777 |
| Q6 construction | Section-only | 407 | 32 | 37 | 27 | 10 | 5 | 0.730 | 0.844 | 0.783 | 0.763 |
| Q3 exec-agency (cond.) | gold-Q1=yes | 14 | 12 | 5 | 5 | 0 | 7 | 1.000 | 0.417 | 0.588 | -0.016 |
| Q2 prohibit (cond.) | gold-Q1=yes | 14 | 0 | 0 | 0 | 0 | 0 |   nan |   nan |   nan |   nan |

## Multi-label questions (scored on gold-Q1=yes subset)

| question | n | micro-P | micro-R | micro-F1 | mean-Jaccard | exact |
|---|--:|--:|--:|--:|--:|--:|
| Q4 from-whom (cond.) | 14 | 0.538 | 0.333 | 0.412 | 0.190 | 0.071 |
| Q5 mechanism (cond.) | 14 | 0.062 | 0.059 | 0.061 | 0.036 | 0.000 |

Q1 disagreements: 17 (FP=10, FN=7) -> scorecard_improved_Q1_errors.csv
