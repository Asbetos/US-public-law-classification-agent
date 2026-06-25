/* Shared engine for all themed dashboards. Depends on data.js (window.DASH_DATA).
   Themes import this, then render their own DOM by calling DASH.* — no theme
   re-implements data logic, so behavior is identical and only the design differs. */
(function () {
  const D = window.DASH_DATA;
  if (!D) { console.error("data.js not loaded"); return; }

  const norm = (v) => {
    const s = String(v == null ? "" : v).trim().toLowerCase();
    return (s === "" || s === "nan" || s === "(blank)") ? "" : s;
  };
  const QKEY = { // question id -> metrics key in DASH_DATA.metrics
    Q1: "Q1 participation", Q2: "Q2 prohibit (cond.)", Q3: "Q3 exec-agency (cond.)",
    Q4: "Q4 from-whom (cond.)", Q5: "Q5 mechanism (cond.)", Q6: "Q6 construction",
  };

  const DASH = {
    data: D,
    modelName: D.modelName,
    volume: D.volume,
    n: D.n,
    questions: D.questions,           // [{id,label,kind}]
    norm,

    /* metric object for a question id; scope = 'overall' | 'sections' */
    metric(qid, scope = "overall") {
      return (D.metrics[scope] || {})[QKEY[qid]] || {};
    },
    meta(scope = "overall") {
      const m = D.metrics[scope] || {};
      return { n: m._n, goldPos: m._gold_q1_yes };
    },

    /* headline numbers used by most themes */
    headline(scope = "overall") {
      const q1 = this.metric("Q1", scope), q6 = this.metric("Q6", scope);
      return {
        n: this.meta(scope).n, goldPos: this.meta(scope).goldPos,
        q1, q6,
        baseRate: this.meta(scope).goldPos / Math.max(this.meta(scope).n, 1),
      };
    },

    fmt(x, opts = {}) {
      if (x == null || (typeof x === "number" && isNaN(x))) return "—";
      if (opts.pct) return Math.round(x * 100) + "%";
      if (typeof x === "number") return x.toFixed(opts.dp == null ? 3 : opts.dp);
      return String(x);
    },

    /* filter predictions. state = {type, q1, agree, search} (any omitted = no filter) */
    filter(state = {}) {
      const t = state.type && state.type !== "All" ? state.type : null;
      const q1 = state.q1 && state.q1 !== "All" ? state.q1.toLowerCase() : null;
      const ag = state.agree && state.agree !== "All" ? state.agree : null; // 'agree'|'disagree'
      const q = (state.search || "").trim().toLowerCase();
      return D.predictions.filter((p) => {
        if (t && p.entryType !== t) return false;
        if (q1 && norm(p.q.Q1.model) !== q1) return false;
        if (ag) {
          const a = p.agreeQ1 === true;
          if (ag === "agree" && !a) return false;
          if (ag === "disagree" && a !== false) return false;
        }
        if (q && !((p.section || "").toLowerCase().includes(q) || (p.text || "").toLowerCase().includes(q))) return false;
        return true;
      });
    },

    byOrder(order) { return D.predictions.find((p) => p.order === +order); },

    /* convenience: counts for filter chips */
    counts() {
      const ps = D.predictions;
      return {
        total: ps.length,
        sections: ps.filter((p) => p.entryType === "Section").length,
        divisions: ps.filter((p) => p.entryType === "Division").length,
        q1yes: ps.filter((p) => norm(p.q.Q1.model) === "yes").length,
        disagree: ps.filter((p) => p.agreeQ1 === false).length,
      };
    },

    QORDER: ["Q1", "Q3", "Q2", "Q4", "Q5", "Q6"],
    QFULL: {
      Q1: "Participation", Q2: "Prohibits participation", Q3: "Before an executive agency",
      Q4: "From whom", Q5: "Mechanism", Q6: "Physical construction",
    },
    esc(s) {
      return String(s == null ? "" : s).replace(/[&<>"]/g, (c) =>
        ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    },
  };
  window.DASH = DASH;
})();
