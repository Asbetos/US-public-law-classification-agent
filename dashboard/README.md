# Participation-classifier dashboard

A Streamlit app telling the full story of the Vol. 95 participation-classification
work: the task, the parallel labelling run, baseline accuracy vs SME gold, the
failure taxonomy, the Tier-0 fix, before/after metrics, the roadmap, and an
interactive prediction browser. Questions Q1–Q6 (Q7 removed).

## Files it reads (all under the pipeline root)
- `input/vol-95-gold.csv` — SME gold (600 rows).
- `output/vol-test-set-labelled.xlsx` — baseline zero-shot predictions (525 rows).
- `output/vol-test-set-labelled-improved.xlsx` — Tier-0 predictions (600 rows).
  Until this file exists, the before/after sections show "pending" and the rest
  of the dashboard still works on the baseline.

Metrics are computed **live** from these files (joined on `UniqueKey`), reusing
the same primitives as `eval/scorecard.py`, so the dashboard never diverges from
the CLI scorecard.

## Run locally
```bash
source /home/G39248410/citizen_voice/venv/bin/activate
cd /home/G39248410/citizen_voice/Code/text-classification-pipeline
streamlit run dashboard/app.py
```
Opens at http://localhost:8501.

## Host it (share on the network / cluster)
```bash
streamlit run dashboard/app.py \
    --server.address 0.0.0.0 \
    --server.port 8501 \
    --server.headless true
```
Then reach it at `http://<host-ip>:8501`. For a stable public link from a
restricted network, tunnel the port (e.g. SSH local-forward:
`ssh -L 8501:localhost:8501 <user>@<host>` and open localhost:8501 on your
laptop). To run detached: `nohup streamlit run dashboard/app.py --server.headless true &`.

## Dependencies
`streamlit`, `plotly`, `pandas`, `openpyxl`, `numpy` (installed in the venv).

## Headless smoke test
```bash
python - <<'PY'
from streamlit.testing.v1 import AppTest
at = AppTest.from_file("dashboard/app.py", default_timeout=60).run()
assert not at.exception, at.exception
print("dashboard renders OK")
PY
```
