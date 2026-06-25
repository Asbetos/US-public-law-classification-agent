# Citizen Voice — Status Update

**Date:** 2026-06-11
**Project:** Automated participation coding of the U.S. Statutes at Large
**Model:** Baseline model (zero-shot, `claude-opus-4-8`)

---

## 1. Zero-shot classification — where it stands

We built a zero-shot text classifier that reads each statutory section and answers the
SME coding questions, scored against subject-matter-expert (SME) gold.

- **Pipeline:** for each section the classifier asks the coding questions conditionally —
  **Q1 (participation) and Q6 (construction) are always asked**; **Q2–Q5 are asked only when
  Q1 = Yes** (Q2 if Q1=Yes; Q3/Q4/Q5 if Q1=Yes and Q2=No). **Q7 ("report to Congress") was
  removed** from the pipeline.
- **"Baseline model"** = the zero-shot prompt after the first round of improvements
  (Tier-0): an explicit *outside-government* gate, exclusion rules (reports to Congress,
  inter-agency consultation, applications, ratification votes, jurisdiction/limitations),
  contrastive few-shot examples, and a reason-then-JSON output with a 2–4 sentence
  justification per positive answer.
- **Output:** a labelled workbook matching the SME schema, plus a per-question
  **justification column** (why the model chose that answer) alongside the verbatim
  supporting span.
- **Dashboard:** an interactive results dashboard (the "Clinical" build) showing the
  confusion matrices, per-question metrics, and a browser over all 600 coded sections —
  ready to host on Vercel or Streamlit.

**Headline:** the method clearly works where the concept is common and well-defined (Q6),
and is **moderate on the hard, rare target (Q1 participation)** — which is the real research
problem to push on.

---

## 2. Volume 95 — what we looked through

We ran the classifier over **all 600 sections of Vol. 95** and compared to the complete
SME gold coding (matched on the unique-key column).

- Participation is **rare**: only **14 of 600 sections (2.3%)** are gold-positive on Q1.
- Because the positive class is so small, **accuracy is meaningless** (a model that always
  says "no participation" scores ~97.7%). We report **precision, recall, F1, and Cohen's κ**.

### Results (all 600 sections)

| Question | n | Precision | Recall | F1 | κ | Note |
|---|---|---|---|---|---|---|
| **Q1 — Participation** | 600 | 41% | 50% | **0.45** | 0.44 | the hard, rare target |
| **Q6 — Physical construction** | 600 | 77% | 83% | **0.80** | 0.78 | common, well-defined |
| Q3 — Before an executive agency\* | 14 | 100% | 42% | 0.59 | — | precise but timid |
| Q2 — Prohibits participation\* | 14 | — | — | — | — | no positive cases in this volume |
| Q4 — From whom\* (multi-label) | 14 | 54% | 33% | 0.41 | — | moderate |
| Q5 — Mechanism\* (multi-label) | 14 | 6% | 6% | 0.06 | — | weakest area |

\* Conditional questions are scored only on the 14 gold-positive participation rows, so n is
tiny and the estimates are noisy (directional, not definitive).

**Reading it:** Q6 reaches *substantial* agreement (κ 0.78) — the proof the pipeline can
match experts. Q1 is *moderate* (κ 0.44): on the 14 true cases it found 7 (recall 50%),
missed 7, and raised 10 false alarms (precision 41%). The fine-grained sub-questions are
limited by the tiny positive sample; **Q5 (mechanism) is the clear weak point.**

---

## 3. False positives / false negatives — definitions and rates

A binary prediction has four outcomes, cross-tabulating the **model's call** against the
**SME gold**:

|  | Gold = Yes (positive) | Gold = No (negative) |
|---|---|---|
| **Model = Yes** | **TP** — true positive (correct hit) | **FP** — false positive (false alarm) |
| **Model = No** | **FN** — false negative (missed) | **TN** — true negative (correct pass) |

- **True Positive (TP):** model said Yes **and** gold is Yes.
- **False Positive (FP):** model said Yes **but** gold is No. *(A false alarm — the model
  claims participation where the experts saw none.)*
- **True Negative (TN):** model said No **and** gold is No.
- **False Negative (FN):** model said No **but** gold is Yes. *(A miss — real participation
  the model failed to flag.)*

### The rates (each is a count divided by the right denominator)

| Rate | Formula | In words |
|---|---|---|
| **True Positive Rate** (= Recall / Sensitivity) | TP / (TP + FN) | of all *actual positives*, the fraction the model caught |
| **False Negative Rate** (= Miss rate) | FN / (TP + FN) = 1 − TPR | of all *actual positives*, the fraction the model missed |
| **False Positive Rate** (= Fall-out) | FP / (FP + TN) | of all *actual negatives*, the fraction the model wrongly flagged |
| **True Negative Rate** (= Specificity) | TN / (FP + TN) | of all *actual negatives*, the fraction the model correctly passed |
| **Precision** (= Positive Predictive Value) | TP / (TP + FP) | of all the model's *Yes* calls, the fraction that were right |

> Note: the false-positive and false-negative **rates** use *different* denominators
> (actual-negatives vs actual-positives). The TP/FP/FN/TN cells are raw counts; the rates
> normalize them.

### Worked example — Q1 participation on Vol. 95

Confusion counts: **TP = 7, FP = 10, FN = 7, TN = 576** (n = 600; 14 gold-positive).

| Metric | Value | Calculation |
|---|---|---|
| Recall / True Positive Rate | **0.50** | 7 / (7 + 7) = 7/14 |
| False Negative Rate (miss) | **0.50** | 7 / (7 + 7) |
| Precision | **0.41** | 7 / (7 + 10) |
| False Positive Rate | **0.017** (1.7%) | 10 / (10 + 576) |
| Specificity / True Negative Rate | **0.983** | 576 / (10 + 576) |

So on Q1 the model **catches half** of the true participation sections and **half of its
"Yes" calls are wrong** — over-calling and under-calling in roughly equal measure. The FPR
looks tiny (1.7%) only because true negatives dominate; that is exactly why FPR/specificity
are misleading at this base rate and we lead with **precision and recall** instead.

For Q6 (TP = 50, FP = 15, FN = 10, TN = 525): recall 83%, precision 77%, FNR 17% — much
stronger, as expected for a more common, better-defined concept.

---

## 4. Pricing for bigger calls (scaling to more volumes)

### Current state
The pipeline runs on the **Claude subscription** (`claude_agent_sdk.query()`), so the limit
we hit while labeling was a **usage cap, not a bill**. To scale to many volumes reliably,
the natural move is the **metered API** (pay per token) — and for a bulk, non-interactive job
like this, the **Batch API** is the right fit (50% off, async, matches our "dispatch workers"
pattern).

### Current per-token rates (per 1M tokens)

| Model | Input | Output | Bulk discounts |
|---|---|---|---|
| **Opus 4.8** (what we run now) | $5.00 | $25.00 | **Batch −50%** on input+output; **prompt-cache reads ≈ 0.1×** input |
| Sonnet 4.6 | $3.00 | $15.00 | same |
| Haiku 4.5 | $1.00 | $5.00 | same |

### What a volume costs (estimated)
Measured from Vol. 95: the system prompt is **~1,620 tokens**, average section text
**~280 tokens**, and the pipeline makes **~2.1 model calls per section** (one per question,
each re-sending the full system prompt). That's **~1,250 calls and ~3M tokens per
600-section volume.**

| Per 600-section volume | Opus 4.8 | Sonnet 4.6 | Haiku 4.5 |
|---|---|---|---|
| Standard rates | **≈ $20–25** | ≈ $12–15 | ≈ $4–6 |
| + Batch API (−50%) | **≈ $10–13** | ≈ $6–8 | ≈ $2–3 |
| + Batch **and** prompt caching | **≈ $4–7** | ≈ $3–4 | ≈ $1–2 |

*(Order-of-magnitude estimates; ~80% of input is the repeated system prompt, which is what
caching and the optimization below target. Exact numbers come from the token-counting
endpoint on a sample.)*

### Two levers that cut cost the most
1. **One call per section instead of ~2.1.** Today each question is a separate API call that
   re-sends the entire system prompt. Asking all applicable questions in **a single
   structured-output call** would roughly halve the call count and send the system prompt
   once — the single biggest token saving.
2. **Prompt caching + Batch API.** The system prompt is identical across every section, so
   caching it drops repeated input to ~0.1×; Batch takes another 50% off. Combined, a full
   volume is a few dollars.

**Bottom line for scaling:** at standard Opus rates a volume is **~$20–25**; with batching
and caching it drops to **single-digit dollars per volume**, so even labeling dozens of
volumes is a modest, predictable spend. Moving off the subscription to the API also removes
the usage-cap interruptions we hit.

---

## Next steps
- **Increase Q1 recall and precision** (the headline metric) and the **Q5 mechanism**
  sub-coding — the two weakest points.
- **More SME-coded volumes** to shrink the error bars on the conditional questions (only 14
  positive rows in Vol. 95).
- **Cost/throughput:** prototype the single-call-per-section change + Batch API before scaling
  to additional volumes.

### Caveats to state up front
- Results are from **one volume, 14 positive participation cases** — treat Q1 and all
  conditional metrics as directional.
- This is **zero-shot, no fine-tuning** — the Baseline model, not a ceiling.
