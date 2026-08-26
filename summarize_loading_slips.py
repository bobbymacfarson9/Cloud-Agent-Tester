#!/usr/bin/env python3
"""Summarize the egg-room loading slip workbooks and traceability inputs.

This is a lightweight inspection tool for the data files in this repository.
It reads every ``*.xlsx`` loading slip plus ``SQF_Traceability_Inputs.csv`` and
prints a summary, which doubles as a quick way to confirm the toolchain
(pandas + openpyxl) can read the real data.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import openpyxl
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent
TRACEABILITY_CSV = "SQF_Traceability_Inputs.csv"


def find_workbooks(root: Path) -> list[Path]:
    """Return all loading-slip workbooks, skipping virtualenv/temp files."""
    workbooks = [
        p
        for p in sorted(root.glob("*.xlsx"))
        if not p.name.startswith("~$")
    ]
    return workbooks


def read_week_prepared(worksheet) -> object | None:
    """Find the value next to a 'Week Prepared' label, if present."""
    for row in worksheet.iter_rows(min_row=1, max_row=5, max_col=8):
        for cell in row:
            if isinstance(cell.value, str) and "week prepared" in cell.value.lower():
                # The week number sits in a nearby cell on the same row.
                for offset in range(cell.column + 1, cell.column + 4):
                    neighbor = worksheet.cell(row=cell.row, column=offset).value
                    if neighbor is not None:
                        return neighbor
    return None


def summarize_workbook(path: Path) -> dict:
    workbook = openpyxl.load_workbook(path, data_only=True, read_only=True)
    sheet_names = workbook.sheetnames
    week = None
    for candidate in ("Total", *sheet_names):
        if candidate in workbook.sheetnames:
            week = read_week_prepared(workbook[candidate])
            if week is not None:
                break
    workbook.close()
    return {
        "file": path.name,
        "sheets": len(sheet_names),
        "sheet_names": ", ".join(sheet_names),
        "week_prepared": week,
    }


def summarize_traceability(root: Path) -> pd.DataFrame | None:
    csv_path = root / TRACEABILITY_CSV
    if not csv_path.exists():
        return None
    return pd.read_csv(csv_path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=REPO_ROOT,
        help="Directory to scan for workbooks (defaults to the repo root).",
    )
    args = parser.parse_args(argv)
    root: Path = args.root

    workbooks = find_workbooks(root)
    print(f"Scanning: {root}")
    print(f"Found {len(workbooks)} loading-slip workbook(s)\n")

    rows = [summarize_workbook(path) for path in workbooks]
    if rows:
        summary = pd.DataFrame(rows)
        with pd.option_context("display.max_rows", None, "display.width", 200):
            print(summary.to_string(index=False))

    traceability = summarize_traceability(root)
    if traceability is not None:
        print(f"\n{TRACEABILITY_CSV}: {len(traceability)} row(s), "
              f"columns = {list(traceability.columns)}")
        print(traceability.to_string(index=False))
    else:
        print(f"\n{TRACEABILITY_CSV} not found.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
