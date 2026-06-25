"""CLI entry point: label a volume.

Usage::

    python label_volume.py --input <published-xlsx> --volume 95 --limit 10
    python label_volume.py --input <published-xlsx> --volume 95          # all rows
    python label_volume.py --input <published-xlsx> --volume 95 --output ./output/vol95_labelled.xlsx

This script uses the claude-agent-sdk (no Anthropic API key needed; uses the
operator's existing Claude Code auth via the `claude` CLI).
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import sys
import time
from pathlib import Path

import pandas as pd

# Allow running this script directly (no package install).
_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from classifier.labeller import label_row, RowLabels, DEFAULT_MODEL  # noqa: E402
from classifier.io_excel import (  # noqa: E402
    build_labelled_dataframe,
    load_published_volume,
    select_rows,
    write_labelled_excel,
)

logger = logging.getLogger("label_volume")


async def _label_rows(
    rows_text: list[str],
    *,
    model: str,
    concurrency: int,
) -> list[RowLabels]:
    """Label each row's Text via label_row, bounded by `concurrency`."""
    sem = asyncio.Semaphore(concurrency)

    async def _one(idx: int, text: str) -> tuple[int, RowLabels]:
        async with sem:
            t0 = time.time()
            try:
                r = await label_row(text, model=model)
                logger.info("row %d done in %.1fs (Q1=%s)", idx,
                            time.time() - t0,
                            (r.answers.get("Q1").label if "Q1" in r.answers else "?"))
                return idx, r
            except Exception as e:
                logger.exception("row %d failed: %s", idx, e)
                r = RowLabels()
                r.error = str(e)
                return idx, r

    results = await asyncio.gather(*[_one(i, t) for i, t in enumerate(rows_text)])
    results.sort(key=lambda x: x[0])
    return [r for _, r in results]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--input", required=True, type=Path,
                        help="Path to the published volume Excel.")
    parser.add_argument("--volume", required=True, type=int,
                        help="Volume number (used for the VolumeNumber column).")
    parser.add_argument("--output", type=Path, default=None,
                        help="Output path; default: ./output/labelled_vol<N>_<timestamp>.xlsx")
    parser.add_argument("--limit", type=int, default=None,
                        help="Label only the first N section rows (for dry-runs).")
    parser.add_argument("--concurrency", type=int, default=4,
                        help="Max in-flight rows. Each row = 3-7 LLM calls.")
    parser.add_argument("--model", default=DEFAULT_MODEL,
                        help=f"Claude model (default: {DEFAULT_MODEL}).")
    parser.add_argument("--log-level", default="INFO",
                        choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=args.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    src = load_published_volume(args.input)
    selected = select_rows(src, limit=args.limit, only_sections=True)
    logger.info("Will label %d rows (limit=%s, model=%s)", len(selected), args.limit, args.model)

    rows_text = [str(t) for t in selected["Text"].tolist()]
    row_labels = asyncio.run(_label_rows(
        rows_text, model=args.model, concurrency=args.concurrency,
    ))

    out_df = build_labelled_dataframe(selected, row_labels, volume=args.volume)

    if args.output is None:
        ts = time.strftime("%Y-%m-%d-%HH-%MM-%SS")
        args.output = _HERE / "output" / f"labelled_vol{args.volume}_{ts}.xlsx"

    write_labelled_excel(out_df, args.output)
    print(f"\nDone. Labelled Excel: {args.output}")
    print(f"Rows: {len(out_df)} | Errors: {sum(1 for r in row_labels if r.error)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
