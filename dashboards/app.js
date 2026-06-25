/* Wiring engine shared by every theme. Depends on core.js (window.DASH).
   Themes are HTML+CSS only: they place elements with data-dash="..." hooks and
   style the classes this engine emits. No theme writes JS. All hooks are optional
   (guarded), so layouts can differ wildly. */
(function () {
  function ready(fn) {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  }
  ready(function () {
    if (!window.DASH) { console.error("core.js not loaded"); return; }
    const D = window.DASH, esc = D.esc;
    const $ = (sel, root = document) => root.querySelector(sel);
    const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
    let scope = "overall";

    // ---- static text hooks ----
    const setText = (key, val) => $$(`[data-dash="${key}"]`).forEach((e) => (e.textContent = val));
    setText("model-name", D.modelName);
    setText("volume", D.volume);
    setText("n", D.n);

    // ---- value hooks: data-dash="val:Q1.precision" etc. ----
    const PCT = new Set(["precision", "recall", "baseRate"]);
    const INT = new Set(["fp", "fn", "tp", "tn", "n", "goldPos", "pred_pos", "gold_pos"]);
    function valFor(spec, sc) {
      // spec like "Q1.precision" | "n" | "goldPos" | "baseRate"
      if (!spec.includes(".")) {
        const h = D.headline(sc);
        if (spec === "n") return D.fmt(h.n, { dp: 0 });
        if (spec === "goldPos") return D.fmt(h.goldPos, { dp: 0 });
        if (spec === "baseRate") return D.fmt(h.baseRate, { pct: true });
        return "—";
      }
      const [qid, met] = spec.split(".");
      const m = D.metric(qid, sc);
      let v = m[met];
      if (met === "gold_pos") v = m.gold_pos; if (met === "pred_pos") v = m.pred_pos;
      if (v == null) return "—";
      if (PCT.has(met)) return D.fmt(v, { pct: true });
      if (INT.has(met)) return D.fmt(v, { dp: 0 });
      return D.fmt(v, { dp: 3 });
    }
    function fillValues(sc) {
      $$('[data-dash^="val:"]').forEach((e) => {
        e.textContent = valFor(e.getAttribute("data-dash").slice(4), sc);
      });
    }

    // ---- metric table: data-dash="metric-table" (binary questions, full confusion-derived rates) ----
    function fillMetricTable(sc) {
      $$('[data-dash="metric-table"]').forEach((host) => {
        const binId = ["Q1", "Q6", "Q3", "Q2"]; // multi-label Q4/Q5 live in multilabel-table
        const row = (qid) => {
          const m = D.metric(qid, sc); const lbl = D.QFULL[qid];
          const tp = m.tp || 0, fp = m.fp || 0, fn = m.fn || 0, tn = m.tn || 0;
          const pos = tp + fn, neg = fp + tn;
          const fnr = pos ? fn / pos : null;       // false-negative rate
          const fpr = neg ? fp / neg : null;       // false-positive rate
          const spec = neg ? tn / neg : null;      // specificity / TNR
          const i = (v) => D.fmt(v, { dp: 0 });
          return `<tr><td>${qid} · ${esc(lbl)}</td><td>${m.n ?? "—"}</td>
            <td>${i(m.tp)}</td><td>${i(m.fp)}</td><td>${i(m.fn)}</td><td>${i(m.tn)}</td>
            <td>${D.fmt(m.precision)}</td><td>${D.fmt(m.recall)}</td><td>${D.fmt(m.f1)}</td>
            <td>${D.fmt(fnr)}</td><td>${D.fmt(fpr)}</td><td>${D.fmt(spec)}</td>
            <td>${D.fmt(m.kappa)}</td><td>${D.fmt(m.accuracy)}</td></tr>`;
        };
        host.innerHTML =
          `<table class="dash-table metric-tbl"><thead><tr>
             <th>Question</th><th>n</th><th>TP</th><th>FP</th><th>FN</th><th>TN</th>
             <th>Precision</th><th>Recall</th><th>F1</th><th>FNR</th><th>FPR</th>
             <th>Specificity</th><th>Kappa</th><th>Accuracy</th>
           </tr></thead><tbody>${binId.map(row).join("")}</tbody></table>`;
      });
    }

    // ---- multi-label metric table: data-dash="multilabel-table" (Q4, Q5) ----
    function fillMultilabelTable(sc) {
      $$('[data-dash="multilabel-table"]').forEach((host) => {
        const ids = D.questions.filter((q) => q.kind === "multi").map((q) => q.id);
        const row = (qid) => {
          const m = D.metric(qid, sc); const lbl = D.QFULL[qid];
          return `<tr><td>${qid} · ${esc(lbl)}</td><td>${m.n ?? "—"}</td>
            <td>${D.fmt(m.micro_precision)}</td><td>${D.fmt(m.micro_recall)}</td>
            <td>${D.fmt(m.micro_f1)}</td><td>${D.fmt(m.mean_jaccard)}</td>
            <td>${D.fmt(m.exact_match)}</td></tr>`;
        };
        host.innerHTML =
          `<table class="dash-table multilabel-tbl"><thead><tr>
             <th>Question</th><th>n</th><th>Micro-P</th><th>Micro-R</th><th>Micro-F1</th><th>Mean Jaccard</th><th>Exact match</th>
           </tr></thead><tbody>${ids.map(row).join("")}</tbody></table>`;
      });
    }

    // ---- SVG charts (themeable via CSS classes) ----
    function svgConfusion(m) {
      const data = [["TP", m.tp || 0, "tp"], ["FP", m.fp || 0, "fp"], ["FN", m.fn || 0, "fn"]];
      const total = data.reduce((s, d) => s + d[1], 0); // |gold-pos ∪ pred-pos|
      const max = Math.max(1, ...data.map((d) => d[1]));
      const W = 320, H = 180, pad = 28, bw = 60, gap = 34;
      let bars = "";
      data.forEach((d, i) => {
        const h = Math.round((d[1] / max) * (H - pad * 2));
        const x = pad + i * (bw + gap), y = H - pad - h;
        const lbl = total ? Math.round((d[1] / total) * 100) + "%" : "0%";
        bars += `<rect class="bar bar-${d[2]}" x="${x}" y="${y}" width="${bw}" height="${h}" rx="3"></rect>
          <text class="bar-val" x="${x + bw / 2}" y="${y - 6}" text-anchor="middle">${lbl}</text>
          <text class="axis" x="${x + bw / 2}" y="${H - 8}" text-anchor="middle">${d[0]}</text>`;
      });
      return `<svg viewBox="0 0 ${W} ${H}" class="chart chart-confusion" role="img">${bars}</svg>`;
    }
    function svgBalance(sc) {
      const cats = [["Q1", D.metric("Q1", sc)], ["Q6", D.metric("Q6", sc)]];
      const W = 320, H = 180, pad = 28, gw = 110, bw = 36, x0 = pad + 12;
      let out = "";
      cats.forEach((c, i) => {
        const m = c[1], n = Math.max(m.n || 1, 1);
        const gr = (m.gold_pos || 0) / n, pr = (m.pred_pos || 0) / n;
        const gx = x0 + i * gw;
        const gh = Math.round(gr * (H - pad * 2)), ph = Math.round(pr * (H - pad * 2));
        out += `<rect class="bar bar-gold" x="${gx}" y="${H - pad - gh}" width="${bw}" height="${gh}" rx="3"></rect>
          <rect class="bar bar-model" x="${gx + bw + 6}" y="${H - pad - ph}" width="${bw}" height="${ph}" rx="3"></rect>
          <text class="bar-val" x="${gx + bw / 2}" y="${H - pad - gh - 6}" text-anchor="middle">${D.fmt(gr, { pct: true })}</text>
          <text class="bar-val" x="${gx + bw + 6 + bw / 2}" y="${H - pad - ph - 6}" text-anchor="middle">${D.fmt(pr, { pct: true })}</text>
          <text class="axis" x="${gx + bw}" y="${H - 8}" text-anchor="middle">${c[0]}</text>`;
      });
      return `<svg viewBox="0 0 ${W} ${H}" class="chart chart-balance" role="img">${out}</svg>`;
    }
    // ---- 2x2 confusion matrix (HTML table; themeable via .cm-* classes) ----
    function confusionMatrix(m) {
      const tp = m.tp || 0, fp = m.fp || 0, fn = m.fn || 0, tn = m.tn || 0;
      const n = tp + fp + fn + tn;
      const cell = (v, cls, abbr) => `<td class="cm-cell ${cls}"><b>${v}</b><i>${abbr}</i></td>`;
      const cap = `precision <b>${D.fmt(m.precision, { pct: true })}</b> &middot; ` +
        `recall <b>${D.fmt(m.recall, { pct: true })}</b> &middot; n <b>${n}</b>`;
      return `<table class="cm" role="img" aria-label="confusion matrix"><tbody>
        <tr class="cm-h"><td class="cm-corner"></td><th>Gold: Yes</th><th>Gold: No</th><th class="cm-sig">Total</th></tr>
        <tr><th class="cm-rh">Model: Yes</th>${cell(tp, "cm-tp", "TP")}${cell(fp, "cm-fp", "FP")}<td class="cm-tot">${tp + fp}</td></tr>
        <tr><th class="cm-rh">Model: No</th>${cell(fn, "cm-fn", "FN")}${cell(tn, "cm-tn", "TN")}<td class="cm-tot">${fn + tn}</td></tr>
        <tr class="cm-margin"><th class="cm-rh">Total</th><td class="cm-tot">${tp + fn}</td><td class="cm-tot">${fp + tn}</td><td class="cm-tot cm-grand">${n}</td></tr>
      </tbody></table><div class="cm-cap">${cap}</div>`;
    }
    function fillCharts(sc) {
      $$('[data-dash="chart:confusion:Q1"]').forEach((e) => (e.innerHTML = svgConfusion(D.metric("Q1", sc))));
      $$('[data-dash="chart:confusion:Q6"]').forEach((e) => (e.innerHTML = svgConfusion(D.metric("Q6", sc))));
      $$('[data-dash="chart:balance"]').forEach((e) => (e.innerHTML = svgBalance(sc)));
      $$('[data-dash^="chart:matrix:"]').forEach((e) => {
        const qid = e.getAttribute("data-dash").split(":")[2];
        e.innerHTML = confusionMatrix(D.metric(qid, sc));
      });
    }

    function renderMetrics(sc) { fillValues(sc); fillMetricTable(sc); fillMultilabelTable(sc); fillCharts(sc); }

    // ---- scope toggle ----
    $$('[data-dash="scope"]').forEach((el) => {
      el.addEventListener("change", () => { scope = el.checked ? "sections" : "overall"; renderMetrics(scope); });
    });

    // ---- predictions: filters + table + detail ----
    function fillSelect(host, opts) {
      if (!host) return null;
      let sel = host.tagName === "SELECT" ? host : host.querySelector("select");
      if (!sel) { sel = document.createElement("select"); host.appendChild(sel); }
      sel.innerHTML = opts.map((o) => `<option value="${o}">${o}</option>`).join("");
      return sel;
    }
    const fType = $('[data-dash="filter:type"]'), fQ1 = $('[data-dash="filter:q1"]'),
      fAgree = $('[data-dash="filter:agree"]'), fSearch = $('[data-dash="search"]'),
      tableHost = $('[data-dash="table"]'), detailHost = $('[data-dash="detail"]'),
      countHost = $$('[data-dash="count"]');
    const selType = fillSelect(fType, ["All", "Section", "Division"]);
    const selQ1 = fillSelect(fQ1, ["All", "yes", "no"]);
    const selAgree = fillSelect(fAgree, ["All", "agree", "disagree"]);

    function state() {
      return {
        type: selType ? selType.value : "All",
        q1: selQ1 ? selQ1.value : "All",
        agree: selAgree ? selAgree.value : "All",
        search: fSearch ? fSearch.value : "",
      };
    }
    let selectedOrder = null;
    function renderDetail(p) {
      if (!detailHost) return;
      if (!p) { detailHost.innerHTML = `<p class="detail-empty">Select a section.</p>`; return; }
      const qrows = D.QORDER.map((qid) => {
        const c = p.q[qid]; const mdl = D.norm(c.model), gld = D.norm(c.gold);
        if (!mdl && !gld && !c.span && !c.just) return "";
        const ok = c.agree == null ? "" : (c.agree ? "match" : "mismatch");
        return `<div class="qrow ${ok}">
          <div class="qrow-head"><span class="qrow-q">${qid} · ${esc(D.QFULL[qid])}</span>
            <span class="qrow-labels">model <b>${esc(c.model || "—")}</b> · gold <b>${esc(c.gold || "—")}</b>
            <span class="qrow-flag">${c.agree == null ? "" : (c.agree ? "✓" : "✗")}</span></span></div>
          ${c.span ? `<div class="qrow-span">${esc(c.span)}</div>` : ""}
          ${c.just ? `<div class="qrow-just">${esc(c.just)}</div>` : ""}
        </div>`;
      }).join("");
      detailHost.innerHTML = `
        <div class="detail-head">
          <span class="detail-order">No. ${p.order}</span>
          <span class="detail-type">${esc(p.entryType)}</span>
        </div>
        <h3 class="detail-title">${esc(p.section || "(untitled section)")}</h3>
        <div class="detail-text">${esc(p.text)}</div>
        <div class="detail-questions">${qrows}</div>`;
    }
    function render() {
      const rows = D.filter(state());
      countHost.forEach((e) => (e.textContent = `${rows.length} of ${D.n}`));
      if (tableHost) {
        const body = rows.slice(0, 1200).map((p) => {
          const q1 = D.norm(p.q.Q1.model), g1 = D.norm(p.q.Q1.gold);
          const flag = p.agreeQ1 == null ? "" : (p.agreeQ1 ? "match" : "mismatch");
          return `<tr data-order="${p.order}" class="prow ${flag} ${p.order === selectedOrder ? "is-selected" : ""}">
            <td class="c-order">${p.order}</td>
            <td class="c-type">${esc(p.entryType)}</td>
            <td class="c-section">${esc(p.section || "—")}</td>
            <td class="c-q1 q1-${q1 || "blank"}">${q1 || "—"}</td>
            <td class="c-gold q1-${g1 || "blank"}">${g1 || "—"}</td>
            <td class="c-flag">${p.agreeQ1 == null ? "" : (p.agreeQ1 ? "✓" : "✗")}</td>
          </tr>`;
        }).join("");
        tableHost.innerHTML = `<table class="dash-table pred-tbl"><thead><tr>
            <th>No.</th><th>Type</th><th>Section</th><th>Q1 model</th><th>Q1 gold</th><th>Match</th>
          </tr></thead><tbody>${body}</tbody></table>`;
        $$("tr.prow", tableHost).forEach((tr) =>
          tr.addEventListener("click", () => {
            selectedOrder = +tr.getAttribute("data-order");
            $$("tr.prow", tableHost).forEach((x) => x.classList.remove("is-selected"));
            tr.classList.add("is-selected");
            renderDetail(D.byOrder(selectedOrder));
          }));
      }
    }
    [selType, selQ1, selAgree].forEach((s) => s && s.addEventListener("change", render));
    if (fSearch) fSearch.addEventListener("input", render);

    // initial paint
    renderMetrics(scope);
    render();
    if (D.data.predictions.length) { selectedOrder = D.data.predictions[0].order; renderDetail(D.byOrder(selectedOrder)); }
  });
})();
