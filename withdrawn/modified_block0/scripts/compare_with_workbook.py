"""Compare the withdrawn analysis CSV (block 0) with the source workbook, row by row.

Both files hold 92,160 rows in the same order. The script reports the constant
timestamp shift and, per value column, how many rows differ and what the
workbook held in those rows.

Usage (from the repository root):
  python withdrawn/modified_block0/scripts/compare_with_workbook.py \
      data/source/sensor_data_workbook.csv \
      withdrawn/modified_block0/data/sensor_data_block0.csv \
      withdrawn/modified_block0/workbook_comparison.csv
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

VALUE_COLUMNS = ["Suhu (C)", "Kelembaban (%)", "Tegangan (V)", "Arus (A)", "Daya (W)", "Jumlah Orang"]


def main(workbook_csv: Path, block_csv: Path, output_csv: Path) -> None:
    workbook = pd.read_csv(workbook_csv)
    block = pd.read_csv(block_csv)
    if len(workbook) != len(block):
        raise ValueError(f"row counts differ: {len(workbook)} vs {len(block)}")

    shift = pd.to_datetime(workbook["Timestamp"], utc=True, format="ISO8601") - pd.to_datetime(
        block["Timestamp"]
    ).dt.tz_localize("UTC")
    shifts = shift.dt.round("1s").value_counts()

    rows = [{
        "column": "Timestamp",
        "rows_compared": len(workbook),
        "rows_differing": int((shift != pd.Timedelta(0)).sum()),
        "workbook_value_zero": "",
        "workbook_value_empty": "",
        "workbook_value_other": "",
        "note": "; ".join(f"shift {k} in {v} rows" for k, v in shifts.items()),
    }]
    for column in VALUE_COLUMNS:
        source, analysed = workbook[column], block[column]
        differ = ~((source == analysed) | (source.isna() & analysed.isna()))
        rows.append({
            "column": column,
            "rows_compared": len(workbook),
            "rows_differing": int(differ.sum()),
            "workbook_value_zero": int((differ & (source == 0)).sum()),
            "workbook_value_empty": int((differ & source.isna()).sum()),
            "workbook_value_other": int((differ & source.notna() & (source != 0)).sum()),
            "note": "",
        })

    table = pd.DataFrame(rows)
    table.to_csv(output_csv, index=False)
    print(table.to_string(index=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
