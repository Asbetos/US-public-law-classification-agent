"""Shared metric computation for the dashboard.

Joins an agent prediction frame to the SME gold on UniqueKey and computes
per-question metrics, reusing the primitives in eval/scorecard.py so the
dashboard and the CLI scorecard never diverge. Q1-Q6 only (Q7 removed).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

_BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_BASE / "eval"))
import scorecard as SC  # noqa: E402  (binary_metrics, multilabel_metrics, norm_bin, norm_multi, column maps)

GOLD_Q1 = SC.GOLD_Q1


def load_gold(path) -> pd.DataFrame:
    return pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False)


def load_pred(path) -> pd.DataFrame:
    return pd.read_excel(path, engine="openpyxl", dtype=str).fillna("")


def join(agent: pd.DataFrame, gold: pd.DataFrame) -> pd.DataFrame:
    return agent.merge(gold, on="UniqueKey", suffixes=("_agent", "_gold"))


def compute(agent: pd.DataFrame, gold: pd.DataFrame, section_only: bool = False) -> dict:
    """Return {question_name: metrics_dict} for binary + multi questions."""
    j = join(agent, gold)
    if section_only:
        et = j["EntryType_agent"] if "EntryType_agent" in j else j["EntryType"]
        j = j[et == "Section"]
    gold_q1 = j[GOLD_Q1 + "_gold"].map(SC.norm_bin)
    cond = (gold_q1 == "yes")
    out = {}
    for name, col in SC.BINARY_ALL.items():
        g = j[col + "_gold"].map(SC.norm_bin).tolist()
        a = j[col + "_agent"].map(SC.norm_bin).tolist()
        out[name] = {"kind": "binary", **SC.binary_metrics(g, a)}
    for name, col in SC.BINARY_COND.items():
        g = j.loc[cond, col + "_gold"].map(SC.norm_bin).tolist()
        a = j.loc[cond, col + "_agent"].map(SC.norm_bin).tolist()
        out[name] = {"kind": "binary", **SC.binary_metrics(g, a)}
    for name, col in SC.MULTI_COND.items():
        gs = j.loc[cond, col + "_gold"].map(SC.norm_multi).tolist()
        ps = j.loc[cond, col + "_agent"].map(SC.norm_multi).tolist()
        out[name] = {"kind": "multi", **SC.multilabel_metrics(gs, ps)}
    out["_n"] = len(j)
    out["_gold_q1_yes"] = int(cond.sum())
    return out


def q1_errors(agent: pd.DataFrame, gold: pd.DataFrame) -> pd.DataFrame:
    """Rows where agent Q1 != gold Q1 (FP/FN), with Text + span for inspection."""
    j = join(agent, gold)
    g = j[GOLD_Q1 + "_gold"].map(SC.norm_bin)
    a = j[SC.BINARY_ALL["Q1 participation"] + "_agent"].map(SC.norm_bin)
    mask = (g != a) & g.notna()
    e = j[mask].copy()
    e["gold_Q1"] = g[mask]
    e["agent_Q1"] = a[mask]
    e["error_type"] = e.apply(lambda r: "False Positive" if r["agent_Q1"] == "yes" else "False Negative", axis=1)
    def pick(df, *cands):
        for c in cands:
            if c in df.columns:
                return c
        return None
    cols = {
        "Order": pick(e, "Order_agent", "Order"),
        "EntryType": pick(e, "EntryType_agent", "EntryType"),
        "SectionName": pick(e, "SectionName_agent", "SectionName"),
        "Text": pick(e, "Text_agent", "Text"),
    }
    res = pd.DataFrame({k: e[v] for k, v in cols.items() if v})
    res["error_type"] = e["error_type"].values
    res["agent_span"] = e.get("1(a). Copy relevant participation text here_agent", "")
    return res
