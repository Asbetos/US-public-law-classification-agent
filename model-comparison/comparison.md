# Three-model comparison — zero-shot baseline

_Generated 2026-06-12. Models: opus (`claude-opus-4-8`), sonnet (`claude-sonnet-4-6`), haiku (`claude-haiku-4-5`)._

Scored against SME gold, matched on UniqueKey. Conditional questions (Q2/Q3/Q4/Q5) scored only on gold-Q1=yes rows.


## Vol 95

### Q1 — Participation (binary)

| Model | n | TP | FP | FN | TN | Precision | Recall | F1 | FNR | FPR | Specificity | Kappa | Accuracy |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| opus | 600 | 7 | 10 | 7 | 576 | 0.412 | 0.500 | 0.452 | 0.500 | 0.017 | 0.983 | 0.437 | 0.972 |
| sonnet | 600 | 6 | 7 | 8 | 579 | 0.462 | 0.429 | 0.444 | 0.571 | 0.012 | 0.988 | 0.432 | 0.975 |
| haiku | 600 | 5 | 8 | 9 | 578 | 0.385 | 0.357 | 0.370 | 0.643 | 0.014 | 0.986 | 0.356 | 0.972 |

### Q6 — Physical construction (binary)

| Model | n | TP | FP | FN | TN | Precision | Recall | F1 | FNR | FPR | Specificity | Kappa | Accuracy |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| opus | 600 | 50 | 15 | 10 | 525 | 0.769 | 0.833 | 0.800 | 0.167 | 0.028 | 0.972 | 0.777 | 0.958 |
| sonnet | 600 | 53 | 21 | 7 | 519 | 0.716 | 0.883 | 0.791 | 0.117 | 0.039 | 0.961 | 0.765 | 0.953 |
| haiku | 600 | 53 | 16 | 7 | 523 | 0.768 | 0.883 | 0.822 | 0.117 | 0.030 | 0.970 | 0.793 | 0.960 |

### Q3 — Before an executive agency (binary)

| Model | n | TP | FP | FN | TN | Precision | Recall | F1 | FNR | FPR | Specificity | Kappa | Accuracy |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| opus | 14 | 5 | 0 | 7 | 0 | 1.000 | 0.417 | 0.588 | 0.583 | — | — | -0.016 | 0.357 |
| sonnet | 14 | 5 | 0 | 7 | 0 | 1.000 | 0.417 | 0.588 | 0.583 | — | — | -0.016 | 0.357 |
| haiku | 14 | 4 | 0 | 8 | 0 | 1.000 | 0.333 | 0.500 | 0.667 | — | — | 0.054 | 0.286 |

### Q2 — Prohibits participation (binary)

| Model | n | TP | FP | FN | TN | Precision | Recall | F1 | FNR | FPR | Specificity | Kappa | Accuracy |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| opus | 14 | 0 | 0 | 0 | 14 | — | — | — | — | 0.000 | 1.000 | — | 1.000 |
| sonnet | 14 | 0 | 0 | 0 | 14 | — | — | — | — | 0.000 | 1.000 | — | 1.000 |
| haiku | 14 | 0 | 1 | 0 | 13 | 0.000 | — | 0.000 | — | 0.071 | 0.929 | 0.000 | 0.929 |

### Q4 — From whom (multi-label)

| Model | n | Micro-P | Micro-R | Micro-F1 | Mean Jaccard | Exact match |
|---|--:|--:|--:|--:|--:|--:|
| opus | 14 | 0.538 | 0.333 | 0.412 | 0.190 | 0.071 |
| sonnet | 14 | 0.500 | 0.333 | 0.400 | 0.179 | 0.071 |
| haiku | 14 | 0.600 | 0.286 | 0.387 | 0.162 | 0.071 |

### Q5 — Mechanism (multi-label)

| Model | n | Micro-P | Micro-R | Micro-F1 | Mean Jaccard | Exact match |
|---|--:|--:|--:|--:|--:|--:|
| opus | 14 | 0.062 | 0.059 | 0.061 | 0.036 | 0.000 |
| sonnet | 14 | 0.077 | 0.059 | 0.067 | 0.036 | 0.000 |
| haiku | 14 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |


## Vol 133

### Q1 — Participation (binary)

| Model | n | TP | FP | FN | TN | Precision | Recall | F1 | FNR | FPR | Specificity | Kappa | Accuracy |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| opus | 600 | 8 | 8 | 2 | 281 | 0.500 | 0.800 | 0.615 | 0.200 | 0.028 | 0.972 | 0.043 | 0.482 |
| sonnet | 600 | 9 | 8 | 1 | 281 | 0.529 | 0.900 | 0.667 | 0.100 | 0.028 | 0.972 | 0.053 | 0.483 |
| haiku | 600 | 7 | 8 | 3 | 281 | 0.467 | 0.700 | 0.560 | 0.300 | 0.028 | 0.972 | 0.036 | 0.480 |

### Q6 — Physical construction (binary)

| Model | n | TP | FP | FN | TN | Precision | Recall | F1 | FNR | FPR | Specificity | Kappa | Accuracy |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| opus | 600 | 24 | 6 | 6 | 263 | 0.800 | 0.800 | 0.800 | 0.200 | 0.022 | 0.978 | 0.117 | 0.478 |
| sonnet | 600 | 25 | 14 | 5 | 255 | 0.641 | 0.833 | 0.725 | 0.167 | 0.052 | 0.948 | 0.111 | 0.467 |
| haiku | 600 | 24 | 11 | 6 | 258 | 0.686 | 0.800 | 0.738 | 0.200 | 0.041 | 0.959 | 0.113 | 0.470 |

### Q3 — Before an executive agency (binary)

| Model | n | TP | FP | FN | TN | Precision | Recall | F1 | FNR | FPR | Specificity | Kappa | Accuracy |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| opus | 10 | 7 | 0 | 3 | 0 | 1.000 | 0.700 | 0.824 | 0.300 | — | — | 0.000 | 0.700 |
| sonnet | 10 | 8 | 0 | 2 | 0 | 1.000 | 0.800 | 0.889 | 0.200 | — | — | 0.000 | 0.800 |
| haiku | 10 | 6 | 0 | 4 | 0 | 1.000 | 0.600 | 0.750 | 0.400 | — | — | 0.000 | 0.600 |

### Q2 — Prohibits participation (binary)

| Model | n | TP | FP | FN | TN | Precision | Recall | F1 | FNR | FPR | Specificity | Kappa | Accuracy |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| opus | 10 | 0 | 0 | 0 | 10 | — | — | — | — | 0.000 | 1.000 | — | 1.000 |
| sonnet | 10 | 0 | 0 | 0 | 10 | — | — | — | — | 0.000 | 1.000 | — | 1.000 |
| haiku | 10 | 0 | 0 | 0 | 10 | — | — | — | — | 0.000 | 1.000 | — | 1.000 |

### Q4 — From whom (multi-label)

| Model | n | Micro-P | Micro-R | Micro-F1 | Mean Jaccard | Exact match |
|---|--:|--:|--:|--:|--:|--:|
| opus | 10 | 0.750 | 0.632 | 0.686 | 0.450 | 0.200 |
| sonnet | 10 | 0.583 | 0.737 | 0.651 | 0.417 | 0.300 |
| haiku | 10 | 0.722 | 0.684 | 0.703 | 0.448 | 0.300 |

### Q5 — Mechanism (multi-label)

| Model | n | Micro-P | Micro-R | Micro-F1 | Mean Jaccard | Exact match |
|---|--:|--:|--:|--:|--:|--:|
| opus | 10 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| sonnet | 10 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| haiku | 10 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |


## Pooled (1,200)

### Q1 — Participation (binary)

| Model | n | TP | FP | FN | TN | Precision | Recall | F1 | FNR | FPR | Specificity | Kappa | Accuracy |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| opus | 1200 | 15 | 18 | 9 | 857 | 0.455 | 0.625 | 0.526 | 0.375 | 0.021 | 0.979 | 0.085 | 0.727 |
| sonnet | 1200 | 15 | 15 | 9 | 860 | 0.500 | 0.625 | 0.556 | 0.375 | 0.017 | 0.983 | 0.095 | 0.729 |
| haiku | 1200 | 12 | 16 | 12 | 859 | 0.429 | 0.500 | 0.462 | 0.500 | 0.018 | 0.982 | 0.069 | 0.726 |

### Q6 — Physical construction (binary)

| Model | n | TP | FP | FN | TN | Precision | Recall | F1 | FNR | FPR | Specificity | Kappa | Accuracy |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| opus | 1200 | 74 | 21 | 16 | 788 | 0.779 | 0.822 | 0.800 | 0.178 | 0.026 | 0.974 | 0.274 | 0.718 |
| sonnet | 1200 | 78 | 35 | 12 | 774 | 0.690 | 0.867 | 0.768 | 0.133 | 0.043 | 0.957 | 0.274 | 0.710 |
| haiku | 1200 | 77 | 27 | 13 | 781 | 0.740 | 0.856 | 0.794 | 0.144 | 0.033 | 0.967 | 0.279 | 0.715 |

### Q3 — Before an executive agency (binary)

| Model | n | TP | FP | FN | TN | Precision | Recall | F1 | FNR | FPR | Specificity | Kappa | Accuracy |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| opus | 24 | 12 | 0 | 10 | 0 | 1.000 | 0.545 | 0.706 | 0.455 | — | — | 0.007 | 0.500 |
| sonnet | 24 | 13 | 0 | 9 | 0 | 1.000 | 0.591 | 0.743 | 0.409 | — | — | 0.015 | 0.542 |
| haiku | 24 | 10 | 0 | 12 | 0 | 1.000 | 0.455 | 0.625 | 0.545 | — | — | 0.056 | 0.417 |

### Q2 — Prohibits participation (binary)

| Model | n | TP | FP | FN | TN | Precision | Recall | F1 | FNR | FPR | Specificity | Kappa | Accuracy |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| opus | 24 | 0 | 0 | 0 | 24 | — | — | — | — | 0.000 | 1.000 | — | 1.000 |
| sonnet | 24 | 0 | 0 | 0 | 24 | — | — | — | — | 0.000 | 1.000 | — | 1.000 |
| haiku | 24 | 0 | 1 | 0 | 23 | 0.000 | — | 0.000 | — | 0.042 | 0.958 | 0.000 | 0.958 |

### Q4 — From whom (multi-label)

| Model | n | Micro-P | Micro-R | Micro-F1 | Mean Jaccard | Exact match |
|---|--:|--:|--:|--:|--:|--:|
| opus | 24 | 0.655 | 0.475 | 0.551 | 0.299 | 0.125 |
| sonnet | 24 | 0.553 | 0.525 | 0.538 | 0.278 | 0.167 |
| haiku | 24 | 0.679 | 0.475 | 0.559 | 0.281 | 0.167 |

### Q5 — Mechanism (multi-label)

| Model | n | Micro-P | Micro-R | Micro-F1 | Mean Jaccard | Exact match |
|---|--:|--:|--:|--:|--:|--:|
| opus | 24 | 0.033 | 0.036 | 0.034 | 0.021 | 0.000 |
| sonnet | 24 | 0.030 | 0.036 | 0.033 | 0.021 | 0.000 |
| haiku | 24 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
