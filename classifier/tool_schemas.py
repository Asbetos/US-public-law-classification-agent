"""Anthropic tool-use schemas for each of the 7 classification questions.

Each schema constrains the model's output to a structured object:
  - label: a string (binary Yes/No) OR a list of strings (multi-label Q4/Q5)
  - quoted_span: verbatim substring of SECTION the label was drawn from
  - justification: one-sentence explanation
"""
from __future__ import annotations

# Multi-label option lists (Q4 + Q5).
Q4_LABELS = [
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
    "other",
]

Q5_LABELS = [
    "advisory board, commission, or committee",
    "allow for private right of action",
    "allow for waiver of sovereign immunity",
    "in coordination with / in consultation with executive agency",
    "create or extend comment periods",
    "public hearing or meeting",
    "rulemaking",
    "other",
]


def _binary_schema() -> dict:
    """Tool schema for Yes/No questions (Q1, Q2, Q3, Q6, Q7)."""
    return {
        "name": "submit_label",
        "description": "Submit the binary label, supporting quoted span, and justification.",
        "input_schema": {
            "type": "object",
            "properties": {
                "label": {
                    "type": "string",
                    "enum": ["Yes", "No"],
                    "description": "Exactly 'Yes' or 'No'.",
                },
                "quoted_span": {
                    "type": "string",
                    "maxLength": 500,
                    "description": (
                        "Verbatim substring of SECTION that supports the label. "
                        "If the label is 'No' and nothing in SECTION is on-topic, "
                        "submit an empty string."
                    ),
                },
                "justification": {
                    "type": "string",
                    "maxLength": 300,
                    "description": "One-sentence explanation linking the quoted span to the label.",
                },
            },
            "required": ["label", "quoted_span", "justification"],
        },
    }


def _multilabel_schema(allowed_labels: list[str]) -> dict:
    """Tool schema for multi-label questions (Q4, Q5)."""
    return {
        "name": "submit_labels",
        "description": (
            "Submit the (possibly empty) subset of labels that apply, "
            "supporting quoted span, and justification."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "label": {
                    "type": "array",
                    "items": {"type": "string", "enum": allowed_labels},
                    "uniqueItems": True,
                    "description": "Any subset of the allowed labels; may be empty.",
                },
                "quoted_span": {
                    "type": "string",
                    "maxLength": 500,
                    "description": "Verbatim substring of SECTION supporting the chosen labels.",
                },
                "justification": {
                    "type": "string",
                    "maxLength": 300,
                    "description": "One-sentence explanation linking the quoted span to the labels.",
                },
            },
            "required": ["label", "quoted_span", "justification"],
        },
    }


# Schemas indexed by question id.
SCHEMAS: dict[str, dict] = {
    "Q1": _binary_schema(),
    "Q2": _binary_schema(),
    "Q3": _binary_schema(),
    "Q4": _multilabel_schema(Q4_LABELS),
    "Q5": _multilabel_schema(Q5_LABELS),
    "Q6": _binary_schema(),
    "Q7": _binary_schema(),
}
