# Theme contract — how to build a dashboard variation

A theme is **one self-contained `*.html` file, HTML + CSS only (no JS)**. All data,
filtering, charts, and interactivity are provided by the shared engine. You place
`data-dash="..."` hook elements wherever your layout wants and style the classes the
engine emits. Real numbers fill in automatically — never hardcode metrics.

## Required includes (order matters), before `</body>`
```html
<script src="data.js"></script>
<script src="core.js"></script>
<script src="app.js"></script>
```

## Hooks you place (all optional, but include the full set for a complete dashboard)

**Header / text**
- `data-dash="model-name"` → "Baseline model"
- `data-dash="volume"` → dataset string
- `data-dash="n"` → total sections (600)

**Metric values** — put on any element; engine sets its text:
`data-dash="val:Q1.precision"` `…Q1.recall` `…Q1.f1` `…Q1.kappa` `…Q1.fp` `…Q1.fn` `…Q1.tp`
and likewise for `Q6` (and `Q2`,`Q3` conditional, `Q4`,`Q5` multi: use `.micro_f1` etc.).
Specials: `val:n`, `val:goldPos`, `val:baseRate` (precision/recall/baseRate render as %).

**Charts** (engine injects themeable SVG):
- `data-dash="chart:confusion:Q1"`, `data-dash="chart:confusion:Q6"` → bars TP/FP/FN
- `data-dash="chart:balance"` → gold vs model "Yes"-rate for Q1 & Q6
- `data-dash="metric-table"` → full per-question table (all 6 questions)
- `data-dash="multilabel-table"` → multi-label questions (Q4, Q5): Micro-P, Micro-R, Micro-F1, Mean Jaccard, Exact match

**Scope toggle** (optional): `<input type="checkbox" data-dash="scope">` — checked = Sections-only.

**Predictions (interactive)**
- `data-dash="filter:type"`, `data-dash="filter:q1"`, `data-dash="filter:agree"` → engine fills a `<select>` (place an empty container or a `<select>`).
- `data-dash="search"` → an `<input type="text">` (engine binds live search).
- `data-dash="count"` → "N of 600".
- `data-dash="table"` → engine injects the results table; clicking a row updates detail.
- `data-dash="detail"` → engine injects the selected section (text + every question's model/gold/span/justification).

## CSS classes the engine emits (style these to theme it)
- Tables: `.dash-table`, `.metric-tbl`, `.pred-tbl`; rows `tr.prow`, `tr.match`, `tr.mismatch`, `tr.is-selected`; cells `.c-order .c-type .c-section .c-q1 .c-gold .c-flag`; label state `.q1-yes .q1-no .q1-blank`.
- Charts (SVG): `.chart`, `rect.bar`, `.bar-tp .bar-fp .bar-fn .bar-gold .bar-model`, `text.bar-val`, `text.axis`. (Style `fill`.)
- Detail: `.detail-head .detail-order .detail-type .detail-title .detail-text .detail-questions`, `.qrow .qrow.match .qrow.mismatch .qrow-head .qrow-q .qrow-labels .qrow-flag .qrow-span .qrow-just`, `.detail-empty`.

## Rules
1. **No emojis in titles/headings.** Tasteful icons (inline SVG) are fine.
2. Distinct, deliberate design language — typography, palette, layout, motion.
3. Responsive (works ~1280px down to ~900px at least); `prefers-reduced-motion` respected.
4. Self-contained: only `data.js`/`core.js`/`app.js` siblings + optional Google Fonts / a CDN font. No other external deps required to render.
5. Accessible: real contrast, semantic headings, `:focus` styles.
6. The story is the **Baseline model**'s accuracy vs SME gold (Q1 participation is the hard, headline question: precision ~0.41, recall ~0.50, F1 ~0.45; Q6 construction F1 ~0.80) plus browsing the 600 labelled sections. Different themes may foreground different parts.

## Context (for copy, not to hardcode as numbers)
Automated coding of U.S. Statutes at Large, Vol. 95 (97th Congress). The model answers
6 questions per section; Q1 = does the section implicate participation by parties
outside the federal government. Gold = subject-matter-expert coding. Base rate of Q1=yes
is ~2.3%, so precision/recall/F1/κ matter, not accuracy.
