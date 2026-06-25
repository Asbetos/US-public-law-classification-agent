"""Collate completed chunk xlsx files into one labelled workbook, in Order.

Globs output/chunks/chunk_*.xlsx, concatenates, sorts by the numeric Order
column, and writes the combined file. Reports Order coverage and any gaps so
an interrupted run is obvious. Re-running after a resumed chunk auto-includes
the new chunk.

Usage::
    python collate.py --out output/vol-test-set-labelled.xlsx
"""
from __future__ import annotations

import argparse
import glob
from pathlib import Path

import pandas as pd


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--glob", default="output/chunks/chunk_*.xlsx")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--expected", type=int, default=600, help="Expected full Order range max.")
    args = p.parse_args()

    files = sorted(glob.glob(args.glob))
    if not files:
        raise SystemExit(f"No chunk files matched {args.glob!r}")
    frames = []
    for f in files:
        df = pd.read_excel(f, engine="openpyxl", dtype=str)
        frames.append(df)
        print(f"  {f}: {len(df)} rows x {len(df.columns)} cols")

    combined = pd.concat(frames, ignore_index=True)
    # Sort by numeric Order to restore original input order.
    combined["_ord"] = pd.to_numeric(combined["Order"], errors="coerce")
    combined = combined.sort_values("_ord", kind="stable").drop(columns="_ord").reset_index(drop=True)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.out.with_suffix(args.out.suffix + ".tmp")
    combined.to_excel(tmp, index=False, engine="openpyxl")
    tmp.replace(args.out)

    orders = sorted(int(x) for x in pd.to_numeric(combined["Order"], errors="coerce").dropna())
    present = set(orders)
    full = set(range(1, args.expected + 1))
    missing = sorted(full - present)
    dups = len(orders) - len(present)

    # Compress missing into ranges for a readable report.
    def _ranges(nums):
        out, s = [], None
        for i, n in enumerate(nums):
            if s is None:
                s = prev = n
            elif n == prev + 1:
                prev = n
            else:
                out.append((s, prev)); s = prev = n
        if s is not None:
            out.append((s, prev))
        return ", ".join(f"{a}" if a == b else f"{a}-{b}" for a, b in out)

    errs = combined["Notes"].fillna("").str.contains("ERROR").sum() if "Notes" in combined else 0
    print(f"\nWrote {args.out}")
    print(f"Rows: {len(combined)} | cols: {len(combined.columns)} | duplicate Orders: {dups}")
    print(f"Order coverage: {len(present)}/{args.expected}")
    print(f"Missing Orders: {_ranges(missing) if missing else 'none'}")
    print(f"Rows with ERROR in Notes: {errs}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
