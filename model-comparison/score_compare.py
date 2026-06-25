"""Score the 3-model comparison: each model's collated predictions vs SME gold,
per-volume (Vol 95 / Vol 133) AND pooled (1,200 rows).

Reuses the metric functions in eval/scorecard.py (binary_metrics, multilabel_metrics,
norm_bin, norm_multi). Columns are resolved by their SME question NUMBER prefix
("1." … "6.") rather than exact name, because the two gold files use slightly
different Q4 wording. Conditional questions (Q2/Q3/Q4/Q5) are scored only on the
gold-Q1=yes rows, exactly as the single-model scorecard does.

Emits:
  model-comparison/comparison.json   (machine-readable, drives the dashboard)
  model-comparison/comparison.md     (human-readable report)

Re-runnable any time — scores whatever collated files exist, so it works on
partial data while the runs are still in progress.

Usage:  python model-comparison/score_compare.py
"""
from __future__ import annotations

import json
import math
import sys
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
PIPE = ROOT.parent
sys.path.insert(0, str(PIPE / "eval"))
from scorecard import norm_bin, norm_multi, binary_metrics, multilabel_metrics  # noqa: E402

MODELS = {"opus": "claude-opus-4-8", "sonnet": "claude-sonnet-4-6", "haiku": "claude-haiku-4-5"}
GOLD = {"vol95": PIPE / "input" / "gold-labels" / "vol-95-gold.csv",
        "vol133": PIPE / "input" / "gold-labels" / "vol-133-gold.csv"}
# logical question -> (label, SME number prefix, kind, applicability)
QUESTIONS = [
    ("Q1", "Participation", "1", "binary", "always"),
    ("Q6", "Physical construction", "6", "binary", "always"),
    ("Q3", "Before an executive agency", "2", "binary", "cond"),
    ("Q2", "Prohibits participation", "3", "binary", "cond"),
    ("Q4", "From whom", "4", "multi", "cond"),
    ("Q5", "Mechanism", "5", "multi", "cond"),
]


def jnull(x):
    return None if (isinstance(x, float) and math.isnan(x)) else x


def find_col(cols, num):
    for c in cols:
        if str(c).strip().startswith(f"{num}. "):
            return c
    return None


def derived(m):
    """add FNR / FPR / specificity to a binary_metrics dict (json-safe)."""
    tp, fp, fn, tn = m["tp"], m["fp"], m["fn"], m["tn"]
    pos, neg = tp + fn, fp + tn
    m = {k: jnull(v) for k, v in m.items()}
    m["fnr"] = (fn / pos) if pos else None
    m["fpr"] = (fp / neg) if neg else None
    m["specificity"] = (tn / neg) if neg else None
    return m


def normalized_lists(mkey, volkey):
    """Return per-question normalized (gold, pred) lists for one (model, volume),
    or None if that collated file isn't present yet."""
    agent_path = ROOT / "collated" / f"{mkey}_{volkey}.xlsx"
    if not agent_path.exists():
        return None
    agent = pd.read_excel(agent_path, engine="openpyxl", dtype=str).fillna("")
    gold = pd.read_csv(GOLD[volkey], encoding="utf-8-sig", dtype=str, keep_default_na=False)
    agent = agent.drop_duplicates("UniqueKey").set_index("UniqueKey")
    gold = gold.drop_duplicates("UniqueKey").set_index("UniqueKey")
    keys = [k for k in agent.index if k in gold.index]
    out = {"n_joined": len(keys)}
    gq1_col_g = find_col(gold.columns, "1")
    gold_q1 = gold.loc[keys, gq1_col_g].map(norm_bin).tolist()
    cond = [i for i, v in enumerate(gold_q1) if v == "yes"]
    out["gold_q1_yes"] = len(cond)
    for qid, _lbl, num, kind, appl in QUESTIONS:
        ac = find_col(agent.columns, num)
        gc = find_col(gold.columns, num)
        if ac is None or gc is None:
            out[qid] = None
            continue
        norm = norm_bin if kind == "binary" else norm_multi
        g_all = gold.loc[keys, gc].map(norm).tolist()
        a_all = agent.loc[keys, ac].map(norm).tolist()
        if appl == "cond":
            g = [g_all[i] for i in cond]
            a = [a_all[i] for i in cond]
        else:
            g, a = g_all, a_all
        out[qid] = {"kind": kind, "gold": g, "pred": a}
    return out


def metrics_from_lists(qlists):
    """qlists: dict qid -> {kind,gold,pred} (or None). Returns metrics per question."""
    res = {"binary": {}, "multi": {}}
    for qid, _lbl, _num, kind, _appl in QUESTIONS:
        ql = qlists.get(qid)
        if not ql:
            continue
        if kind == "binary":
            res["binary"][qid] = derived(binary_metrics(ql["gold"], ql["pred"]))
        else:
            res["multi"][qid] = {k: jnull(v) for k, v in
                                 multilabel_metrics(ql["gold"], ql["pred"]).items()}
    return res


def main():
    data = {"generated": str(date.today()), "model_ids": MODELS,
            "models": list(MODELS), "scopes": ["vol95", "vol133", "pooled"],
            "questions": [{"id": q, "label": l, "kind": k, "appl": a}
                          for q, l, _n, k, a in QUESTIONS],
            "coverage": {}, "metrics": {}}
    for mkey in MODELS:
        per_vol = {v: normalized_lists(mkey, v) for v in ("vol95", "vol133")}
        data["coverage"][mkey] = {v: (per_vol[v]["n_joined"] if per_vol[v] else 0)
                                  for v in ("vol95", "vol133")}
        data["metrics"][mkey] = {}
        for v in ("vol95", "vol133"):
            if per_vol[v]:
                data["metrics"][mkey][v] = metrics_from_lists(per_vol[v])
        # pooled = concatenate per-question lists across both volumes
        if per_vol["vol95"] and per_vol["vol133"]:
            pooled = {}
            for qid, _l, _n, kind, _a in QUESTIONS:
                a, b = per_vol["vol95"].get(qid), per_vol["vol133"].get(qid)
                if a and b:
                    pooled[qid] = {"kind": kind, "gold": a["gold"] + b["gold"],
                                   "pred": a["pred"] + b["pred"]}
            data["metrics"][mkey]["pooled"] = metrics_from_lists(pooled)

    (ROOT / "comparison.json").write_text(json.dumps(data, indent=1))
    (ROOT / "comparison.js").write_text("window.CMP_DATA = " + json.dumps(data) + ";\n")
    write_report(data)
    print("Wrote comparison.json + comparison.js + comparison.md")
    # quick console coverage
    print("\ncoverage (joined rows):")
    for m in MODELS:
        print(f"  {m:<7} vol95={data['coverage'][m]['vol95']:>3}  vol133={data['coverage'][m]['vol133']:>3}")


def _f(x, dp=3):
    return "—" if x is None else (f"{x:.{dp}f}" if isinstance(x, float) else str(x))


def write_report(data):
    L = ["# Three-model comparison — zero-shot baseline\n",
         f"_Generated {data['generated']}. Models: "
         + ", ".join(f"{k} (`{v}`)" for k, v in data["model_ids"].items()) + "._\n",
         "Scored against SME gold, matched on UniqueKey. Conditional questions "
         "(Q2/Q3/Q4/Q5) scored only on gold-Q1=yes rows.\n"]
    scope_lbl = {"vol95": "Vol 95", "vol133": "Vol 133", "pooled": "Pooled (1,200)"}
    bin_qs = [(q, l) for q, l, _n, k, _a in QUESTIONS if k == "binary"]
    multi_qs = [(q, l) for q, l, _n, k, _a in QUESTIONS if k == "multi"]
    for scope in data["scopes"]:
        L.append(f"\n## {scope_lbl[scope]}\n")
        # binary: one block per question, models as rows
        for qid, lbl in bin_qs:
            L += [f"### {qid} — {lbl} (binary)\n",
                  "| Model | n | TP | FP | FN | TN | Precision | Recall | F1 | FNR | FPR | Specificity | Kappa | Accuracy |",
                  "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
            for m in data["models"]:
                mm = data["metrics"].get(m, {}).get(scope, {}).get("binary", {}).get(qid)
                if not mm:
                    L.append(f"| {m} | — | | | | | | | | | | | | |"); continue
                L.append(f"| {m} | {mm['n']} | {mm['tp']} | {mm['fp']} | {mm['fn']} | {mm['tn']} | "
                         f"{_f(mm['precision'])} | {_f(mm['recall'])} | {_f(mm['f1'])} | {_f(mm['fnr'])} | "
                         f"{_f(mm['fpr'])} | {_f(mm['specificity'])} | {_f(mm['kappa'])} | {_f(mm['accuracy'])} |")
            L.append("")
        # multi-label: one block per question
        for qid, lbl in multi_qs:
            L += [f"### {qid} — {lbl} (multi-label)\n",
                  "| Model | n | Micro-P | Micro-R | Micro-F1 | Mean Jaccard | Exact match |",
                  "|---|--:|--:|--:|--:|--:|--:|"]
            for m in data["models"]:
                mm = data["metrics"].get(m, {}).get(scope, {}).get("multi", {}).get(qid)
                if not mm:
                    L.append(f"| {m} | — | | | | | |"); continue
                L.append(f"| {m} | {mm['n']} | {_f(mm['micro_precision'])} | {_f(mm['micro_recall'])} | "
                         f"{_f(mm['micro_f1'])} | {_f(mm['mean_jaccard'])} | {_f(mm['exact_match'])} |")
            L.append("")
    (ROOT / "comparison.md").write_text("\n".join(L))


if __name__ == "__main__":
    main()
