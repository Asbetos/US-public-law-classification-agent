"""Baseline scorecard: agent labels vs SME gold, joined on UniqueKey.

Increment-1 measurement spine. Reuses irr_analysis.irr_metrics (pure-numpy
Cohen's kappa) for the chance-corrected agreement coefficient; computes
precision/recall/F1/confusion directly.

Design points that matter for a FAIR score:
  * Join on UniqueKey (exact).
  * Normalize case + map blank/unsure -> missing.
  * Base rate of Q1=yes is ~2.3%, so accuracy is meaningless -> report
    positive-class precision/recall/F1 + Cohen's kappa.
  * Conditional questions (prohibit / exec-agency / from-whom / mechanism)
    are only coded by SMEs when Q1=yes, so they are scored ONLY on the
    gold-Q1=yes subset (else 586 trivial blanks inflate agreement).
  * Q1/Q6/Q7 reported overall AND Section-only (tests the drop-Division idea).

Run:
    python eval/scorecard.py --selftest          # validate the scorer
    python eval/scorecard.py \
        --agent output/vol-test-set-labelled.xlsx \
        --gold  input/vol-95-gold.csv \
        --out   output/scorecard_baseline
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import pandas as pd

_HERE = Path(__file__).resolve().parent
_IRR = _HERE.parent.parent / "irr_analysis"
sys.path.insert(0, str(_IRR))
try:
    from irr_metrics import cohen_kappa  # reuse (pure-numpy)
except Exception:  # pragma: no cover - fallback keeps the scorer self-contained
    def cohen_kappa(a, b):
        pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
        if not pairs:
            return math.nan
        cats = sorted({v for p in pairs for v in p})
        if len(cats) == 1:
            return math.nan
        idx = {c: i for i, c in enumerate(cats)}
        n, k = len(pairs), len(cats)
        t = [[0] * k for _ in range(k)]
        for x, y in pairs:
            t[idx[x]][idx[y]] += 1
        po = sum(t[i][i] for i in range(k)) / n
        ma = [sum(t[i]) / n for i in range(k)]
        mb = [sum(t[i][j] for i in range(k)) / n for j in range(k)]
        pe = sum(ma[i] * mb[i] for i in range(k))
        return math.nan if pe == 1 else (po - pe) / (1 - pe)

# ---- SME-schema column names (shared by gold csv and agent xlsx) ----
GOLD_Q1 = "1. Does this implicate participation?"
BINARY_ALL = {
    "Q1 participation": "1. Does this implicate participation?",
    "Q6 construction": "6. Does this section implicate physical construction? ANSWER FOR ALL SECTIONS!",
    # Q7 (report to Congress) removed from the pipeline; not scored.
}
BINARY_COND = {  # scored only where gold Q1=yes
    "Q3 exec-agency (cond.)": "2. Does this participation occur in front of an executive agency?",
    "Q2 prohibit (cond.)": "3. Does this section prohibit participation?",
}
MULTI_COND = {  # scored only where gold Q1=yes
    "Q4 from-whom (cond.)": "4. From whom does section request or require participation?",
    "Q5 mechanism (cond.)": "5. What is the mechanism for participation?",
}


def norm_bin(v):
    s = str(v).strip().lower()
    if s in ("yes", "y", "true"):
        return "yes"
    if s in ("no", "n", "false"):
        return "no"
    return None  # blank / unsure / nan -> missing


def norm_multi(v):
    s = str(v).strip().lower()
    if not s or s in ("nan", "(blank)"):
        return frozenset()
    parts = [p.strip() for chunk in s.split(";") for p in chunk.split(",")]
    return frozenset(p for p in parts if p)


def binary_metrics(gold, agent):
    """Positive class = 'yes'. Drops pairs where gold is missing."""
    pairs = [(g, a) for g, a in zip(gold, agent) if g is not None]
    n = len(pairs)
    tp = sum(1 for g, a in pairs if g == "yes" and a == "yes")
    fp = sum(1 for g, a in pairs if g == "no" and a == "yes")
    fn = sum(1 for g, a in pairs if g == "yes" and a == "no")
    tn = sum(1 for g, a in pairs if g == "no" and a == "no")
    prec = tp / (tp + fp) if (tp + fp) else math.nan
    rec = tp / (tp + fn) if (tp + fn) else math.nan
    f1 = (2 * prec * rec / (prec + rec)) if (prec and rec and not math.isnan(prec) and not math.isnan(rec) and (prec + rec)) else (0.0 if (tp + fp + fn) else math.nan)
    acc = (tp + tn) / n if n else math.nan
    # cohen_kappa (irr_metrics) needs clean string pairs; drop any missing
    # agent value and coerce to str so the category sort never sees None/float.
    kpairs = [(str(g), str(a)) for g, a in pairs if a is not None]
    ka = cohen_kappa([g for g, _ in kpairs], [a for _, a in kpairs]) if kpairs else math.nan
    return dict(n=n, tp=tp, fp=fp, fn=fn, tn=tn, precision=prec, recall=rec, f1=f1, accuracy=acc, kappa=ka, gold_pos=tp + fn, pred_pos=tp + fp)


def multilabel_metrics(gold_sets, pred_sets):
    """Micro P/R/F1 over label tokens + mean Jaccard + exact-match."""
    tp = fp = fn = 0
    jacc = []
    exact = 0
    for g, p in zip(gold_sets, pred_sets):
        tp += len(g & p); fp += len(p - g); fn += len(g - p)
        if g or p:
            jacc.append(len(g & p) / len(g | p))
        if g == p:
            exact += 1
    prec = tp / (tp + fp) if (tp + fp) else math.nan
    rec = tp / (tp + fn) if (tp + fn) else math.nan
    if not math.isnan(prec) and not math.isnan(rec) and (prec + rec) > 0:
        f1 = 2 * prec * rec / (prec + rec)
    else:
        f1 = 0.0 if (tp + fp + fn) else math.nan
    mj = sum(jacc) / len(jacc) if jacc else math.nan
    return dict(n=len(gold_sets), micro_precision=prec, micro_recall=rec, micro_f1=f1,
                mean_jaccard=mj, exact_match=exact / len(gold_sets) if gold_sets else math.nan)


def _fmt(x):
    return "  nan" if (isinstance(x, float) and math.isnan(x)) else (f"{x:.3f}" if isinstance(x, float) else str(x))


def run(agent_path, gold_path, out_prefix):
    agent = pd.read_excel(agent_path, engine="openpyxl", dtype=str).fillna("")
    gold = pd.read_csv(gold_path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    j = agent.merge(gold, on="UniqueKey", suffixes=("_agent", "_gold"))
    print(f"Joined {len(j)} rows on UniqueKey (agent={len(agent)}, gold={len(gold)})")

    gold_q1 = j[GOLD_Q1 + "_gold"].map(norm_bin)
    cond_mask = (gold_q1 == "yes")
    sec_mask = (j["EntryType_agent"] if "EntryType_agent" in j else j["EntryType"]) == "Section"

    lines = ["# Baseline scorecard — agent vs SME gold (vol-95)\n",
             f"Joined rows: {len(j)} | gold Q1=yes: {int(cond_mask.sum())} | Section rows: {int(sec_mask.sum())}\n",
             "## Binary questions (positive class = yes)\n",
             "| question | scope | n | gold+ | pred+ | TP | FP | FN | precision | recall | F1 | kappa |",
             "|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
    rows_out = []
    for name, col in BINARY_ALL.items():
        for scope, mask in (("all", pd.Series(True, index=j.index)), ("Section-only", sec_mask)):
            g = j.loc[mask, col + "_gold"].map(norm_bin).tolist()
            a = j.loc[mask, col + "_agent"].map(norm_bin).tolist()
            m = binary_metrics(g, a)
            lines.append(f"| {name} | {scope} | {m['n']} | {m['gold_pos']} | {m['pred_pos']} | {m['tp']} | {m['fp']} | {m['fn']} | {_fmt(m['precision'])} | {_fmt(m['recall'])} | {_fmt(m['f1'])} | {_fmt(m['kappa'])} |")
            rows_out.append(dict(question=name, scope=scope, **m))
    for name, col in BINARY_COND.items():
        g = j.loc[cond_mask, col + "_gold"].map(norm_bin).tolist()
        a = j.loc[cond_mask, col + "_agent"].map(norm_bin).tolist()
        m = binary_metrics(g, a)
        lines.append(f"| {name} | gold-Q1=yes | {m['n']} | {m['gold_pos']} | {m['pred_pos']} | {m['tp']} | {m['fp']} | {m['fn']} | {_fmt(m['precision'])} | {_fmt(m['recall'])} | {_fmt(m['f1'])} | {_fmt(m['kappa'])} |")
        rows_out.append(dict(question=name, scope="gold-Q1=yes", **m))

    lines += ["\n## Multi-label questions (scored on gold-Q1=yes subset)\n",
              "| question | n | micro-P | micro-R | micro-F1 | mean-Jaccard | exact |",
              "|---|--:|--:|--:|--:|--:|--:|"]
    for name, col in MULTI_COND.items():
        gs = j.loc[cond_mask, col + "_gold"].map(norm_multi).tolist()
        ps = j.loc[cond_mask, col + "_agent"].map(norm_multi).tolist()
        m = multilabel_metrics(gs, ps)
        lines.append(f"| {name} | {m['n']} | {_fmt(m['micro_precision'])} | {_fmt(m['micro_recall'])} | {_fmt(m['micro_f1'])} | {_fmt(m['mean_jaccard'])} | {_fmt(m['exact_match'])} |")

    # Q1 error table (the artifact that drives fixes)
    ga = j[GOLD_Q1 + "_gold"].map(norm_bin)
    aa = j[BINARY_ALL["Q1 participation"] + "_agent"].map(norm_bin)
    err = j[(ga != aa) & ga.notna()].copy()
    err["_gold_Q1"] = ga[(ga != aa) & ga.notna()]
    err["_agent_Q1"] = aa[(ga != aa) & ga.notna()]
    err["_type"] = err.apply(lambda r: "FP (agent yes, gold no)" if r["_agent_Q1"] == "yes" else "FN (agent no, gold yes)", axis=1)
    keep = ["UniqueKey", "Order_agent" if "Order_agent" in err else "Order", "EntryType_agent" if "EntryType_agent" in err else "EntryType",
            "SectionName_agent" if "SectionName_agent" in err else "SectionName", "_type", "1(a). Copy relevant participation text here_agent"]
    keep = [k for k in keep if k in err.columns]
    et = err[keep].copy()
    et["Text_head"] = err[("Text_agent" if "Text_agent" in err else "Text")].str.slice(0, 220)
    out_prefix = Path(out_prefix)
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    et.to_csv(out_prefix.with_name(out_prefix.name + "_Q1_errors.csv"), index=False)
    pd.DataFrame(rows_out).to_excel(out_prefix.with_name(out_prefix.name + ".xlsx"), index=False)
    md = "\n".join(lines) + f"\n\nQ1 disagreements: {len(err)} (FP={int((err['_type'].str.startswith('FP')).sum())}, FN={int((err['_type'].str.startswith('FN')).sum())}) -> {out_prefix.name}_Q1_errors.csv\n"
    out_prefix.with_suffix(".md").write_text(md)
    print(md)
    return md


def selftest():
    # 6 items, positive=yes. gold: y,y,y,n,n,n ; agent: y,n,y,y,n,n
    g = ["yes", "yes", "yes", "no", "no", "no"]
    a = ["yes", "no", "yes", "yes", "no", "no"]
    m = binary_metrics([norm_bin(x) for x in g], [norm_bin(x) for x in a])
    assert (m["tp"], m["fp"], m["fn"], m["tn"]) == (2, 1, 1, 2), m
    assert abs(m["precision"] - 2 / 3) < 1e-9 and abs(m["recall"] - 2 / 3) < 1e-9 and abs(m["f1"] - 2 / 3) < 1e-9, m
    # multilabel
    gs = [frozenset({"a", "b"}), frozenset({"c"})]
    ps = [frozenset({"a"}), frozenset({"c", "d"})]
    mm = multilabel_metrics(gs, ps)
    assert mm["micro_precision"] == 2 / 3 and mm["micro_recall"] == 2 / 3, mm  # tp=2(a,c) fp=1(d) fn=1(b)
    assert abs(mm["mean_jaccard"] - ((1 / 2 + 1 / 2) / 2)) < 1e-9, mm
    # normalization
    assert norm_bin("Yes") == "yes" and norm_bin("NO") == "no" and norm_bin("unsure") is None and norm_bin("") is None
    assert norm_multi("the public; tribes") == frozenset({"the public", "tribes"})
    print("SELFTEST PASSED")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--selftest", action="store_true")
    p.add_argument("--agent", type=Path)
    p.add_argument("--gold", type=Path)
    p.add_argument("--out", type=Path, default=Path("output/scorecard_baseline"))
    args = p.parse_args()
    if args.selftest:
        selftest()
    else:
        if not args.agent or not args.gold:
            p.error("--agent and --gold required (or use --selftest)")
        run(args.agent, args.gold, args.out)
