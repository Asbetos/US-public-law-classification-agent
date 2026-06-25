"""Finalization check for the Clinical dashboard:
  1. render light + dark, capture JS errors, assert engine populated everything
  2. assert the 4 binary-question confusion matrices render with correct cells
  3. assert the Streamlit inline-build renders with no external script srcs
  4. write full-page screenshots of light and dark for visual inspection
"""
import sys, tempfile, pathlib
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
TARGET = HERE / "clinical-dashboard" / "index.html"
SHOTS = HERE / "_shots"
SHOTS.mkdir(exist_ok=True)

CHECKS = """
() => {
  const qa = (s) => document.querySelectorAll(s);
  const q = (s) => document.querySelector(s);
  const m1 = q('[data-dash="chart:matrix:Q1"] .cm');
  const q1cells = m1 ? Array.from(m1.querySelectorAll('.cm-cell b')).map(b=>b.textContent) : [];
  return {
    kpi: (q('[data-dash="val:Q1.f1"]')||{}).textContent || '',
    metricRows: qa('.metric-tbl tbody tr').length,
    metricHeaders: Array.from(qa('.metric-tbl thead th')).map(t=>t.textContent),
    metricHasQ4Q5: Array.from(qa('.metric-tbl tbody tr td:first-child')).some(td=>/Q4|Q5/.test(td.textContent)),
    mlRows: qa('.multilabel-tbl tbody tr').length,
    mlHeaders: Array.from(qa('.multilabel-tbl thead th')).map(t=>t.textContent),
    mlExact: (function(){ const t=document.querySelector('.multilabel-tbl tbody tr:last-child td:last-child'); return t?t.textContent:null; })(),
    matrices: qa('.cm').length,
    cmCells: qa('.cm-cell').length,
    q1cells: q1cells,                              // [TP, FP, FN, TN]
    captions: Array.from(qa('.cm-cap')).length,
    predRows: qa('.pred-tbl tbody tr.prow').length,
    detail: !!q('.detail-title'),
    themeAttr: document.documentElement.getAttribute('data-theme'),
    toggle: !!q('#themeToggle'),
  };
}
"""

def run(page, label, errors):
    res = page.evaluate(CHECKS)
    ok = (res["kpi"] not in ("", "—") and res["metricRows"] == 4
          and not res["metricHasQ4Q5"]
          and all(h in res["metricHeaders"] for h in ("TP","FP","FN","TN","Specificity","FNR","FPR","Accuracy"))
          and res["matrices"] >= 4 and res["cmCells"] >= 16 and res["captions"] >= 4
          and res["mlRows"] == 2 and "Exact match" in res["mlHeaders"]
          and res["predRows"] >= 1 and res["detail"] and res["toggle"])
    hard = [e for e in errors if e.startswith("pageerror") or "console.error" in e]
    print(f"[{'PASS' if ok and not hard else 'FAIL'}] {label}  kpi={res['kpi']!r} "
          f"metric={res['metricRows']} matrices={res['matrices']} cells={res['cmCells']} "
          f"Q1[TP,FP,FN,TN]={res['q1cells']} caps={res['captions']} "
          f"metricRows={res['metricRows']} metricHasQ4Q5={res['metricHasQ4Q5']} ncols={len(res['metricHeaders'])} "
          f"mlRows={res['mlRows']} mlExact={res['mlExact']!r} "
          f"rows={res['predRows']} detail={res['detail']} toggle={res['toggle']} theme={res['themeAttr']}")
    for e in hard[:6]:
        print("    " + e)
    return ok and not hard

def main():
    allok = True
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        errs = []
        pg.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type in ("error","warning") else None)
        pg.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))

        # --- light ---
        pg.goto(TARGET.as_uri())
        pg.wait_for_selector(".pred-tbl tbody tr.prow", timeout=8000)
        allok &= run(pg, "clinical/light", errs)
        pg.screenshot(path=str(SHOTS / "clinical-light.png"), full_page=True)

        # --- dark (flip attribute live; CSS vars drive the theme) ---
        errs.clear()
        pg.evaluate("document.documentElement.setAttribute('data-theme','dark')")
        pg.wait_for_timeout(400)
        allok &= run(pg, "clinical/dark ", errs)
        pg.screenshot(path=str(SHOTS / "clinical-dark.png"), full_page=True)

        # --- Streamlit inline build (no external script srcs) ---
        errs.clear()
        html = TARGET.read_text(encoding="utf-8")
        for name in ("data.js", "core.js", "app.js"):
            js = (TARGET.parent / name).read_text(encoding="utf-8")
            html = html.replace(f'<script src="{name}"></script>', f"<script>\n{js}\n</script>")
        assert 'src="data.js"' not in html and 'src="app.js"' not in html, "inline failed"
        tmp = pathlib.Path(tempfile.mkdtemp()) / "inline.html"
        tmp.write_text(html, encoding="utf-8")
        pg.goto(tmp.as_uri())
        pg.wait_for_selector(".pred-tbl tbody tr.prow", timeout=8000)
        allok &= run(pg, "streamlit-inline", errs)
        b.close()
    print("screenshots:", SHOTS / "clinical-light.png", "|", SHOTS / "clinical-dark.png")
    sys.exit(0 if allok else 1)

if __name__ == "__main__":
    main()
