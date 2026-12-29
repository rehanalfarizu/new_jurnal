"""Mark occupancy as missing while the camera was not yet running.

Author statement: the Raspberry Pi camera was not switched on before the
occupancy stream started. The cloud ingestion stored a missing camera block
as 0 (`people_count || 0`), so those zeros mean "no camera data", not
"no people". This step blanks them; it never fills or generates a value.
All other columns are copied unchanged.

Outputs:
  <masked.csv>  full recording, occupancy blank while the camera was inactive
  <window.csv>  only the rows from camera start onward (for the occupancy ablation)
  <audit.json>  rule, reason, cutoff and number of records affected

Usage: python mask_camera_inactive.py <workbook.csv> <masked.csv> <window.csv> <audit.json>
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

OCC = "Jumlah Orang"
RULE = "Rows recorded before the first non-zero occupancy reading are treated as camera-inactive."


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def camera_inactive_mask(frame: pd.DataFrame) -> pd.Series:
    """Return True for each row recorded while the camera was not running (see RULE).

    `frame["t"]` is the parsed UTC timestamp (sorted ascending) and
    `frame[OCC]` the raw occupancy (float, NaN for empty cells).
    """
    first_reading = frame.loc[frame[OCC] > 0, "t"].min()
    if pd.isna(first_reading):
        raise ValueError("no non-zero occupancy reading: camera start cannot be located")
    return frame["t"] < first_reading


def main(source: Path, masked_out: Path, window_out: Path, audit_out: Path) -> None:
    raw = pd.read_csv(source, dtype=str, keep_default_na=False)
    frame = raw.copy()
    frame["t"] = pd.to_datetime(frame["Timestamp"], utc=True, format="ISO8601")
    frame[OCC] = pd.to_numeric(frame[OCC].replace("", None))
    if not frame["t"].is_monotonic_increasing:
        raise ValueError("source must be in chronological order")

    inactive = camera_inactive_mask(frame).astype(bool)
    # A valid mask is True for a leading block and False afterwards, so it may
    # never switch from False back to True.
    if inactive.astype(int).diff().gt(0).any():
        raise ValueError("mask must be one contiguous block at the start")

    masked = raw.copy()
    masked.loc[inactive, OCC] = ""
    masked.to_csv(masked_out, index=False)
    raw.loc[~inactive].to_csv(window_out, index=False)

    before = frame.loc[inactive, OCC]
    audit = {
        "step": "occupancy_camera_inactive_to_missing",
        "rule": RULE,
        "reason": "Camera not running; cloud ingestion stored absent camera data as 0.",
        "camera_active_from_utc": frame.loc[~inactive, "t"].min().isoformat() if (~inactive).any() else None,
        "records_total": int(len(frame)),
        "records_masked": int(inactive.sum()),
        "masked_values_were_zero": int((before == 0).sum()),
        "masked_values_were_empty": int(before.isna().sum()),
        "masked_values_nonzero": int((before > 0).sum()),
        "window_records": int((~inactive).sum()),
        "values_generated": 0,
        "source_sha256": sha256(source),
        "masked_sha256": sha256(masked_out),
        "window_sha256": sha256(window_out),
    }
    audit_out.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:5]))
