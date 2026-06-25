# SME Few-Shot Exemplar Template — Q1 (Participation) & Q6 (Construction)

**Purpose.** We are teaching an automated labeller to answer two questions the way
you do:

- **Q1 — Does this section implicate participation?**
- **Q6 — Does this section implicate physical construction?**

The most useful thing you can give it is **hard cases**: sections that *look like*
one answer but are actually the other — plus a sentence on **why the tempting
wrong answer is wrong**. Those contrasting pairs are what the model learns from.

Please fill in **cards** (one per example) under each question below. Prose is
fine — write the way you'd explain it to a new coder.

---

## ⚠️ One hard rule: NO volume 95

Every example must come from **volumes 76, 78, 83, 84, or 85**.

**Do not use any section from volume 95.** Volume 95 is the held-out test we grade
the model against; an example leaking in from it would make our accuracy numbers
dishonest. The **Source** field on each card lets us double-check.

---

## How many, and what kind

For **each** of the two questions, aim for **about 8–12 cards** — quality over
quantity:

- **~4–6 hard negatives** — the traps where a coder *might* wrongly say "Yes" but
  the answer is actually "No".
- **~4–6 look-alike positives** — sections that genuinely *are* "Yes" but resemble
  one of the traps. **Pairing a negative with a similar-looking positive is the
  single most valuable thing you can do.**

---

## How to fill in a card

Copy this block for each example. (Leave a field blank if it doesn't apply.)

```
### Card <number>
- **Source:** Vol __ , section ______________  (NOT vol-95)
- **Targets which trap/bucket:** ____________________
- **Section text (paste verbatim):**
  > ...

- **Correct answer:** Yes / No        (Q6 only: "Unsure" is allowed if truly borderline)
- **Exact words that prove it:** "______________"
      (or: "no single phrase — it's the overall gist")
- **Why this answer (one line):** ____________________
- **Why someone might wrongly pick the opposite — and why they'd be wrong:** ______
- **Did you need anything beyond the Text cell to decide?:** No / Yes →
      (the heading? a neighboring section? outside legal knowledge? name it)
```

### Worked examples (illustrative — replace with your own real sections)

```
### Card A  (SAMPLE — Q1)
- **Source:** Vol 84, section 12-3-401  (illustrative)
- **Targets which trap/bucket:** "report/notify Congress"
- **Section text (paste verbatim):**
  > The Secretary shall submit an annual report to the Committee on Agriculture
  > of the House of Representatives describing actions taken under this section.
- **Correct answer:** No
- **Exact words that prove it:** "submit an annual report to the Committee on
  Agriculture of the House of Representatives"
- **Why this answer:** The only outward action is a report to Congress, which is
  inside the federal government — not an outside party.
- **Why someone might wrongly pick the opposite:** It looks like "Yes" because
  there's a formal interaction with a body — but the recipient is a congressional
  committee, not the public or any outside party.
- **Did you need anything beyond the Text cell?:** No
```

```
### Card B  (SAMPLE — Q6)
- **Source:** Vol 83, section 7-2-110  (illustrative)
- **Targets which trap/bucket:** the word "construe"
- **Section text (paste verbatim):**
  > Nothing in this Act shall be construed to limit the authority of the Secretary
  > of Defense.
- **Correct answer:** No
- **Exact words that prove it:** "shall be construed to limit the authority"
- **Why this answer:** "Construed" is legal interpretation language, not building
  anything anchored to land.
- **Why someone might wrongly pick the opposite:** The word "construe" looks like
  "construction" at a glance — but there is no physical building, repair, or
  infrastructure here.
- **Did you need anything beyond the Text cell?:** No
```

---

# Q1 — "1. Does this implicate participation?"  *(answer is always Yes or No — never Unsure)*

**Rule the model currently uses:** Participation = the federal government must or
may **consult/coordinate with people or entities OUTSIDE the federal government**
before a decision — e.g. a public comment period, rulemaking open to the public, a
public hearing, an advisory committee with non-federal members, or granting an
outside party the right to sue a decision. It counts **only if a party outside the
federal government is involved.**

**Rule corrections (optional — if this definition is wrong or incomplete, say so):**
> 

**Please give hard NEGATIVES (correct answer = No) for these traps:**

1. **Report / notify Congress** — Congress and its committees are inside the
   federal government.
2. **Inter-agency consultation** — one federal agency/official consulting another.
3. **Litigation / jurisdiction** — venue, time limits on suits, jurisdiction
   language (vs. actually *granting* an outside party a right to sue).
4. **Applications / grants / votes** — applying for a benefit, grant, or license;
   ratification votes; elections.
5. **Keyword artifacts** — "participation"/"action" appearing in a name or
   boilerplate (e.g. "...Participation Agreement") with no real outside process.

**And the look-alike POSITIVES (correct answer = Yes):** advisory board/panel of
outside members · public comment period · public hearing · rulemaking open to the
public · an outside party's right to sue a decision.

*(Paste your Q1 cards below.)*


**Other Q1 outliers you remember arguing about:**

---

# Q6 — "6. Does this section implicate physical construction?"  *(Yes / No / Unsure)*

**Rule the model currently uses:** Construction = building, repairing,
maintaining, or deconstructing anything **anchored to land** (highways, bridges,
pipelines, dams, buildings).
**Includes:** repairs/maintenance · "minor construction" · money authorised for
construction (even if unspent) · exclusions from construction funding · claims
arising from construction · environmental restoration · weatherization.
**Excludes:** planes/ships/cars/rockets and other conveyances · research/planning
that *might* lead to construction · cybersecurity infrastructure · establishing
labs/programs (unless clearly building a physical site) · naming buildings · the
verb "construe".

**Rule corrections (optional):**
> 

**Please give examples for these buckets:**

- **Yes** — especially the non-obvious ones: repair/maintenance, funds authorised
  but unspent, environmental restoration, weatherization.
- **No, but tempting** — conveyances (ships/aircraft), R&D or planning that comes
  *before* construction, naming a building, the word "construe".
- **Unsure** — borderline cases where you genuinely couldn't tell if it counts as
  physical construction. Note what made it borderline.

*(Paste your Q6 cards below.)*


**Other Q6 outliers you remember arguing about:**

---

## Two quick questions back to us (please answer at the top of your reply)

1. **The ~20% that need context:** roughly, is that context usually *within the
   document* (the section heading, the law's title, a neighboring section) or
   *outside knowledge* you bring as an expert? One or two concrete examples would
   help us decide what to feed the model.
2. Anything about Q1 or Q6 you find genuinely ambiguous, or wish the coding sheet
   defined more tightly? That's exactly what we want to capture.
