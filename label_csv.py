"""Label a CSV chunk: CSV in -> labelled xlsx out, labelling ALL rows.

Differs from label_volume.py in two ways the vol-test-set task needs:
  * reads a CSV (utf-8-sig) instead of a published xlsx, and
  * labels every row with non-empty Text (only_sections=False) so Division
    rows are kept, not just Sections.

Reuses the tested labelling (classifier.labeller.label_row) and SME-schema
writer (classifier.io_excel) unchanged. Input row order is preserved.

Usage::
    python label_csv.py --input chunk_00.csv --output chunk_00.xlsx \
        --volume 97 --concurrency 1
    python label_csv.py --input probe.csv --output probe.xlsx --limit 10 \
        --concurrency 2
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import sys
import time
from pathlib import Path

import pandas as pd

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from classifier.labeller import label_row, RowLabels, DEFAULT_MODEL  # noqa: E402
from classifier.io_excel import build_labelled_dataframe, write_labelled_excel  # noqa: E402

logger = logging.getLogger("label_csv")


async def _label_rows(rows_text: list[str], *, model: str, concurrency: int) -> list[RowLabels]:
    sem = asyncio.Semaphore(concurrency)
    done = 0
    total = len(rows_text)

    async def _one(idx: int, text: str) -> tuple[int, RowLabels]:
        nonlocal done
        async with sem:
            t0 = time.time()
            try:
                r = await label_row(text, model=model)
                q1 = r.answers.get("Q1").label if "Q1" in r.answers else "?"
                ncalls = sum(1 for a in r.answers.values() if not a.skipped)
                err = f" ERROR={r.error}" if r.error else ""
                logger.info("row %d/%d done %.1fs Q1=%s calls=%d%s",
                            idx + 1, total, time.time() - t0, q1, ncalls, err)
            except Exception as e:  # pragma: no cover
                logger.exception("row %d failed: %s", idx, e)
                r = RowLabels()
                r.error = str(e)
            done += 1
            return idx, r

    results = await asyncio.gather(*[_one(i, t) for i, t in enumerate(rows_text)])
    results.sort(key=lambda x: x[0])
    return [r for _, r in results]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--input", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--volume", type=int, default=97)
    p.add_argument("--concurrency", type=int, default=1)
    p.add_argument("--limit", type=int, default=None, help="Label only first N rows (probe).")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    args = p.parse_args(argv)

    logging.basicConfig(level=args.log_level,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    df = pd.read_csv(args.input, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    # Keep ALL rows with non-empty Text (Sections AND Divisions).
    df = df.loc[df["Text"].astype(str).str.strip() != ""].copy().reset_index(drop=True)
    if args.limit is not None:
        df = df.head(args.limit).copy()
    logger.info("Labelling %d rows from %s (concurrency=%d, model=%s)",
                len(df), args.input, args.concurrency, args.model)

    rows_text = [str(t) for t in df["Text"].tolist()]
    t0 = time.time()
    row_labels = asyncio.run(_label_rows(rows_text, model=args.model, concurrency=args.concurrency))

    out_df = build_labelled_dataframe(df, row_labels, volume=args.volume)
    write_labelled_excel(out_df, args.output)
    n_err = sum(1 for r in row_labels if r.error)
    logger.info("DONE %s | rows=%d errors=%d elapsed=%.1fs",
                args.output, len(out_df), n_err, time.time() - t0)
    print(f"DONE {args.output} rows={len(out_df)} errors={n_err}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
