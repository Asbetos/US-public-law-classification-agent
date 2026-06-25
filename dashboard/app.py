"""Citizen Voice — participation classifier dashboard (2-tab, supervisor build).

Two tabs:
  1. Performance — the model's accuracy vs SME gold (Q1-Q6).
  2. Predictions — interactive browser over the model's labels.

The model shown is the Tier-0 pipeline output, presented to the supervisor as the
**Baseline model**.

Run / host:
    source /home/G39248410/citizen_voice/venv/bin/activate
    cd /home/G39248410/citizen_voice/Code/text-classification-pipeline
    streamlit run dashboard/app.py --server.address localhost --server.port 8501
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import metrics as M  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
GOLD = BASE / "input" / "vol-95-gold.csv"
MODEL = BASE / "output" / "vol-test-set-labelled-improved.xlsx"   # shown as "Baseline model"
MODEL_NAME = "Baseline model"

INK, SLATE, MUTED, LINE = "#0f172a", "#475569", "#94a3b8", "#e2e8f0"
ACCENT, GOOD, BAD, NEUTRAL = "#4f46e5", "#0f9d58", "#dc2626", "#cbd5e1"

st.set_page_config(page_title="Participation Classifier", page_icon="\U0001F4DC", layout="wide",
                   initial_sidebar_state="collapsed")

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
      html, body, .stApp, [class*="css"] { font-family:'Inter',-apple-system,sans-serif; }
      .stApp { background:#f7f8fb; }
      #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] { visibility:hidden; height:0; }
      .block-container { padding-top:1.1rem; padding-bottom:2rem; max-width:1280px; }
      h1,h2,h3 { color:#0f172a; letter-spacing:-0.015em; }
      .app-header { display:flex; align-items:center; justify-content:space-between;
        padding:22px 28px; border-radius:18px; margin-bottom:20px;
        background:linear-gradient(120deg,#0f172a 0%,#1e293b 55%,#312e81 130%); color:#fff;
        box-shadow:0 10px 30px rgba(15,23,42,.18); }
      .app-header .title { font-size:1.5rem; font-weight:800; margin:0; color:#fff; }
      .app-header .sub { color:#cbd5e1; font-size:.92rem; margin-top:3px; }
      .app-header .badges { text-align:right; }
      .badge { display:inline-block; background:rgba(255,255,255,.10); color:#e2e8f0;
        border:1px solid rgba(255,255,255,.18); padding:5px 12px; border-radius:999px;
        font-size:.78rem; font-weight:500; margin-left:6px; }
      .kpi { background:#fff; border:1px solid #e8ebf1; border-radius:16px; padding:18px 20px;
        box-shadow:0 1px 2px rgba(15,23,42,.04), 0 10px 26px rgba(15,23,42,.05); height:100%; }
      .kpi .label { color:#94a3b8; font-size:.74rem; font-weight:700; text-transform:uppercase; letter-spacing:.06em; }
      .kpi .value { color:#0f172a; font-size:2.1rem; font-weight:800; line-height:1.05; margin-top:8px; }
      .kpi .sub { color:#64748b; font-size:.82rem; margin-top:4px; }
      .stTabs [data-baseweb="tab-list"] { gap:10px; border-bottom:0; margin-bottom:6px; }
      .stTabs [data-baseweb="tab"] { height:46px; padding:0 22px; border-radius:12px; font-weight:600;
        background:#eef1f6; color:#475569; }
      .stTabs [aria-selected="true"] { background:#4f46e5 !important; color:#fff !important; }
      .note { color:#64748b; font-size:.9rem; }
      [data-testid="stDataFrame"] { border:1px solid #e8ebf1; border-radius:12px; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def _gold():
    return M.load_gold(GOLD)


@st.cache_data(show_spinner=False)
def _pred(p, mtime):
    return M.load_pred(p)


def fmt(x, pct=False):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    return f"{x*100:.0f}%" if pct else (f"{x:.3f}" if isinstance(x, float) else str(x))


def pro(fig, h=320, title=None):
    fig.update_layout(
        template="plotly_white", height=h, title=title,
        font=dict(family="Inter, sans-serif", size=13, color=INK),
        margin=dict(t=46 if title else 16, b=16, l=10, r=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        title_font=dict(size=15, color=INK),
    )
    fig.update_xaxes(showgrid=False, color=SLATE)
    fig.update_yaxes(gridcolor="#eef1f6", color=SLATE, zeroline=False)
    return fig


def kpi(col, label, value, sub=""):
    col.markdown(f"<div class='kpi'><div class='label'>{label}</div>"
                 f"<div class='value'>{value}</div><div class='sub'>{sub}</div></div>",
                 unsafe_allow_html=True)


# ----------------------------- load ------------------------------------------
gold = _gold()
if not MODEL.exists():
    st.error(f"Model predictions not found at {MODEL}.")
    st.stop()
pred = _pred(str(MODEL), MODEL.stat().st_mtime)

st.markdown(
    f"""
    <div class='app-header'>
      <div>
        <p class='title'>Public-participation classifier</p>
        <p class='sub'>{MODEL_NAME} · automated coding of U.S. Statutes at Large, Vol. 95 (97th Congress)</p>
      </div>
      <div class='badges'>
        <span class='badge'>{len(pred)} sections</span>
        <span class='badge'>scored vs SME gold</span>
        <span class='badge'>questions Q1–Q6</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_perf, tab_pred = st.tabs(["\U0001F4CA  Performance", "\U0001F50E  Predictions"])

# ======================== TAB 1 — PERFORMANCE ================================
with tab_perf:
    left, right = st.columns([3, 1.1])
    left.markdown("### Accuracy vs SME gold")
    section_only = right.toggle("Sections only", value=False,
                                help="Exclude the 193 Division line-items (appropriation rows SMEs don't code).")
    m = M.compute(pred, gold, section_only=section_only)
    q1, q6 = m["Q1 participation"], m["Q6 construction"]
    st.markdown(
        f"<span class='note'>{m['_n']} rows scored on UniqueKey · "
        f"{m['_gold_q1_yes']} are gold-positive for participation (base rate "
        f"{m['_gold_q1_yes']/max(m['_n'],1)*100:.1f}%, so we report precision/recall/F1/κ — not accuracy).</span>",
        unsafe_allow_html=True,
    )
    st.write("")

    # KPI row — the participation question (the hard one)
    c = st.columns(4)
    kpi(c[0], "Q1 · F1", fmt(q1["f1"]), f"Cohen κ {fmt(q1['kappa'])}")
    kpi(c[1], "Q1 · Precision", fmt(q1["precision"], pct=True), f"{q1['fp']} false positives")
    kpi(c[2], "Q1 · Recall", fmt(q1["recall"], pct=True), f"{q1['fn']} missed")
    kpi(c[3], "Q6 · F1 (construction)", fmt(q6["f1"]), f"Cohen κ {fmt(q6['kappa'])}")
    st.write("")

    # Confusion charts
    cc1, cc2 = st.columns(2)
    for col, q, name in [(cc1, q1, "Q1 · participation"), (cc2, q6, "Q6 · construction")]:
        fig = go.Figure(go.Bar(
            x=["True positive", "False positive", "False negative"],
            y=[q["tp"], q["fp"], q["fn"]],
            marker_color=[GOOD, BAD, NEUTRAL],
            text=[q["tp"], q["fp"], q["fn"]], textposition="outside",
            textfont=dict(size=14, color=INK)))
        col.plotly_chart(pro(fig, h=300, title=f"{name} — confusion vs gold"), width="stretch")

    # Per-question metrics table
    st.markdown("#### Per-question detail")
    binrows, multirows = [], []
    order = ["Q1 participation", "Q6 construction", "Q3 exec-agency (cond.)", "Q2 prohibit (cond.)"]
    for k in order:
        d = m.get(k, {})
        binrows.append(dict(Question=k, n=d.get("n"), TP=d.get("tp"), FP=d.get("fp"), FN=d.get("fn"),
                            Precision=fmt(d.get("precision")), Recall=fmt(d.get("recall")),
                            F1=fmt(d.get("f1")), **{"Cohen κ": fmt(d.get("kappa"))}))
    for k in ["Q4 from-whom (cond.)", "Q5 mechanism (cond.)"]:
        d = m.get(k, {})
        multirows.append(dict(Question=k, n=d.get("n"), **{"micro-P": fmt(d.get("micro_precision")),
                          "micro-R": fmt(d.get("micro_recall")), "micro-F1": fmt(d.get("micro_f1")),
                          "mean Jaccard": fmt(d.get("mean_jaccard")), "exact": fmt(d.get("exact_match"))}))
    st.dataframe(pd.DataFrame(binrows), width="stretch", hide_index=True)
    st.caption("Conditional questions (exec-agency, prohibit, from-whom, mechanism) are scored only on the "
               "gold-positive participation rows — so their n is small.")
    st.dataframe(pd.DataFrame(multirows), width="stretch", hide_index=True)

    # Calibration: predicted vs gold positive rate
    st.markdown("#### Label balance — predicted vs gold")
    cats = ["Q1 participation", "Q6 construction"]
    gold_rate = [m[k]["gold_pos"] / max(m[k]["n"], 1) for k in cats]
    pred_rate = [m[k]["pred_pos"] / max(m[k]["n"], 1) for k in cats]
    fig = go.Figure()
    fig.add_bar(name="Gold (SME)", x=["Q1", "Q6"], y=gold_rate, marker_color=INK)
    fig.add_bar(name=MODEL_NAME, x=["Q1", "Q6"], y=pred_rate, marker_color=ACCENT)
    fig.update_yaxes(tickformat=".0%")
    st.plotly_chart(pro(fig, h=300, title="Share of sections labelled 'Yes'"), width="stretch")


# ======================== TAB 2 — PREDICTIONS ================================
with tab_pred:
    st.markdown("### Browse predictions")
    j = M.join(pred, gold)
    q1_agent = j["1. Does this implicate participation?_agent"].map(M.SC.norm_bin)
    q1_gold = j[M.GOLD_Q1 + "_gold"].map(M.SC.norm_bin)
    j["_agree"] = (q1_agent == q1_gold)
    etc = "EntryType_agent" if "EntryType_agent" in j else "EntryType"
    snc = "SectionName_agent" if "SectionName_agent" in j else "SectionName"
    txc = "Text_agent" if "Text_agent" in j else "Text"
    oc = "Order_agent" if "Order_agent" in j else "Order"

    f1, f2, f3, f4 = st.columns([1, 1, 1, 2])
    et_f = f1.selectbox("Row type", ["All", "Section", "Division"])
    lab_f = f2.selectbox("Predicted Q1", ["All", "yes", "no"])
    agr_f = f3.selectbox("vs gold", ["All", "agree", "disagree"])
    q = f4.text_input("Search section name / text")

    view = j.copy()
    if et_f != "All":
        view = view[view[etc] == et_f]
    if lab_f != "All":
        view = view[q1_agent[view.index] == lab_f]
    if agr_f != "All":
        view = view[view["_agree"] == (agr_f == "agree")]
    if q:
        view = view[view[snc].str.contains(q, case=False, na=False) | view[txc].str.contains(q, case=False, na=False)]

    st.markdown(f"<span class='note'>{len(view)} of {len(j)} sections</span>", unsafe_allow_html=True)
    tbl = pd.DataFrame({
        "Order": view[oc], "Type": view[etc], "Section": view[snc],
        "Q1 (model)": q1_agent[view.index], "Q1 (gold)": q1_gold[view.index],
        "Match": view["_agree"].map({True: "✓", False: "✗"}),
        "Q6": view["6. Does this section implicate physical construction? ANSWER FOR ALL SECTIONS!_agent"].map(M.SC.norm_bin),
    })
    st.dataframe(tbl, width="stretch", hide_index=True, height=300)

    st.markdown("---")
    st.markdown("#### Section detail")
    if len(view):
        sel = st.selectbox("Section (by Order)", view[oc].astype(int).sort_values().tolist())
        r = view[view[oc].astype(int) == sel].iloc[0]
        st.markdown(f"**{r[snc] or '(untitled section)'}**  ·  {r[etc]}  ·  Order {sel}")
        with st.expander("Statutory text", expanded=True):
            st.write(r[txc])
        QS = [
            ("Q1 — participation", "1. Does this implicate participation?",
             "1(a). Copy relevant participation text here", "1(b). Justification"),
            ("Q2 — prohibits participation", "3. Does this section prohibit participation?",
             "3(a). Copy text that prohibits this.", "3(b). Justification"),
            ("Q3 — before an executive agency", "2. Does this participation occur in front of an executive agency?",
             "2(a). Any notes on 2.", "2(b). Justification"),
            ("Q4 — from whom", "4. From whom does section request or require participation?",
             "4b. Copy Relevant Text", "4c. Justification"),
            ("Q5 — mechanism", "5. What is the mechanism for participation?",
             "5b. Copy Relevant Text", "5c. Justification"),
            ("Q6 — physical construction", "6. Does this section implicate physical construction? ANSWER FOR ALL SECTIONS!",
             "6a. Copy Relevant Text", "6b. Justification"),
        ]
        for label, lc, sc, jc in QS:
            av = r.get(lc + "_agent", ""); gv = r.get(lc + "_gold", "")
            match = "" if not (av and gv) else (" ✓" if str(av).strip().lower() == str(gv).strip().lower() else " ✗")
            st.markdown(f"**{label}** — model: `{av or '—'}` · gold: `{gv or '—'}`{match}")
            span = r.get(sc + "_agent", "")
            just = r.get(jc + "_agent", r.get(jc, ""))
            if span:
                st.markdown(f"<span class='note'>verbatim span:</span> {span}", unsafe_allow_html=True)
            if just:
                st.markdown(f"<span class='note'>justification:</span> *{just}*", unsafe_allow_html=True)
            st.write("")
