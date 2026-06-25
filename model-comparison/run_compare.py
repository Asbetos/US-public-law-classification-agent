"""Resumable 3-model comparison runner.

Runs the UNCHANGED labelling pipeline (label_csv.py) for three Claude models
over two 600-row test volumes, then collates each (model, volume) into one
workbook. Designed for the usage-limited subscription path: work is chunked and
every completed chunk is persisted, so an interrupted run resumes exactly where
it stopped — just re-run this script.

Nothing about the prompts or the labelling logic is touched; this only splits
inputs, invokes label_csv.py / collate.py as subprocesses with different
--model and --output, and tracks which chunks are done by their presence on disk.

Layout (all under model-comparison/):
  chunks/<vol>/chunk_NNN.csv              split inputs (Order column ensured)
  runs/<model>/<vol>/chunk_NNN.xlsx       per-chunk labelled output (the resume marker)
  collated/<model>_<vol>.xlsx             collated per (model, volume)

Usage:
  python model-comparison/run_compare.py            # run/resume everything
  python model-comparison/run_compare.py --status   # show progress, run nothing
  python model-comparison/run_compare.py --models opus --volumes vol95
  python model-comparison/run_compare.py --collate-only
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
PIPE = ROOT.parent                       # text-classification-pipeline/
PY = sys.executable

MODELS = {                               # short key -> model id
    "opus": "claude-opus-4-8",
    "sonnet": "claude-sonnet-4-6",
    "haiku": "claude-haiku-4-5",
}
VOLUMES = {                              # vol key -> (source csv, volume number)
    "vol95": (PIPE / "input" / "vol-test-set.csv", 95),
    "vol133": (PIPE / "input" / "vol-test-set-v2.csv", 133),
}
CHUNK_SIZE = 25                          # rows per chunk (small = less lost on interruption)


def ensure_chunks(volkey: str) -> int:
    """Split a volume CSV into chunk_NNN.csv, ensuring an Order column. Idempotent."""
    src, _ = VOLUMES[volkey]
    cdir = ROOT / "chunks" / volkey
    df = pd.read_csv(src, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    # Ensure a clean 1..N Order so collate.py can sort + report coverage.
    if "Order" not in df.columns or (df["Order"].astype(str).str.strip() == "").any():
        df["Order"] = [str(i + 1) for i in range(len(df))]
    n_chunks = (len(df) + CHUNK_SIZE - 1) // CHUNK_SIZE
    cdir.mkdir(parents=True, exist_ok=True)
    existing = sorted(cdir.glob("chunk_*.csv"))
    if len(existing) == n_chunks:
        return n_chunks  # already split
    for c in existing:
        c.unlink()
    for i in range(n_chunks):
        part = df.iloc[i * CHUNK_SIZE:(i + 1) * CHUNK_SIZE]
        part.to_csv(cdir / f"chunk_{i:03d}.csv", index=False, encoding="utf-8-sig")
    print(f"[chunks] {volkey}: {len(df)} rows -> {n_chunks} chunks of {CHUNK_SIZE}")
    return n_chunks


def csv_records(path: Path) -> int:
    """True number of CSV records (not physical lines — Text has embedded newlines)."""
    return len(pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False))


MAX_ERR_RATE = 0.2  # >20% errored = usage-limit damage (redo); a few = genuine model parse-failures (accept)


def _xlsx_clean(path: Path, expected_rows: int) -> bool:
    """True iff the file is full-size AND not error-riddled.
    A handful of ERROR rows are real model parse-failures (e.g. Haiku failing to
    emit valid JSON on a hard row) and are accepted as a genuine 'no parseable
    answer' outcome. An all/mostly-error file is usage-limit damage -> must redo."""
    try:
        d = pd.read_excel(path, engine="openpyxl", dtype=str)
    except Exception:
        return False
    if len(d) != expected_rows:
        return False
    if "Notes" in d.columns and expected_rows:
        errs = int(d["Notes"].fillna("").str.contains("ERROR").sum())
        return (errs / expected_rows) <= MAX_ERR_RATE
    return True


def chunk_done(out: Path, expected_rows: int) -> bool:
    return out.exists() and _xlsx_clean(out, expected_rows)


def cell_complete(mkey: str, volkey: str) -> bool:
    """A (model, volume) is done if its collated workbook already has all rows.
    Lets us reuse a pre-existing labelled file (e.g. the prior Opus/Vol-95 run)
    by dropping it in as collated/<model>_<vol>.xlsx — no re-labelling."""
    out = ROOT / "collated" / f"{mkey}_{volkey}.xlsx"
    return out.exists() and _xlsx_clean(out, csv_records(VOLUMES[volkey][0]))


def run_model_volume(mkey: str, mid: str, volkey: str, concurrency: int) -> tuple[int, int, bool]:
    """Run all missing chunks for one (model, volume). Returns (done, total, halted)."""
    _, volnum = VOLUMES[volkey]
    cdir = ROOT / "chunks" / volkey
    odir = ROOT / "runs" / mkey / volkey
    odir.mkdir(parents=True, exist_ok=True)
    chunks = sorted(cdir.glob("chunk_*.csv"))
    done = 0
    fails = 0
    for cf in chunks:
        out = odir / (cf.stem + ".xlsx")
        expected = csv_records(cf)
        if chunk_done(out, expected):
            done += 1
            continue
        cmd = [PY, str(PIPE / "label_csv.py"), "--input", str(cf), "--output", str(out),
               "--model", mid, "--volume", str(volnum), "--concurrency", str(concurrency),
               "--log-level", "WARNING"]
        print(f"[run] {mkey}/{volkey}/{cf.name} ({expected} rows) ...", flush=True)
        r = subprocess.run(cmd, cwd=str(PIPE))
        if r.returncode != 0 or not chunk_done(out, expected):
            if out.exists():
                out.unlink()  # don't leave an error/partial file behind — re-run cleanly later
            fails += 1
            print(f"[FAIL] {mkey}/{volkey}/{cf.name} rc={r.returncode} "
                  f"(likely a usage limit or transient error)")
            if fails >= 2:  # consecutive trouble -> stop so the user can resume later
                print(f"[HALT] {mkey}/{volkey}: stopping after {fails} failures; re-run to resume.")
                return done, len(chunks), True
        else:
            fails = 0
            done += 1
    return done, len(chunks), False


def collate(mkey: str, volkey: str) -> None:
    _, volnum = VOLUMES[volkey]
    glob = str(ROOT / "runs" / mkey / volkey / "chunk_*.xlsx")
    out = ROOT / "collated" / f"{mkey}_{volkey}.xlsx"
    out.parent.mkdir(parents=True, exist_ok=True)
    src = VOLUMES[volkey][0]
    expected = csv_records(src)
    subprocess.run([PY, str(PIPE / "collate.py"), "--glob", glob, "--out", str(out),
                    "--expected", str(expected)], cwd=str(PIPE))


def status() -> None:
    print(f"\n{'model':<8}{'volume':<9}{'chunks':>10}{'rows':>8}{'collated':>14}")
    for mkey in MODELS:
        for volkey in VOLUMES:
            cdir = ROOT / "chunks" / volkey
            odir = ROOT / "runs" / mkey / volkey
            total = len(list(cdir.glob("chunk_*.csv"))) if cdir.exists() else 0
            done = len(list(odir.glob("chunk_*.xlsx"))) if odir.exists() else 0
            rows = 0
            for x in odir.glob("chunk_*.xlsx") if odir.exists() else []:
                try: rows += len(pd.read_excel(x, engine="openpyxl", dtype=str))
                except Exception: pass
            coll = "complete" if cell_complete(mkey, volkey) else "—"
            print(f"{mkey:<8}{volkey:<9}{f'{done}/{total}':>10}{rows:>8}{coll:>14}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", choices=list(MODELS), default=list(MODELS))
    ap.add_argument("--volumes", nargs="*", choices=list(VOLUMES), default=list(VOLUMES))
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--chunk-size", type=int, default=None)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--collate-only", action="store_true")
    args = ap.parse_args()
    if args.chunk_size:
        global CHUNK_SIZE
        CHUNK_SIZE = args.chunk_size

    for volkey in args.volumes:
        ensure_chunks(volkey)

    if args.status:
        status()
        return 0

    for mkey in args.models:
        for volkey in args.volumes:
            if cell_complete(mkey, volkey):
                print(f"[reuse] {mkey}/{volkey}: collated already complete "
                      f"({csv_records(VOLUMES[volkey][0])} rows) — skipping")
                continue
            if not args.collate_only:
                done, total, halted = run_model_volume(mkey, MODELS[mkey], volkey, args.concurrency)
                print(f"[done] {mkey}/{volkey}: {done}/{total} chunks")
                if halted:
                    status()
                    return 2  # signal: resume needed
            # collate whatever is complete so far
            collate(mkey, volkey)

    # refresh the comparison report + dashboard data from whatever is collated
    subprocess.run([PY, str(ROOT / "score_compare.py")], cwd=str(PIPE))
    status()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
