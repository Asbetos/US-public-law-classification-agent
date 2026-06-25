"""Per-row labeller: applies the 7-question conditional flow to one row's text.

Uses the claude-agent-sdk to make programmatic Claude calls without needing
an Anthropic API key (uses the operator's existing Claude Code auth).

Conditional flow:
    Q1 (always asked)
      |- "No"   -> defaults: Q2='No', Q3='No', Q4=[], Q5=[]
      |- "Yes"  -> ask Q2
                    |- "Yes"  -> defaults: Q3='No', Q4=[], Q5=[]
                    |- "No"   -> ask Q3, Q4, Q5
    Q6 (always asked)
    (Q7 report-to-Congress has been removed from the pipeline.)
"""
from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Any

import json
import re

try:
    from claude_agent_sdk import query, ClaudeAgentOptions
except ImportError as e:  # pragma: no cover - import-time guard
    raise ImportError(
        "claude-agent-sdk not installed. Run: "
        "source /home/G39248410/citizen_voice/venv/bin/activate && "
        "pip install claude-agent-sdk"
    ) from e

from .prompts import QUESTIONS, build_system_prompt, build_user_message
from .tool_schemas import SCHEMAS, Q4_LABELS, Q5_LABELS


_MULTILABEL = {"Q4": Q4_LABELS, "Q5": Q5_LABELS}


def _extract_json(text: str) -> dict | None:
    """Tolerant JSON extraction: direct, fenced, or first balanced {} block."""
    text = (text or "").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    m = re.search(r"```(?:json)?\s*(\{.+?\})\s*```", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    in_string = False
    escape = False
    for i in range(start, len(text)):
        ch = text[i]
        if escape:
            escape = False
            continue
        if ch == "\\":
            escape = True
            continue
        if ch == '"' and not in_string:
            in_string = True
            continue
        if ch == '"' and in_string:
            in_string = False
            continue
        if in_string:
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    return None
    return None


def _validate_label(question_id: str, label) -> Any:
    """Coerce / validate the label against the question's allowed set."""
    if question_id in _MULTILABEL:
        if not isinstance(label, list):
            # Tolerate strings like "the public; tribes"
            if isinstance(label, str):
                label = [s.strip() for s in re.split(r"[;,]", label) if s.strip()]
            else:
                label = []
        allowed = set(_MULTILABEL[question_id])
        return [l for l in label if l in allowed]
    # Binary
    if isinstance(label, str):
        s = label.strip().lower()
        if s in ("yes", "y", "true"):
            return "Yes"
        if s in ("no", "n", "false"):
            return "No"
    return None

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "claude-opus-4-8"  # latest Opus; switch via CLI flag
DEFAULT_MAX_TOKENS = 1024


@dataclass
class QuestionAnswer:
    label: Any                          # str (binary) | list[str] (multi)
    quoted_span: str
    justification: str
    skipped: bool = False               # True if the conditional flow defaulted

    def to_dict(self) -> dict:
        return {
            "label": self.label,
            "quoted_span": self.quoted_span,
            "justification": self.justification,
            "skipped": self.skipped,
        }


@dataclass
class RowLabels:
    """All 7 answers for one section row."""
    answers: dict[str, QuestionAnswer] = field(default_factory=dict)
    error: str | None = None            # set if the row hit an exception

    def to_flat_dict(self) -> dict:
        """Flatten into {Q1_label, Q1_quoted_span, ...} for Excel writing."""
        out: dict = {}
        for qid, ans in self.answers.items():
            label = ans.label
            if isinstance(label, list):
                label_str = "; ".join(label) if label else ""
            else:
                label_str = str(label)
            out[f"{qid}_label"] = label_str
            out[f"{qid}_quoted_span"] = ans.quoted_span
            out[f"{qid}_justification"] = ans.justification
            out[f"{qid}_skipped"] = ans.skipped
        if self.error:
            out["error"] = self.error
        return out


# --------------------------- Single-question call ----------------------------

async def _ask_one_question(
    question_id: str,
    section_text: str,
    model: str = DEFAULT_MODEL,
    max_tokens: int = DEFAULT_MAX_TOKENS,
) -> QuestionAnswer:
    """Send one question to Claude; parse the JSON-in-text response."""
    system_prompt = build_system_prompt(question_id)
    user_message = build_user_message(question_id, section_text)

    options = ClaudeAgentOptions(
        model=model,
        max_turns=1,
        system_prompt=system_prompt,
        # No Claude Code tools - pure text classification.
        allowed_tools=[],
        # Skip skill / hook / settings injection so the only system prompt is
        # ours. Without this, claude-agent-sdk preloads ~18k tokens of
        # superpowers + Claude Code context on EVERY call (~$0.10/call).
        setting_sources=[],
        # Block all permissions just in case - we don't need any tool calls.
        permission_mode="acceptEdits",
    )

    response_text_parts: list[str] = []
    served_model: str | None = None
    async for message in query(prompt=user_message, options=options):
        # Audit: capture the model the API reports as having served this call.
        sm = getattr(message, "model", None)
        if sm:
            served_model = sm
        # Only AssistantMessage carries the model's reply.
        if type(message).__name__ != "AssistantMessage":
            continue
        content = getattr(message, "content", None) or []
        if isinstance(content, str):
            response_text_parts.append(content)
            continue
        for block in content:
            # TextBlock has a .text attribute. Tool calls have .input.
            text = getattr(block, "text", None)
            if text:
                response_text_parts.append(text)
    # Audit trail: which model actually served this call. Per-call INFO (silent
    # at the run's WARNING level), plus a loud WARNING only if the served model
    # ever differs from what we requested. Guarded so it can never break labelling.
    try:
        logger.info("Q%s served by model=%s (requested=%s)", question_id, served_model, model)
        if served_model and not str(served_model).startswith(model):
            logger.warning("MODEL MISMATCH: Q%s requested=%s but served=%s",
                           question_id, model, served_model)
    except Exception:
        pass

    raw = "\n".join(response_text_parts).strip()
    if not raw:
        raise ValueError(f"Question {question_id}: empty response from model.")

    parsed = _extract_json(raw)
    if parsed is None:
        raise ValueError(
            f"Question {question_id}: could not extract JSON from response. "
            f"Raw: {raw[:300]!r}"
        )

    label = _validate_label(question_id, parsed.get("label"))
    if label is None:
        raise ValueError(
            f"Question {question_id}: invalid label {parsed.get('label')!r}; "
            f"allowed: {('Yes/No' if question_id not in _MULTILABEL else _MULTILABEL[question_id])}"
        )
    return QuestionAnswer(
        label=label,
        quoted_span=str(parsed.get("quoted_span", ""))[:500],
        # 2-4 sentence reasoning paragraph (distinct from the verbatim span).
        justification=str(parsed.get("justification", ""))[:1500],
        skipped=False,
    )


# --------------------------- Conditional flow --------------------------------

def _default_answer(label_default: Any, reason: str) -> QuestionAnswer:
    return QuestionAnswer(
        label=label_default,
        quoted_span="",
        justification=f"Skipped: {reason}",
        skipped=True,
    )


async def label_row(
    section_text: str,
    *,
    model: str = DEFAULT_MODEL,
) -> RowLabels:
    """Apply the 7-question conditional flow to one row's text.

    Returns a RowLabels dataclass with one QuestionAnswer per question. Skipped
    questions get a default QuestionAnswer with skipped=True.
    """
    row = RowLabels()
    try:
        # Q1 always asked.
        row.answers["Q1"] = await _ask_one_question("Q1", section_text, model=model)
        q1_yes = row.answers["Q1"].label == "Yes"

        # Q2 asked only if Q1 == Yes.
        if q1_yes:
            row.answers["Q2"] = await _ask_one_question("Q2", section_text, model=model)
            q2_no = row.answers["Q2"].label == "No"
        else:
            row.answers["Q2"] = _default_answer("No", "Q1='No' (no participation to prohibit)")
            q2_no = False

        # Q3, Q4, Q5 asked only if Q1 == Yes AND Q2 == No.
        if q1_yes and q2_no:
            row.answers["Q3"] = await _ask_one_question("Q3", section_text, model=model)
            row.answers["Q4"] = await _ask_one_question("Q4", section_text, model=model)
            row.answers["Q5"] = await _ask_one_question("Q5", section_text, model=model)
        else:
            reason_q345 = (
                "Q1='No'" if not q1_yes
                else "Q2='Yes' (participation is prohibited)"
            )
            row.answers["Q3"] = _default_answer("No", reason_q345)
            row.answers["Q4"] = _default_answer([], reason_q345)
            row.answers["Q5"] = _default_answer([], reason_q345)

        # Q6 always asked, independent of Q1/Q2. (Q7 removed from the pipeline.)
        row.answers["Q6"] = await _ask_one_question("Q6", section_text, model=model)
    except Exception as e:  # pragma: no cover - surfaces in row.error
        logger.exception("label_row failed: %s", e)
        row.error = str(e)
    return row


def label_row_sync(section_text: str, *, model: str = DEFAULT_MODEL) -> RowLabels:
    """Synchronous wrapper around label_row for callers outside an event loop."""
    return asyncio.run(label_row(section_text, model=model))
