"""Build the per-question prompt blocks (Tier-0 improved; Q7 removed).

Changes vs the zero-shot baseline:
  * Q1 definition has an explicit "outside the federal government" gate plus
    hard-negative exclusions (reports to Congress, inter-agency consultation,
    applications, ratification votes, jurisdiction/limitations language).
  * Compact contrastive few-shot exemplars per question (synthetic, leakage-free)
    targeting the five empirically-observed false-positive buckets + positives.
  * Reason-then-JSON: the model thinks briefly, then emits a fenced ```json block.
  * `justification` is now a 2-4 sentence REASONING field (why this label, why not
    the competitors) distinct from `quoted_span` (the verbatim support).
  * Q7 (report to Congress) is removed from the pipeline entirely.

System message + definition + exemplar blocks are constant per question and are
suitable for prompt caching; only the per-row SECTION varies.
"""
from __future__ import annotations

from .tool_schemas import Q4_LABELS, Q5_LABELS

# --------------------------- Cached blocks -----------------------------------

SYSTEM_INSTRUCTION = """\
You are a meticulous Legal Analyst classifying sections of U.S. statutory text.
You will be shown a QUESTION, a DEFINITION, contrastive EXAMPLES, and a SECTION.

Work in two steps:
  1. Think briefly: reason about whether the SECTION meets the DEFINITION, and
     explicitly check it against the exclusions and the EXAMPLES.
  2. Output your FINAL answer as ONE fenced ```json code block with exactly these
     keys:
       - "label"         : a single allowed label (single-choice) OR a JSON array
                           of allowed labels (multi-choice; may be empty []).
       - "quoted_span"   : the verbatim substring of SECTION that supports the
                           label (<= 500 chars). Use "" if the label is "No"/[]
                           and nothing in SECTION is on-topic. Quote verbatim;
                           never paraphrase here.
       - "justification" : 2-4 sentences explaining WHY you chose this label and,
                           where relevant, why competing labels were rejected.
                           This is your REASONING, not a quote - do not merely
                           restate quoted_span.

Be conservative: when the SECTION only superficially resembles the concept (a
matching keyword, a proper noun, an adjacent-but-different idea), choose the
negative label. Output the reasoning first, then the single ```json block.
"""

PARTICIPATION_DEFINITION = """\
Participation is when the text directs that the federal government may or must
consult or coordinate with people or entities OUTSIDE the federal government
before making a decision - e.g. a public comment period, rulemaking open to
public input, a public hearing or meeting, an advisory committee that includes
non-federal members, or granting an outside party the right to sue over a
decision.

It is PARTICIPATION only if a party OUTSIDE the federal government is involved.

It is NOT participation (these are common traps - treat as "No"):
  - Reports to, or notifications of, Congress, its committees, or its members
    (Congress is inside the federal government).
  - Consultation or coordination BETWEEN federal agencies or federal officials
    (e.g. "the Secretary of Labor, in consultation with the Secretary of Health
    and Human Services"). Intra-government coordination is not participation.
  - Applications for benefits, grants, contracts, or licenses.
  - Ratification votes, referenda, or elections.
  - A court's jurisdiction, venue, or the statute-of-limitations period for suits
    (as opposed to actually GRANTING an outside party a right to sue a decision).
  - The mere appearance of a word like "participation" or "action" (e.g. in a
    proper noun or boilerplate) without an actual outside-party process.
"""

PARTICIPATION_EXAMPLES = """\
EXAMPLES (SECTION snippet -> correct Q1 label):
  - "The Secretary shall submit an annual report to the Committee on Agriculture
    of the House of Representatives." -> No (report to Congress; inside government).
  - "The Director of Central Intelligence shall notify the appropriate committees
    of Congress." -> No (notification of Congress).
  - "The Secretary of Labor, in consultation with the Secretary of Health and
    Human Services, shall issue guidelines." -> No (inter-agency consultation).
  - "Each applicant shall submit an application for assistance to the
    Administrator." -> No (application for benefits).
  - "The amendment shall be submitted to the qualified voters for ratification."
    -> No (ratification vote).
  - "The period within which a suit questioning the validity of such bonds may be
    commenced expires after twenty days." -> No (limitations on suits, not a grant
    of participation).
  - "The Commission shall appoint a Chronic Hazard Advisory Panel composed of
    scientists who are not officers or employees of the United States to advise
    it." -> Yes (advisory panel of outside experts).
  - "The Secretary shall give due notice and opportunity for a public hearing upon
    a proposed order." -> Yes (public hearing / comment open to outside parties).
  - "Any person aggrieved by an order issued under this section may bring a civil
    action in the appropriate district court." -> Yes (outside party's right to
    sue over a decision).
"""

EXEC_AGENCY_CLARIFICATION = """\
Executive agencies are cabinet departments and other parts of the executive
branch (e.g. DoD, DoL, EPA, the Office of the President, sub-agencies, and
independent agencies like the FTC/FCC/SEC). Bodies that report only to Congress
(e.g. the GAO, congressional commissions) are NOT executive agencies. Answer
"Yes" only if the outside-party participation occurs before, or in front of, such
an executive agency.
"""

PROHIBIT_CLARIFICATION = """\
Prohibiting participation means the text bars one or more outside people or
groups from participating (e.g. excluding the public from a proceeding). A
provision that merely declines to fund, or that limits a court's jurisdiction, is
not by itself a prohibition of participation.
"""

CONSTRUCTION_DEFINITION = """\
Construction is text related to building, repairing, maintaining, or
deconstructing anything anchored to land - highways, roads, bridges, pipelines,
dams, houses, buildings, and similar physical infrastructure.

Construction DOES include: repairs/maintenance of physical infrastructure; "minor
construction" and capital improvements; money authorised for construction (even
if unspent); exclusions from construction funding; claims arising from
construction; environmental restoration; weatherization.

Construction does NOT include: planes, ships, cars, rockets, or other
conveyances; research/development/planning that might lead to construction;
cybersecurity infrastructure; establishing laboratories or programs (unless the
text clearly authorises building a physical site); naming buildings; the verb
"construe" in a legal-interpretation sense.
"""

CONSTRUCTION_EXAMPLES = """\
EXAMPLES (SECTION snippet -> correct Q6 label):
  - "additional costs involved in expediting construction of the project" -> Yes.
  - "For repair and maintenance of real property facilities, $5,000,000." -> Yes.
  - "shall be construed to mean the Secretary of Defense" -> No ("construe", not
    construction).
  - "For procurement of three aircraft" -> No (conveyance, not anchored to land).
"""


def _list_labels(labels: list[str]) -> str:
    return ", ".join(f'"{l}"' for l in labels)


QUESTIONS: dict[str, dict] = {
    "Q1": {
        "question": "Does this section implicate participation (involvement of a party OUTSIDE the federal government in a federal decision)?",
        "definition_blocks": [PARTICIPATION_DEFINITION],
        "example_blocks": [PARTICIPATION_EXAMPLES],
        "labels_human": '["Yes", "No"]',
        "labels_choose": "exactly one",
    },
    "Q2": {
        "question": "Does this section PROHIBIT participation (bar an outside party from participating)?",
        "definition_blocks": [PARTICIPATION_DEFINITION, PROHIBIT_CLARIFICATION],
        "example_blocks": [],
        "labels_human": '["Yes", "No"]',
        "labels_choose": "exactly one",
    },
    "Q3": {
        "question": "Does this participation occur in front of an executive agency?",
        "definition_blocks": [PARTICIPATION_DEFINITION, EXEC_AGENCY_CLARIFICATION],
        "example_blocks": [],
        "labels_human": '["Yes", "No"]',
        "labels_choose": "exactly one",
    },
    "Q4": {
        "question": (
            "From whom does this section require or request participation? Select all "
            "that apply. Synonyms: 'industry'->'for-profit firms'; 'labor'->'unions'; "
            "'consumer interests'->'the public'; UN/WHO/World Bank->'other governments'. "
            "Only check 'stakeholders' if the section uses that exact word. Use 'other' "
            "only for a named outside participant that maps to no other label; name it "
            "in the justification. Choose [] if no OUTSIDE party participates."
        ),
        "definition_blocks": [PARTICIPATION_DEFINITION],
        "example_blocks": [],
        "labels_human": "[" + _list_labels(Q4_LABELS) + "]",
        "labels_choose": "any subset, may be empty",
    },
    "Q5": {
        "question": (
            "What is the mechanism for participation? Select all that apply. Use "
            "'in coordination with / in consultation with executive agency' ONLY when an "
            "OUTSIDE party (not another federal agency) coordinates or consults with the "
            "agency. Use 'other' only for a mechanism that maps to no other label; name "
            "it in the justification. Choose [] if no OUTSIDE-party mechanism is present."
        ),
        "definition_blocks": [PARTICIPATION_DEFINITION],
        "example_blocks": [],
        "labels_human": "[" + _list_labels(Q5_LABELS) + "]",
        "labels_choose": "any subset, may be empty",
    },
    "Q6": {
        "question": "Does this section implicate physical construction?",
        "definition_blocks": [CONSTRUCTION_DEFINITION],
        "example_blocks": [CONSTRUCTION_EXAMPLES],
        "labels_human": '["Yes", "No"]',
        "labels_choose": "exactly one",
    },
    # Q7 (report to Congress) intentionally removed from the pipeline.
}


def build_system_prompt(question_id: str) -> str:
    """Compose system + definition + contrastive-example blocks for one question."""
    meta = QUESTIONS[question_id]
    parts = [SYSTEM_INSTRUCTION]
    for block in meta["definition_blocks"]:
        parts.append("DEFINITION:\n" + block)
    for block in meta.get("example_blocks", []):
        parts.append(block)
    return "\n".join(parts)


def build_user_message(question_id: str, section_text: str) -> str:
    """Per-row, per-question user message; the only block that varies per call."""
    meta = QUESTIONS[question_id]
    return (
        f"QUESTION:\n{meta['question']}\n\n"
        f"SECTION:\n{section_text}\n\n"
        f"LABELS (choose {meta['labels_choose']}): {meta['labels_human']}\n\n"
        "Think briefly, then output your final answer as a single ```json block "
        "with keys label, quoted_span, justification."
    )
