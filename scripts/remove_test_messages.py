"""Remove the manual test messages from the converted workbook CSV.

Author statement: the author, together with the supervising lecturer, sent two
manual test messages while testing the system. They are not sensor
readings, so they are removed. Every other row is copied unchanged.

The rows are identified by the author's record of their timestamps. The data
must corroborate that record, or the script stops:
  * each listed timestamp occurs exactly once;
  * the listed rows are exactly the rows with power >= 100 W (every sensor
    reading in the recording is below 100 W);
  * in each listed row power equals voltage x current exactly.

Usage: python remove_test_messages.py <workbook.csv> <clean.csv> <audit.json>
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

TEST_MESSAGES = {
    "2026-05-19T17:10:55.4184785Z": "manual test message (author statement)",
    "2026-05-23T15:01:30.2009625Z": "manual test message (author statement)",
}
RULE = "Rows the author identifies as manual test messages (sent with the supervising lecturer) are removed."
POWER_CHECK_W = 100.0


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(source: Path, clean: Path, audit: Path) -> None:
    frame = pd.read_csv(source, dtype=str, keep_default_na=False)
    listed = frame["Timestamp"].isin(TEST_MESSAGES)
    counts = frame.loc[listed, "Timestamp"].value_counts()
    missing = [ts for ts in TEST_MESSAGES if counts.get(ts, 0) != 1]
    if missing:
        raise SystemExit(f"listed test message not found exactly once: {missing}")

    volts, amps, watts = (pd.to_numeric(frame[c]) for c in ("Tegangan (V)", "Arus (A)", "Daya (W)"))
    high_power = watts >= POWER_CHECK_W
    if not high_power.equals(listed):
        raise SystemExit("rows with power >= 100 W differ from the listed test messages")
    if not ((volts * amps).round(6) == watts.round(6))[listed].all():
        raise SystemExit("a listed row does not satisfy power = voltage x current")

    removed = frame[listed]
    frame[~listed].to_csv(clean, index=False)
    report = {
        "step": "remove_manual_test_messages",
        "rule": RULE,
        "reason": "Not sensor readings: sent manually by the author and the supervising lecturer "
                  "to test the system.",
        "corroboration": [
            "each listed timestamp occurs exactly once",
            f"the listed rows are exactly the rows with power >= {POWER_CHECK_W:g} W",
            "power = voltage x current exactly in each listed row",
        ],
        "rows_in": int(len(frame)),
        "rows_removed": int(listed.sum()),
        "rows_out": int((~listed).sum()),
        "values_generated": 0,
        "removed_rows": [
            {**row, "note": TEST_MESSAGES[row["Timestamp"]]} for row in removed.to_dict(orient="records")
        ],
        "input_sha256": sha256(source),
        "output_sha256": sha256(clean),
    }
    audit.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({k: report[k] for k in ("rows_in", "rows_removed", "rows_out")}))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*(Path(arg) for arg in sys.argv[1:]))
