"""Read the published volume Excel; write the labelled Excel matching the
SME coding-sheet schema (43 columns; Q8 dropped).

Column schema produced (matching the SME sheets):
    Identity (1-6):   UniqueKey, KeyVersion, OriginalOrder, EntryType, Selection, Order
    Vol meta (7-9):   VolumeNumber, Congress, Session
    Law meta (10-13): LawIdentifier, LawType, LawTitle, approvedDate
    Hierarchy (14-20): Division, Title, SubTitle, Chapter, SubChapter, SectionNumber, SectionName
    Headings (21-23): DivisionHeadingLevel1, DivisionHeadingLevel2, DivisionHeadingLevel3
    Body (24):        Text
    Agencies (25-26): Agencies_Row, Agencies_Law
    Q6 (27-28):       Q6 + 6a
    Q7 (29-30):       Q7 + 7a
    Q1 (31-32):       Q1 + 1a
    Q2 (33-34):       Q2 + 2a
    Q3 (35-36):       Q3 + 3a
    Q4 (37-39):       Q4 + 4a (other) + 4b (text)
    Q5 (40-42):       Q5 + 5a (other) + 5b (text)
    Notes (43):       agent's overall notes (skip reasons, ambiguity flags)
"""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Iterable

import pandas as pd

from .labeller import RowLabels, QuestionAnswer

logger = logging.getLogger(__name__)

# The exact column order in the labelled output (43 cols; Q8 excluded).
OUTPUT_COLUMNS = [
    "UniqueKey",
    "KeyVersion",
    "OriginalOrder",
    "EntryType",
    "Selection",
    "Order",
    "VolumeNumber",
    "Congress",
    "Session",
    "LawIdentifier",
    "LawType",
    "LawTitle",
    "approvedDate",
    "Division",
    "Title",
    "SubTitle",
    "Chapter",
    "SubChapter",
    "SectionNumber",
    "SectionName",
    "DivisionHeadingLevel1",
    "DivisionHeadingLevel2",
    "DivisionHeadingLevel3",
    "Text",
    "Agencies_Row",
    "Agencies_Law",
    # Q7 (report to Congress) removed from the pipeline.
    # Each question now carries a dedicated Justification column (agent-only,
    # beyond the SME gold schema), populated only for positive answers.
    "6. Does this section implicate physical construction? ANSWER FOR ALL SECTIONS!",
    "6a. Copy Relevant Text",
    "6b. Justification",
    "1. Does this implicate participation?",
    "1(a). Copy relevant participation text here",
    "1(b). Justification",
    "2. Does this participation occur in front of an executive agency?",
    "2(a). Any notes on 2.",
    "2(b). Justification",
    "3. Does this section prohibit participation?",
    "3(a). Copy text that prohibits this.",
    "3(b). Justification",
    "4. From whom does section request or require participation?",
    '4(a). Participant if "other" in Q4',
    "4b. Copy Relevant Text",
    "4c. Justification",
    "5. What is the mechanism for participation?",
    '5(a). Participation method if "other" for Q5',
    "5b. Copy Relevant Text",
    "5c. Justification",
    "Notes",
]

# Columns the labeller fills (mapping question id -> output column name).
ANSWER_COL_BY_QUESTION = {
    "Q1": "1. Does this implicate participation?",
    "Q2": "3. Does this section prohibit participation?",  # SME doc Q3 = our Q2 (prohibit)
    "Q3": "2. Does this participation occur in front of an executive agency?",  # SME Q2
    "Q4": "4. From whom does section request or require participation?",
    "Q5": "5. What is the mechanism for participation?",
    "Q6": "6. Does this section implicate physical construction? ANSWER FOR ALL SECTIONS!",
}
SPAN_COL_BY_QUESTION = {
    "Q1": "1(a). Copy relevant participation text here",
    "Q2": "3(a). Copy text that prohibits this.",
    "Q3": "2(a). Any notes on 2.",
    "Q4": "4b. Copy Relevant Text",
    "Q5": "5b. Copy Relevant Text",
    "Q6": "6a. Copy Relevant Text",
}
# Dedicated reasoning column per question (positives only).
JUSTIF_COL_BY_QUESTION = {
    "Q1": "1(b). Justification",
    "Q2": "3(b). Justification",
    "Q3": "2(b). Justification",
    "Q4": "4c. Justification",
    "Q5": "5c. Justification",
    "Q6": "6b. Justification",
}
OTHER_COL_BY_QUESTION = {
    "Q4": '4(a). Participant if "other" in Q4',
    "Q5": '5(a). Participation method if "other" for Q5',
}

# Volume metadata columns NOT in the published Excel but expected in the SME
# schema. We backfill them from the LawIdentifier / volume number.
_LAW_ID_RE = re.compile(r"Public Law\s+(\d+)\s*[-–—]\s*(\d+)")


def _enrich_volume_metadata(df: pd.DataFrame, volume: int, congress_hint: dict[int, str] | None = None) -> pd.DataFrame:
    """Add VolumeNumber + Congress + Session columns derived from the parser output."""
    df = df.copy()
    df["VolumeNumber"] = volume
    # Extract Congress from LawIdentifier ("Public Law 97-1" -> 97).
    def _cong(law_id: str) -> str:
        if not isinstance(law_id, str):
            return ""
        m = _LAW_ID_RE.search(law_id)
        return m.group(1) if m else ""
    df["Congress"] = df["LawIdentifier"].map(_cong)
    # Session: we don't have it directly; leave blank for v1. Operator can
    # populate later from a Congress -> (vol, session) lookup if needed.
    df["Session"] = ""
    return df


# ----------------------------- public API ------------------------------------

def load_published_volume(xlsx_path: str | Path) -> pd.DataFrame:
    """Load the published volume Excel (23 cols)."""
    df = pd.read_excel(str(xlsx_path), engine="openpyxl")
    logger.info("Loaded %d rows from %s", len(df), xlsx_path)
    return df


def select_rows(df: pd.DataFrame, limit: int | None = None, only_sections: bool = True) -> pd.DataFrame:
    """Select rows to label.

    By default keeps only EntryType == 'Section' (SMEs only label Sections, not
    Divisions). If `limit` is given, takes the first N matching rows.
    """
    if only_sections and "EntryType" in df.columns:
        df = df.loc[df["EntryType"] == "Section"].copy()
    if "Text" in df.columns:
        df = df.loc[df["Text"].notna()].copy()
    if limit is not None:
        df = df.head(limit).copy()
    return df


def _fill_row_answers(
    out_row: dict,
    answers: dict[str, QuestionAnswer],
) -> None:
    """Write the 7 answers into the row dict using SME-schema columns."""
    for qid, ans in answers.items():
        if qid not in ANSWER_COL_BY_QUESTION:
            continue  # e.g. a removed question (Q7) -- not in the schema
        label_col = ANSWER_COL_BY_QUESTION[qid]
        span_col = SPAN_COL_BY_QUESTION[qid]
        # Render label + decide whether this is a "positive" answer.
        is_multi = isinstance(ans.label, list)
        if is_multi:
            label_str = "; ".join(ans.label) if ans.label else ""
            positive = len(ans.label) > 0
        else:
            label_str = str(ans.label) if ans.label is not None else ""
            positive = label_str.strip().lower() == "yes"
        out_row[label_col] = label_str
        out_row[span_col] = ans.quoted_span
        # Justification: only for positive, non-skipped answers (blanks/No -> "").
        just_col = JUSTIF_COL_BY_QUESTION.get(qid)
        if just_col:
            out_row[just_col] = ans.justification if (positive and not ans.skipped) else ""
        # "other" descriptor column for Q4/Q5
        if qid in OTHER_COL_BY_QUESTION:
            other_col = OTHER_COL_BY_QUESTION[qid]
            other_text = ans.justification if (is_multi and "other" in ans.label) else ""
            out_row[other_col] = other_text


def build_labelled_dataframe(
    source_df: pd.DataFrame,
    row_labels: list[RowLabels],
    volume: int,
) -> pd.DataFrame:
    """Combine source rows + agent labels into the SME-schema 43-col DataFrame."""
    if len(source_df) != len(row_labels):
        raise ValueError(
            f"row count mismatch: {len(source_df)} source rows vs "
            f"{len(row_labels)} label results"
        )
    source = _enrich_volume_metadata(source_df.reset_index(drop=True), volume)
    out_rows = []
    for i, (_, src_row) in enumerate(source.iterrows()):
        out: dict = {}
        # Copy all source columns we need
        for col in OUTPUT_COLUMNS:
            out[col] = src_row[col] if col in source.columns else ""
        # Fill in the answer columns
        labels = row_labels[i]
        _fill_row_answers(out, labels.answers)
        # Notes column: capture any skip reasons + error
        notes_parts = []
        for qid, ans in labels.answers.items():
            if ans.skipped:
                notes_parts.append(f"{qid}: {ans.justification}")
        if labels.error:
            notes_parts.append(f"ERROR: {labels.error}")
        out["Notes"] = " | ".join(notes_parts)
        out_rows.append(out)
    return pd.DataFrame(out_rows, columns=OUTPUT_COLUMNS)


def write_labelled_excel(df: pd.DataFrame, out_path: str | Path) -> Path:
    """Write the labelled DataFrame to an Excel file (atomic write)."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(out_path.suffix + ".tmp")
    df.to_excel(tmp, index=False, engine="openpyxl")
    tmp.replace(out_path)
    logger.info("Wrote labelled Excel: %s (%d rows × %d cols)", out_path, len(df), len(df.columns))
    return out_path
