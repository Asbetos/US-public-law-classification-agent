# Participation Classifier — Clinical dashboard

A self-contained, interactive performance dashboard for the **Baseline model**'s
participation coding of U.S. Statutes at Large (Vol. 95), scored against
subject-matter-expert gold. Publication-grade "clinical report" theme with a
light/dark toggle.

## What's in here

| File | Role |
|------|------|
| `index.html` | The dashboard (HTML + CSS, including the light/dark toggle). |
| `data.js` | Real data: metrics + all 600 labelled predictions (`window.DASH_DATA`). |
| `core.js` | Data/logic layer (`window.DASH`). |
| `app.js` | Wiring engine: fills values, draws SVG charts, builds the table + detail. |
| `vercel.json` | Static-hosting config (caching, clean URLs). |
| `streamlit_app.py` | Streamlit host (inlines the engine for Community Cloud). |
| `requirements.txt` | Streamlit dependency. |

Everything except Google Fonts is local; the page also works opened directly
from disk (`file://`).

## Preview locally

```bash
cd clinical-dashboard
python -m http.server 8700      # then open http://localhost:8700
```

## Deploy on Vercel (recommended — it's a static site)

Zero config. From this folder:

```bash
npm i -g vercel        # once
vercel                 # preview deploy
vercel --prod          # production
```

Or via the dashboard: New Project → import the repo → set **Root Directory** to
`.../dashboards/clinical-dashboard` → Framework preset **Other** → Deploy.
No build command, no output directory — Vercel serves the folder as-is.

## Deploy on Streamlit Community Cloud

1. Push this folder to a GitHub repo.
2. On https://share.streamlit.io → New app → pick the repo/branch and set the
   main file to `clinical-dashboard/streamlit_app.py`.
3. Deploy. `streamlit_app.py` inlines `data.js`/`core.js`/`app.js` into the page
   so it renders inside Streamlit's sandboxed component.

Run it locally the same way:

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Notes

- **Light/dark toggle** lives in the top register; the choice is saved to
  `localStorage` and the page also honours the OS `prefers-color-scheme` on first
  visit.
- **All bar charts print their value above each bar** (counts on the confusion
  figures, percentages on the "yes"-share figure).
- The engine files are shared with the other theme variations; this folder holds
  independent copies so it deploys on its own.
