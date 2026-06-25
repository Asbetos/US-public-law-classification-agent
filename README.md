# Citizen Voice — Text Classification Pipeline

An LLM-based **zero-shot classifier** that labels U.S. Statutes at Large
sections against the project's seven subject-matter-expert (SME) "citizen
participation" coding questions (**Q1–Q7**), evaluates those labels against
human-coded gold data, and presents the results in a Streamlit dashboard.

## What it does

The *citizen_voice* research project codes federal public laws on **how they
structure citizen / public participation**. Human SMEs hand-code each statute
section against a fixed coding sheet (questions Q1–Q7). This module reproduces
that coding **automatically**:

1. It reads a published per-volume Excel (produced by the sibling
   [`data-preprocessing-pipeline`](../data-preprocessing-pipeline)).
2. For each section's text it dispatches a per-row, per-question request to a
   Claude model through a structured **tool-use schema**, following the same
   conditional Q1→Q7 flow the SMEs use.
3. It writes a labelled Excel matching the SME coding-sheet schema (43 columns).
4. It **scores** the model's labels against SME gold labels (accuracy +
   chance-corrected agreement) and **visualizes** the story in a dashboard.

Labelling uses `claude-agent-sdk`, which authenticates through your Claude Code
/ Claude subscription — **no `ANTHROPIC_API_KEY` is required**.

## Architecture / data flow

```
published volume xlsx ──► label (per-row, per-question)  ──► labelled xlsx ──► scorecard (vs SME gold) ──► dashboard
   (data-preprocessing-      classifier/ via claude-agent-sdk     output/          eval/scorecard.py        dashboard/
    pipeline output)
```

| Path | Responsibility |
|---|---|
| `classifier/` | The labeller: `labeller.py` (per-row 7-question flow), `prompts.py`, `tool_schemas.py` (Anthropic tool-use schema), `io_excel.py` (read/write the coding-sheet Excel). |
| `label_volume.py` | CLI: label a whole published volume. |
| `label_csv.py` | CLI: label an arbitrary CSV chunk (all rows). |
| `collate.py` | Merge chunked output workbooks into one ordered labelled workbook. |
| `eval/scorecard.py` | Accuracy + Cohen's κ of agent labels vs SME gold, joined on `UniqueKey`. |
| `model-comparison/` | Resumable Opus / Sonnet / Haiku comparison runner + scorer. |
| `dashboard/`, `dashboards/` | Streamlit apps presenting the Vol-95 classification story and live metrics. |
| `prompts/` | Active zero-shot prompt + few-shot template (`prompts/archive/` holds superseded drafts). |
| `skills/cv-classifier/` | Claude Code skill wrapper around `label_volume.py`. |
| `input/`, `output/`, `logs/` | Gold/test datasets, labelled results & scorecards, run logs. |

## Setup

Uses the shared project virtual environment (uv-managed **CPython 3.11.6**):

```bash
source /home/G39248410/citizen_voice/venv/bin/activate
# — or create a fresh env —
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## How to run

**Label a published volume**
```bash
# locate the latest published Excel (exclude *_SME.xlsx):
ls ../data-preprocessing-pipeline/processed_output/Volume-<N>/STATUTE-<N>_*.xlsx

python label_volume.py --input <path-to-published-xlsx> --volume <N> [--limit 10]
#   --limit 10  → quick dry run on the first rows; omit for the full volume
```

**Label a CSV chunk, then collate**
```bash
python label_csv.py --input <chunk.csv> --out output/chunks/chunk_001.xlsx
python collate.py --glob "output/chunks/chunk_*.xlsx" --out output/vol-labelled.xlsx --expected 600
```

**Score against SME gold**
```bash
python eval/scorecard.py --agent output/vol-test-set-labelled.xlsx \
                         --gold  input/vol-95-gold.csv \
                         --out   output/scorecard.md
```

**Compare models**
```bash
python model-comparison/run_compare.py --help     # resumable opus/sonnet/haiku run
```

**Results dashboard**
```bash
streamlit run dashboard/app.py          # → http://localhost:8501
```

## How to test

There is no automated unit-test suite yet (`tests/` is a placeholder).
Correctness is verified two ways:

- **`eval/scorecard.py`** — the measurement spine; compares agent labels to SME
  gold and reports accuracy + Cohen's κ.
- **`dashboards/verify.py`** — optional Playwright screenshot checks of the
  dashboard (needs `playwright install` first).

## Inputs / Outputs

- **Inputs:** `input/` (SME gold CSVs, test sets); published volume Excel from
  `data-preprocessing-pipeline`.
- **Outputs:** `output/` (labelled `.xlsx`, scorecards), `model-comparison/collated/`,
  `logs/`.

## Related repositories

- [`data-preprocessing-pipeline`](../data-preprocessing-pipeline) — parses the
  raw GPO XML and produces the published volume Excel this module labels.
- [`irr_analysis`](../irr_analysis) — inter-rater-reliability ceilings for the
  same Q1–Q7 questions; `eval/scorecard.py` optionally reuses its pure-numpy
  `cohen_kappa` (with a built-in fallback, so this repo stays self-contained).
