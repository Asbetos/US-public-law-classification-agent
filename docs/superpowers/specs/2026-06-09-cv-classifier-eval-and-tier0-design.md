# cv-classifier — Increment 1: Eval harness + Tier-0 accuracy fixes

Status: draft for review
Date: 2026-06-09
Scope: ONE increment. Increments 2–4 (reliability wrappers, DSPy optimization,
discriminative cascade, weak supervision/active learning) are out of scope and
gated on what this increment measures.

## 1. Problem & measured baseline

The zero-shot labeller's quality is poor on the questions that matter, now
quantified against SME gold (`vol-95-gold.csv`, 600 rows; 525 agent rows joined
on `UniqueKey`, 0 unmatched). Positive-class metrics (base rate of Q1=yes is
~2.3%, so accuracy is meaningless):

| question | scope | n | TP | FP | FN | precision | recall | F1 | κ |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|
| Q1 participation | all | 525 | 3 | 24 | 4 | 0.111 | 0.429 | 0.176 | 0.159 |
| Q6 construction | all | 525 | 44 | 27 | 7 | 0.620 | 0.863 | 0.721 | 0.686 |
| Q7 report-to-congress | all | 525 | 23 | 24 | 0 | 0.489 | 1.000 | 0.657 | 0.636 |
| Q3 exec-agency (cond.) | gold-Q1=yes | 7 | 1 | 0 | 5 | 1.000 | 0.167 | 0.286 | -0.135 |
| Q4 from-whom (cond., multi) | gold-Q1=yes | 7 | — | — | — | 0.667 | 0.200 | 0.308 | — |
| Q5 mechanism (cond., multi) | gold-Q1=yes | 7 | — | — | — | 0.000 | 0.000 | 0.000 | — |

Headline: **Q1 precision 0.11** (24 false positives vs 3 true positives), F1 0.18.
Q7 over-flags (24 FP, perfect recall). Q6 is the strongest (F1 0.72). Conditional
questions (n=7) are directional only.

### Failure taxonomy (from `scorecard_baseline_Q1_errors.csv`)
The 24 Q1 false positives are systematic, not random:
1. **Report/notify Congress** (Ord 211, 267, 327, 531) — Congress is inside the
   federal government; belongs to Q7, not Q1.
2. **Inter-agency consultation** (367, 442, 507) — intra-government, not "outside".
3. **Litigation / jurisdiction / intervenors** (21, 70, 175, 386, 565) — over-reads
   "suit/action/proceeding"; includes a jurisdiction-*stripping* clause (70).
4. **Applications / votes / referenda** (27, 190, 214, 243, 460) — the definition
   explicitly *excludes* applications for benefits/grants.
5. **Keyword artifacts** (400 "…Participation Agreement", 233, 457).

False negatives (recall 0.43): advisory boards (255) and similar participation
mechanisms missed.

Root structural causes: (a) JSON-only prompt with no reasoning, extended thinking
not enabled in code; (b) zero-shot, no exemplars of hard cases; (c) per-question
isolation lets Q1 absorb Q7 content; (d) a schema contradiction — the Q5 option
"in coordination / consultation with executive agency" conflicts with the Q1
"outside the federal government" definition; (e) 193 Division rows labelled though
SMEs don't code them.

## 2. Goals & success criteria

Optimize for balanced F1 / chance-corrected agreement, reaching toward the
inter-human ceiling (measured later from a multi-coder volume).

Measurable targets on the vol-95 held-out scorecard, baseline → target:
- **Q1 F1 0.18 → ≥ 0.50; Q1 precision 0.11 → ≥ 0.40**, with **recall not below
  0.40** (no precision-for-recall collapse).
- **Q7 precision 0.49 → ≥ 0.70** (kill the report-to-Congress confusion), recall ≥ 0.90.
- **Q6 F1 ≥ 0.72** (hold or improve).
- Net: macro-F1 across Q1/Q6/Q7 improves and no per-question F1 regresses by >0.03.
- Every change is justified by a re-run scorecard diff, not assertion.

## 3. Scope

In: eval harness (built), Q1 error table (built), Tier-0 labeller changes,
baseline→re-measure runner, unit tests.
Out (later increments): self-consistency, verifier pass, DSPy/MIPROv2, SetFit /
Legal-BERT cascade, weak supervision, active learning, multi-coder ceiling.

## 4. Components (each isolated, single-purpose)

1. `eval/scorecard.py` — **built & self-tested.** Joins agent↔gold on UniqueKey;
   normalizes labels; respects conditional applicability (prohibit/exec-agency/
   Q4/Q5 scored only on gold-Q1=yes); positive-class P/R/F1 + Cohen's κ (reuses
   `irr_analysis/irr_metrics.cohen_kappa`) for binaries; micro-P/R/F1 + mean
   Jaccard + exact-match for multi-label; reports Q1/Q6/Q7 overall AND Section-only.
   Emits `<prefix>.md`, `<prefix>.xlsx`, `<prefix>_Q1_errors.csv`.
2. Tier-0 labeller changes (`classifier/prompts.py`, minimal `classifier/labeller.py`):
   - (a) **Outside-government gate** in the Q1 definition: participation is by
     parties *outside* the federal government; Congress, congressional committees,
     and other federal agencies do NOT count.
   - (b) **Q1≠Q7 disambiguation**: "report/notify Congress" → Q7 only.
   - (c) **Re-assert exclusions**: applications for benefits/grants/contracts,
     ratification votes, and referenda are NOT participation.
   - (d) **Tighten the right-to-sue clause**: granting the public a right to sue a
     decision counts; jurisdiction/venue/limitations/intervenor-funding language
     does not.
   - (e) **Repair the Q5 option** "in coordination / consultation with executive
     agency" so it denotes an *outside* party participating via an agency-run
     process, not agency-to-agency coordination (or remove if unsupported by gold).
   - (f) **Contrastive few-shot**: 6–10 exemplars — hard negatives drawn from the
     five FP buckets and hard positives (advisory board, comment period, public
     hearing, rulemaking) — **mined only from SME volumes 76/78/83/84/85, never
     vol-95** (no leakage).
   - (g) **Enable reasoning**: CoT-then-extract (or enable extended thinking) while
     preserving the strict-JSON final answer.
   - (h) **Exclude Division rows** from the labelling target (align to SME practice);
     scorecard already reports Section-only.
3. Runner — score existing 525-row output (baseline, done), re-run improved
   labeller on vol-95, re-score, print baseline→new delta.

## 5. Data flow

`vol-95-gold.csv` + input → labeller → labelled.xlsx → `scorecard.py` (join on
UniqueKey) → scorecard.md/xlsx + Q1_errors.csv → analyze → prompt edits →
re-run → re-score → delta report.

## 6. Eval protocol (anti-overfitting)

- Eval target: vol-95 gold (the volume already labelled). Few-shot exemplars come
  only from other SME volumes (76/78/83/84/85) so the vol-95 scorecard stays an
  honest held-out measure.
- Base-rate-aware: positive-class P/R/F1 + κ; never headline accuracy.
- Conditional questions scored only on gold-Q1=yes; report n (currently 7 in the
  matched set, 14 in full vol-95 — fill chunk_01 to recover the other 7).
- A fully unseen volume is the later generalization check (not this increment).

## 7. Testing (TDD)

Unit tests for `scorecard.py`: label normalization (case, blank, unsure, multi-
label split), conditional-applicability masking, and binary + multilabel metric
math against a tiny synthetic gold/agent pair with a hand-computed confusion
matrix. (A `--selftest` already embeds the core assertions; promote to
`tests/test_scorecard.py`.)

## 8. Risks & mitigations

- **Over-correction tanks recall** → success criteria pin a recall floor; the
  delta report must show no F1 regression > 0.03.
- **Tiny conditional n (7)** → treat Q3/Q4/Q5 deltas as directional; recover the
  missing 7 gold-positive rows by completing chunk_01 (Order 76–150).
- **Few-shot leakage** → exemplars strictly from non-vol-95 volumes.
- **Division-row removal hides cases** → scorecard already reports both; decision
  recorded with evidence.

## 9. Out of scope / next increments
2: self-consistency + Q1=Yes verifier pass; DSPy/MIPROv2 prompt+demo compilation.
3: SetFit / Legal-BERT discriminative cascade for binaries; ensemble; per-question
   winner by F1.
4: weak supervision (cue-words → labeling functions) + active learning; multi-coder
   ceiling via `irr_analysis`.

## 10. Executed in this session (addendum)

Implemented and verified (probe: all 8 known false positives flipped to No,
recall 0.43→0.57, justifications correct):
- **Q7 purged** end-to-end: `prompts.py` (question removed), `labeller.py` (flow),
  `io_excel.py` (schema), `eval/scorecard.py` (scoring), dashboard. Q1–Q6 only.
- **Tier-0 fixes** in `prompts.py`: outside-government gate, exclusions
  (applications/votes/jurisdiction), Q5 "consult executive agency" wording fix,
  reason-then-JSON, contrastive few-shot. **Deviation:** exemplars are *synthetic
  targeted snippets* (leakage-free, token-cheap) rather than rows mined from vols
  76/78/83/84/85 — swap on request.
- **Per-question justification column** (`1(b).`, `2(b).`, `3(b).`, `4c.`, `5c.`,
  `6b. Justification`), 2–4 sentences, distinct from the verbatim span, written
  **only for positive answers** (Yes / non-empty multi-label). No extra LLM calls.
- **Re-label ALL 600** with the improved pipeline (not Section-only) per the
  operator's choice; output `output/vol-test-set-labelled-improved.xlsx`. The
  baseline 525-row file is preserved for before/after. Scorecard/dashboard report
  Section-only alongside overall.
- **Streamlit dashboard** (`dashboard/app.py` + `metrics.py` + `README.md`),
  hostable, 9 sections incl. an interactive prediction browser; metrics computed
  live from the prediction files + gold (reusing scorecard primitives). All pages
  pass `streamlit.testing` AppTest.

