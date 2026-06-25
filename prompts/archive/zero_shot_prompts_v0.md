# Zero-Shot Labelling Prompts — v0 (for SME review)

> **Purpose:** the exact prompts the labelling agent will send to the LLM, one per question, per row. Built from the operator's prior-art document (2026-02-10 Zero Shot Prompt Builder) and adapted to use Claude.
> **Audience:** Law SMEs (Leah, Bridget, Rachel, Alia) — please review and flag anything in the **DEFINITION** blocks, **LABEL LISTS**, or **QUESTION WORDING** that misrepresents the codebook.
> **Status:** v0 draft, pre-pilot. Do not run yet.

---

## Constants used everywhere

### Constant 1 — System instruction (sent as Claude's `system` parameter)

```
You are a Legal Analyst.
You will be shown a QUESTION and a SECTION of statutory text.
You may receive a DEFINITION of a word.
Answer the QUESTION by choosing labels from the provided list.
Respond ONLY as valid minified JSON with keys:
  {"label": <string-or-list>, "rationale": <string>}.
Where:
  - "label" is exactly one of the candidate labels for single-choice questions,
    or a JSON array (subset) of the candidate labels for multiple-choice questions.
  - "rationale" is one sentence (≤ 240 chars) summarising why, and where possible
    quoting the relevant span from SECTION.
```

### Constant 2 — Participation definition

> Used only by Q1, Q2, Q3, Q4, Q5 (participation-related questions). NOT used by Q6, Q7.

```
Participation is when the text directs that the federal government may or
must consult or coordinate with people outside of the federal government
before making a decision. For example, it might be a comment period,
rulemaking, public hearing, or public meeting. It does not include
applications for benefits or grants or contracts. It does include the
ability to sue the government over a decision.
```

### Constant 3 — User-message template (per question)

```
QUESTION:
{question}

SECTION:
{section_text}

LABELS (choose {one|any subset of} from the list): [{label_list}]

Return JSON now.
```

---

## Question-by-question prompts

> Each block below shows the EXACT prompt the agent assembles, with placeholders filled in. Brackets `[...]` are literal in the prompt; angle brackets `<...>` are placeholders the agent substitutes.

---

### Q1 — Implicate participation?

**Gating:** always asked.
**Definition prepended:** Participation definition.

```
QUESTION:
Does this section implicate participation?

SECTION:
<row's Text column verbatim>

LABELS (choose exactly one): ["Yes", "No"]

Return JSON now.
```

**Expected output shape:**
```json
{"label": "Yes", "rationale": "Requires Secretary to consult with state agencies before issuing rule."}
```

**If `label = "No"`:** Q2, Q3, Q4, Q5 are skipped. The agent records `"label": "No"` for Q3 and `"label": []` for Q4, Q5.

---

### Q2 — Prohibits participation?

**Gating:** only asked if Q1 = "Yes".
**Definition prepended:** Participation definition + the prohibit clarification below.

```
DEFINITION:
[Participation definition.]
Prohibiting participation means not allowing one or more people or groups to participate.

QUESTION:
Does this section prohibit participation?

SECTION:
<row's Text column verbatim>

LABELS (choose exactly one): ["Yes", "No"]

Return JSON now.
```

**If `label = "Yes"`:** Q3, Q4, Q5 are skipped (the section *blocks* participation rather than channeling it). The agent records `"label": "No"` for Q3 and `"label": []` for Q4, Q5.

---

### Q3 — Executive-agency participation?

**Gating:** only asked if Q1 = "Yes" AND Q2 = "No".
**Definition prepended:** Participation definition + executive-agency clarification below.

```
DEFINITION:
[Participation definition.]
Executive agencies include cabinet agencies or other agencies that are part
of the executive branch of the U.S. federal government (e.g. Department of
Defense, Department of Labor, the EPA, the President's office, sub-agencies
of cabinet departments). Bodies that report only to Congress (e.g. the
Government Accountability Office, congressional commissions) are NOT
executive agencies.

QUESTION:
Does this participation occur in front of an executive agency?

SECTION:
<row's Text column verbatim>

LABELS (choose exactly one): ["Yes", "No", "Unsure"]

Return JSON now.
```

---

### Q4 — From whom (multi-label)?

**Gating:** only asked if Q1 = "Yes" AND Q2 = "No".
**Definition prepended:** Participation definition.

```
DEFINITION:
[Participation definition.]

QUESTION:
From whom does this section require or request participation?
You may select multiple labels if the section identifies more than one type
of participant. The label list maps common synonyms:
  - "industry" → "for-profit firms"
  - "labor"    → "unions"
  - "consumer interests" → "the public"
  - UN / WHO / World Bank → "other governments"
Only check "stakeholders" if the section uses that exact word.

SECTION:
<row's Text column verbatim>

LABELS (choose any subset, may be empty): [
  "academia",
  "experts",
  "for-profit firms",
  "foreign governments",
  "governors",
  "non-profits",
  "other governments",
  "small business",
  "stakeholders",
  "state or local agencies",
  "state or local legislators",
  "the public",
  "tribes",
  "unions"
]

Return JSON now.
```

**Note for SME review:** the prior version did NOT include `"other"` because of ambiguity. Same choice held here. If a row clearly names a participant we couldn't fit, the agent's rationale should call it out.

---

### Q5 — Mechanism (multi-label)?

**Gating:** only asked if Q1 = "Yes" AND Q2 = "No".
**Definition prepended:** Participation definition.

```
DEFINITION:
[Participation definition.]

QUESTION:
What is the mechanism for participation? You may select multiple labels if
the section uses more than one mechanism.

SECTION:
<row's Text column verbatim>

LABELS (choose any subset, may be empty): [
  "advisory board, commission, or committee",
  "allow for private right of action",
  "allow for waiver of sovereign immunity",
  "in coordination with / in consultation with executive agency",
  "create or extend comment periods",
  "public hearing or meeting",
  "rulemaking"
]

Return JSON now.
```

---

### Q6 — Physical construction?

**Gating:** always asked (independent of Q1).
**Definition prepended:** construction-specific definition (NOT the participation definition).

```
DEFINITION:
Construction is text related to building, repairing, maintaining, or
deconstructing anything anchored to land — such as highways, roads, bridges,
pipelines, dams, houses, buildings, and similar physical infrastructure.
Construction does include:
  - repairs and maintenance of physical buildings/infrastructure
  - "minor construction" and capital improvements
  - money authorised for construction (even if unspent)
  - exclusions from construction funding (those still "implicate" it)
  - claims arising from construction
  - environmental restoration
  - weatherization
Construction does NOT include:
  - planes, ships, cars, rockets, or other conveyances (even if expensive)
  - research, development, or planning that might lead to construction
  - cybersecurity infrastructure
  - the establishment of laboratories or programs (unless the text clearly
    authorises building a physical site)
  - naming of post offices or other buildings
  - definitions of the word "construct" used in a legal-interpretation sense
    (e.g. "shall be construed to mean")

QUESTION:
Does this section implicate physical construction?

SECTION:
<row's Text column verbatim>

LABELS (choose exactly one): ["Yes", "No"]

Return JSON now.
```

---

### Q7 — Report to Congress? (NEW vs. prior version)

**Gating:** always asked (independent of Q1).
**Definition prepended:** none — the question is a near-keyword task.

```
QUESTION:
Does this section require a report to Congress?
A report to Congress is text directing that an agency or other body submit
a written report to the Congress, any of its committees, or any of its
named members on a stated topic. It is OK if the report is annual,
one-time, or upon request.

SECTION:
<row's Text column verbatim>

LABELS (choose exactly one): ["Yes", "No"]

Return JSON now.
```

**Open call to SMEs:** the prior zero-shot version did NOT include Q7. The SME instructions doc does. Should the agent ask it? (See open question 2 in the parent plan.)

---

## Per-row run plan (worst case 7 calls; typical 2-4)

For a row whose Q1 = "Yes" and Q2 = "No":
```
1. Q1 call → "Yes"
2. Q2 call → "No"
3. Q3 call → Yes/No/Unsure
4. Q4 call → list of categories
5. Q5 call → list of mechanisms
6. Q6 call → Yes/No
7. Q7 call → Yes/No
```

For a row whose Q1 = "No":
```
1. Q1 call → "No"   (Q2-Q5 skipped, defaulted)
2. Q6 call → Yes/No
3. Q7 call → Yes/No
```

Typical row produces **2-4 LLM calls**. We will **cache the system + definition blocks** so only the user message varies per call (~80-90% cost reduction with Claude prompt caching).

---

## Open questions for the SME review

1. The participation definition: is the current wording correct and complete?
2. Q3 "executive agency" definition: did we capture all the boundary cases (e.g. independent agencies like the FTC)?
3. Q4 label list: any participant categories you regularly see in the data that aren't in this list?
4. Q5 label list: same question for mechanisms.
5. Q6 construction inclusion / exclusion list: should we keep the verbose list, or trim to keep the prompt shorter?
6. Q7: is the wording above sufficient, or do we need a stronger inclusion/exclusion list like Q6 has?
7. Are there any cross-question dependencies the prior version missed? (e.g. is there a case where Q3 should fire even when Q2 = "Yes"?)
8. Rationale format — would you prefer the agent emit:
   - a short prose rationale (current),
   - a quoted span from SECTION plus a short justification,
   - or both?

---

## What's still TBD (engineering)

- **Caching strategy** — using Anthropic prompt caching for the constant blocks.
- **Model** — Sonnet 4.6 vs. Opus 4.7 for v1.
- **Tool-use enforcement** — using Anthropic's tool-use schema to guarantee parseable JSON.
- **Batch size + concurrency** — how many rows in parallel.
- **Retry / fallback** — what happens when the model returns malformed JSON or an invalid label.
- **Confidence scores** — do we ask the LLM for a confidence, and how is it used downstream?

The engineering choices above are deliberately left for Phase A so the SMEs can review the prompts in isolation.
