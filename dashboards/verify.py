"""Headless render check for a themed dashboard. Loads it in Chromium, captures
JS errors, and asserts the engine actually populated KPIs / charts / table / detail.

Usage: python dashboards/verify.py dashboards/01-editorial.html [more.html ...]
Exit code 0 only if every file passes.
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

CHECKS_JS = """
() => {
  const q = (s) => document.querySelector(s);
  const qa = (s) => document.querySelectorAll(s);
  const kpi = q('[data-dash="val:Q1.f1"]');
  return {
    kpiFilled: !!kpi && kpi.textContent.trim() !== '' && kpi.textContent.trim() !== '—',
    metricRows: qa('.metric-tbl tbody tr').length,
    chartBars: qa('.chart .bar').length,
    predRows: qa('.pred-tbl tbody tr.prow').length,
    detailTitle: !!q('.detail-title'),
    title: document.title,
  };
}
"""


def verify(path: Path):
    errors = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        pg.goto(path.resolve().as_uri())
        try:
            pg.wait_for_selector(".pred-tbl tbody tr.prow", timeout=8000)
        except Exception:
            pass
        res = pg.evaluate(CHECKS_JS)
        b.close()
    ok = (res["kpiFilled"] and res["metricRows"] >= 4 and res["chartBars"] >= 3
          and res["predRows"] >= 1 and res["detailTitle"])
    hard_errs = [e for e in errors if e.startswith("pageerror") or "console.error" in e]
    return ok and not hard_errs, res, hard_errs


def main():
    files = [Path(a) for a in sys.argv[1:]]
    allok = True
    for f in files:
        try:
            ok, res, errs = verify(f)
        except Exception as e:
            ok, res, errs = False, {}, [f"verify crashed: {e}"]
        allok &= ok
        flag = "PASS" if ok else "FAIL"
        print(f"[{flag}] {f.name}  kpi={res.get('kpiFilled')} metricRows={res.get('metricRows')} "
              f"chartBars={res.get('chartBars')} predRows={res.get('predRows')} detail={res.get('detailTitle')}")
        for e in errs[:6]:
            print("    " + e)
    sys.exit(0 if allok else 1)


if __name__ == "__main__":
    main()
