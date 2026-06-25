# Zero-Shot Labelling Prompts — v1 (operator-approved, pre-SME-review)

> **Status:** v1 — operator answers to the 10 grounding questions locked in (2026-06-03).
> **Open for SME review:** definitions, label lists, question wording.
> **Closed for SME:** mechanics (model = Opus, tool-use schema, prompt caching, conditional flow, multi-label structure).
> **Audience:** Law SMEs (Leah, Bridget, Rachel, Alia) — please flag anything in the **DEFINITION** blocks, **LABEL LISTS**, or **QUESTION WORDING** that misrepresents the codebook.

---

## Locked design decisions (v1 vs. v0)

| Decision | v1 lock |
|---|---|
| Q4 / Q5 single-vs-multi | **Multi-label** (JSON list) |
| Q7 (report to Congress) | **Included** |
| Conditional flow | Q1=No → skip Q2-Q5; Q2=Yes → skip Q3-Q5; Q6+Q7 always asked |
| Q1, Q2, Q3, Q6, Q7 labels | **Binary Yes/No only** (no "Unsure") |
| Q4 / Q5 "Other" | **Included** as catchall placeholder |
| Model | **Latest Opus** with extended thinking (highest effort) |
| Call structure | **Per-question** (not bundled) |
| Prompt caching | **Yes** — cache system + definition blocks |
| JSON validation | **Anthropic tool-use schema** (structured output) |
| Output schema | **`{label, quoted_span, justification}`** — quoted span is mandatory |

---

## Constants used everywhere

### Constant 1 — System instruction (cached; sent as Claude's `system` parameter)

```
You are a Legal Analyst.
You will be shown a QUESTION and a SECTION of statutory text.
You may receive a DEFINITION of a word.
Answer the QUESTION by choosing labels from the provided list.
Your answer MUST be submitted via the structured tool call.
Each answer must include:
  - "label" — exactly one label for single-choice questions, OR a JSON array
    (subset, possibly empty) of allowed labels for multi-choice questions.
  - "quoted_span" — the verbatim substring of SECTION that drove your label
    choice (≤ 280 chars; quote the most decisive single span). If your
    answer is "No" / [], quote the most relevant span you ruled out, or an
    empty string if nothing in SECTION is on-topic.
  - "justification" — one sentence (≤ 200 chars) explaining how the
    quoted_span supports the label.
```

### Constant 2 — Participation definition (cached; used by Q1, Q2, Q3, Q4, Q5)

```
Participation is when the text directs that the federal government may or
must consult or coordinate with people outside of the federal government
before making a decision. For example, it might be a comment period,
rulemaking, public hearing, or public meeting. It does not include
applications for benefits or grants or contracts. It does include the
ability to sue the government over a decision.
```

### Constant 3 — User-message template

```
QUESTION:
{question}

SECTION:
{section_text}

LABELS (choose {one|any subset of} from the list): [{label_list}]

Return your answer via the tool call.
```

---

## Question-by-question prompts

### Q1 — Implicate participation?

**Gating:** always asked.
**Definition prepended:** Participation definition.
**Tool schema:** `label ∈ {"Yes", "No"}`, plus `quoted_span` + `justification`.

```
QUESTION:
Does this section implicate participation?

SECTION:
<row's Text column verbatim>

LABELS (choose exactly one): ["Yes", "No"]
```

**Expected tool call:**
```json
{
  "label": "Yes",
  "quoted_span": "the Secretary shall consult with the affected States",
  "justification": "Directs the Secretary to consult external state actors before deciding."
}
```

**If `label = "No"`:** Q2-Q5 are skipped. Defaults recorded: Q2="No", Q3="No", Q4=[], Q5=[].

---

### Q2 — Prohibits participation?

**Gating:** only asked if Q1 = "Yes".
**Definition prepended:** Participation definition + prohibit clarification.

```
DEFINITION:
[Participation definition.]
Prohibiting participation means not allowing one or more people or groups
to participate.

QUESTION:
Does this section prohibit participation?

SECTION:
<row's Text column verbatim>

LABELS (choose exactly one): ["Yes", "No"]
```

**If `label = "Yes"`:** Q3-Q5 are skipped. Defaults recorded: Q3="No", Q4=[], Q5=[].

---

### Q3 — Executive-agency participation?

**Gating:** only asked if Q1 = "Yes" AND Q2 = "No".
**Definition prepended:** Participation definition + executive-agency clarification.

```
DEFINITION:
[Participation definition.]
Executive agencies include cabinet agencies or other agencies that are
part of the executive branch of the U.S. federal government (e.g.
Department of Defense, Department of Labor, the EPA, the Office of the
President, sub-agencies of cabinet departments). Bodies that report only
to Congress (e.g. the Government Accountability Office, congressional
commissions) are NOT executive agencies.

QUESTION:
Does this participation occur in front of an executive agency?

SECTION:
<row's Text column verbatim>

LABELS (choose exactly one): ["Yes", "No"]
```

**Note:** binary only. When the agency role is genuinely ambiguous, the agent must still commit to Yes/No, and the `justification` field should explain the ambiguity.

---

### Q4 — From whom (multi-label)?

**Gating:** only asked if Q1 = "Yes" AND Q2 = "No".
**Definition prepended:** Participation definition.

```
DEFINITION:
[Participation definition.]

QUESTION:
From whom does this section require or request participation?
Select all that apply. The label list maps common synonyms:
  - "industry" → "for-profit firms"
  - "labor"    → "unions"
  - "consumer interests" → "the public"
  - UN / WHO / World Bank → "other governments"
Only check "stakeholders" if the section uses that exact word.
Use "other" only when the section names a participant that clearly does
not map to any other label; describe the participant in the justification.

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
  "unions",
  "other"
]
```

---

### Q5 — Mechanism (multi-label)?

**Gating:** only asked if Q1 = "Yes" AND Q2 = "No".
**Definition prepended:** Participation definition.

```
DEFINITION:
[Participation definition.]

QUESTION:
What is the mechanism for participation? Select all that apply.
Use "other" only when the section names a mechanism that clearly does not
map to any other label; describe the mechanism in the justification.

SECTION:
<row's Text column verbatim>

LABELS (choose any subset, may be empty): [
  "advisory board, commission, or committee",
  "allow for private right of action",
  "allow for waiver of sovereign immunity",
  "in coordination with / in consultation with executive agency",
  "create or extend comment periods",
  "public hearing or meeting",
  "rulemaking",
  "other"
]
```

---

### Q6 — Physical construction?

**Gating:** always asked (independent of Q1).
**Definition prepended:** construction-specific definition (NOT the participation definition).

```
DEFINITION:
Construction is text related to building, repairing, maintaining, or
deconstructing anything anchored to land — such as highways, roads,
bridges, pipelines, dams, houses, buildings, and similar physical
infrastructure.

Construction DOES include:
  - repairs and maintenance of physical buildings/infrastructure
  - "minor construction" and capital improvements
  - money authorised for construction (even if unspent)
  - exclusions from construction funding (still implicate it)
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
  - the verb "construe" used in a legal-interpretation sense
    (e.g. "shall be construed to mean")

QUESTION:
Does this section implicate physical construction?

SECTION:
<row's Text column verbatim>

LABELS (choose exactly one): ["Yes", "No"]
```

---

### Q7 — Report to Congress?

**Gating:** always asked (independent of Q1).
**Definition prepended:** none.

```
DEFINITION:
A report to Congress is text directing that an agency or other body submit
a written report to the Congress, any of its committees, or any of its
named members. The report can be annual, one-time, or upon request.

QUESTION:
Does this section require a report to Congress?

SECTION:
<row's Text column verbatim>

LABELS (choose exactly one): ["Yes", "No"]
```

---

## Per-row run plan

For a row whose `Q1=Yes`, `Q2=No` (the maximally-evaluated path):
```
1. Q1 call → "Yes"
2. Q2 call → "No"
3. Q3 call → Yes/No
4. Q4 call → list of categories
5. Q5 call → list of mechanisms
6. Q6 call → Yes/No
7. Q7 call → Yes/No
TOTAL: 7 LLM calls per row.
```

For a row whose `Q1=No` (the minimal path):
```
1. Q1 call → "No"   (Q2-Q5 skipped, defaulted)
2. Q6 call → Yes/No
3. Q7 call → Yes/No
TOTAL: 3 LLM calls per row.
```

For `Q1=Yes, Q2=Yes` (rare — section explicitly prohibits):
```
1. Q1 call → "Yes"
2. Q2 call → "Yes"  (Q3-Q5 skipped, defaulted)
3. Q6 call → Yes/No
4. Q7 call → Yes/No
TOTAL: 4 LLM calls per row.
```

With **Anthropic prompt caching** on the system + definition blocks, the marginal cost per call is dominated by the SECTION text (~200-2000 input tokens, ~50-150 output tokens via tool use).

---

## Tool-use schema (per question)

The agent dispatches each question as an Anthropic tool call. Schemas:

### Binary questions (Q1, Q2, Q3, Q6, Q7)

```json
{
  "name": "submit_label",
  "description": "Submit your label, quoted span, and justification.",
  "input_schema": {
    "type": "object",
    "properties": {
      "label": {"type": "string", "enum": ["Yes", "No"]},
      "quoted_span": {"type": "string", "maxLength": 280},
      "justification": {"type": "string", "maxLength": 200}
    },
    "required": ["label", "quoted_span", "justification"]
  }
}
```

### Multi-label questions (Q4, Q5)

```json
{
  "name": "submit_labels",
  "description": "Submit your labels (subset, possibly empty), quoted span, and justification.",
  "input_schema": {
    "type": "object",
    "properties": {
      "label": {
        "type": "array",
        "items": {"type": "string", "enum": [/* Q-specific list */]},
        "uniqueItems": true
      },
      "quoted_span": {"type": "string", "maxLength": 280},
      "justification": {"type": "string", "maxLength": 200}
    },
    "required": ["label", "quoted_span", "justification"]
  }
}
```

A response that doesn't fit the schema is rejected by Claude's tool use; we get well-formed JSON guaranteed.

---

## Defaults when a question is skipped

When the conditional flow skips a question, the registry records:

| Skipped because | Q2 default | Q3 default | Q4 default | Q5 default |
|---|---|---|---|---|
| Q1 = "No" | "No" | "No" | [] | [] |
| Q2 = "Yes" | — | "No" | [] | [] |

Skipped rows also get `quoted_span = ""` and `justification = "skipped (Q{N} = {value})"`.

---

## Open questions for the SME review (now narrowed)

1. **Participation definition wording** — is it correct and complete as written?
2. **Q3 executive-agency examples** — should we list specific edge cases (e.g. independent agencies like FTC, FCC, SEC) in the definition?
3. **Q4 label list completeness** — any participant categories you regularly see that aren't in the 14 + "other"?
4. **Q5 label list completeness** — same question for mechanisms.
5. **Q6 inclusion / exclusion list** — keep the verbose list, or trim?
6. **Q7 definition wording** — strong enough, or should it list specific examples (annual reports, GAO reports, etc.)?
7. **Conditional flow semantics** — when `Q2 = "Yes"` (prohibits), is it correct that Q3/Q4/Q5 should all default empty? Or should "prohibition" itself still be characterised (e.g. Q4 captures whom is being prohibited from participating)?

---

## What ships next (after SME review)

- Phase A scaffolding: `cv-classifier/` package with the labelling agent + tool-use schemas + caching wiring.
- A 10-row dry run on Volume 134 Part 2 — the operator sees the actual JSON output before any large-batch run.
- Then full 401-row evaluation on Volume 134 Part 2 against SME gold.
