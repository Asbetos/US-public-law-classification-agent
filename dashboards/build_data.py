"""Build the single shared data file all 10 themed dashboards consume.

Emits:
  dashboards/data.js   ->  window.DASH_DATA = { ... }   (self-contained, no fetch)
  dashboards/data.json ->  same payload (reference / re-use)

Payload: model metrics vs SME gold (overall + sections-only) and all 600
predictions with per-question model label, gold label, verbatim span, and
justification. Q1-Q6 (Q7 removed). The model is presented as the 'Baseline model'.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "dashboard"))
sys.path.insert(0, str(BASE / "eval"))
import metrics as M  # noqa: E402

MODEL = BASE / "output" / "vol-test-set-labelled-improved.xlsx"
GOLD = BASE / "input" / "vol-95-gold.csv"
MODEL_NAME = "Baseline model"

# question id -> (display, label col, span col, justification col, kind)
QMAP = [
    ("Q1", "Participation", "1. Does this implicate participation?",
     "1(a). Copy relevant participation text here", "1(b). Justification", "binary"),
    ("Q2", "Prohibits participation", "3. Does this section prohibit participation?",
     "3(a). Copy text that prohibits this.", "3(b). Justification", "binary"),
    ("Q3", "Before an executive agency", "2. Does this participation occur in front of an executive agency?",
     "2(a). Any notes on 2.", "2(b). Justification", "binary"),
    ("Q4", "From whom", "4. From whom does section request or require participation?",
     "4b. Copy Relevant Text", "4c. Justification", "multi"),
    ("Q5", "Mechanism", "5. What is the mechanism for participation?",
     "5b. Copy Relevant Text", "5c. Justification", "multi"),
    ("Q6", "Physical construction", "6. Does this section implicate physical construction? ANSWER FOR ALL SECTIONS!",
     "6a. Copy Relevant Text", "6b. Justification", "binary"),
]


def clean(o):
    if isinstance(o, float) and math.isnan(o):
        return None
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, list):
        return [clean(v) for v in o]
    return o


def norm(v):
    s = str(v).strip().lower()
    return "" if s in ("", "nan", "(blank)") else s


def main():
    gold = M.load_gold(GOLD)
    pred = M.load_pred(MODEL)
    j = pred.merge(gold, on="UniqueKey", suffixes=("_m", "_g"))

    metrics = {"overall": clean(M.compute(pred, gold)),
               "sections": clean(M.compute(pred, gold, section_only=True))}

    rows = []
    for _, r in j.iterrows():
        q = {}
        for qid, disp, lc, sc, jc, kind in QMAP:
            model = norm(r.get(lc + "_m", ""))
            goldv = norm(r.get(lc + "_g", ""))
            agree = None
            if model or goldv:
                if kind == "multi":
                    sm = {x.strip() for x in model.replace(",", ";").split(";") if x.strip()}
                    sg = {x.strip() for x in goldv.replace(",", ";").split(";") if x.strip()}
                    agree = (sm == sg)
                else:
                    agree = (model == goldv)
            q[qid] = {"model": r.get(lc + "_m", ""), "gold": r.get(lc + "_g", ""),
                      "span": r.get(sc + "_m", ""), "just": r.get(jc + "_m", ""), "agree": agree}
        rows.append({
            "order": int(r.get("Order_m", r.get("Order", 0)) or 0),
            "uniqueKey": r["UniqueKey"],
            "entryType": r.get("EntryType_m", r.get("EntryType", "")),
            "section": r.get("SectionName_m", r.get("SectionName", "")),
            "lawTitle": r.get("LawTitle_m", r.get("LawTitle", "")),
            "text": r.get("Text_m", r.get("Text", "")),
            "q": q,
            "agreeQ1": q["Q1"]["agree"],
        })
    rows.sort(key=lambda x: x["order"])

    payload = {
        "modelName": MODEL_NAME,
        "volume": "U.S. Statutes at Large, Vol. 95 (97th Congress)",
        "n": len(rows),
        "questions": [{"id": q[0], "label": q[1], "kind": q[5]} for q in QMAP],
        "metrics": metrics,
        "predictions": rows,
    }
    out_json = BASE / "dashboards" / "data.json"
    out_js = BASE / "dashboards" / "data.js"
    out_json.write_text(json.dumps(payload, ensure_ascii=False))
    out_js.write_text("window.DASH_DATA = " + json.dumps(payload, ensure_ascii=False) + ";\n")
    mb = out_js.stat().st_size / 1e6
    print(f"wrote {out_js} ({mb:.2f} MB) and {out_json}")
    print(f"predictions: {len(rows)} | Q1 yes(model): {sum(1 for r in rows if norm(r['q']['Q1']['model'])=='yes')}")
    print(f"metrics.overall Q1: {payload['metrics']['overall']['Q1 participation']['precision']}, "
          f"F1 {payload['metrics']['overall']['Q1 participation']['f1']}")


if __name__ == "__main__":
    main()
