"""Convert the source workbook to CSV without changing any cell value.

Each cell's text is copied verbatim. Empty or absent cells become empty CSV
fields (missing), never zero. Rows are not sorted, filtered, filled or shifted.
Uses only the standard library so the conversion has no hidden dependency.

Usage: python xlsx_to_csv.py <workbook.xlsx> <output.csv> <audit.json>
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
SHEET = "xl/worksheets/sheet1.xml"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def column_index(ref: str | None) -> int:
    match = re.match(r"[A-Z]+", ref or "")
    if match is None:
        raise ValueError(f"cell without a column reference: {ref!r}")
    letters = match.group(0)
    index = 0
    for letter in letters:
        index = index * 26 + (ord(letter) - 64)
    return index - 1


def shared_strings(archive: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in archive.namelist():
        return []
    root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
    return ["".join(t.text or "" for t in si.iter(f"{NS}t")) for si in root.iter(f"{NS}si")]


def cell_text(cell: ET.Element, strings: list[str]) -> str:
    kind = cell.get("t")
    if kind == "inlineStr":
        return "".join(t.text or "" for t in cell.iter(f"{NS}t"))
    value = cell.find(f"{NS}v")
    if value is None or value.text is None:
        return ""
    if kind == "s":
        return strings[int(value.text)]
    return value.text


def read_rows(workbook: Path):
    with zipfile.ZipFile(workbook) as archive:
        strings = shared_strings(archive)
        with archive.open(SHEET) as sheet:
            for _, element in ET.iterparse(sheet):
                if element.tag != f"{NS}row":
                    continue
                cells: dict[int, str] = {}
                for cell in element.iter(f"{NS}c"):
                    cells[column_index(cell.get("r"))] = cell_text(cell, strings)
                width = max(cells) + 1 if cells else 0
                yield [cells.get(i, "") for i in range(width)]
                element.clear()


def main(workbook: Path, output: Path, audit_path: Path) -> None:
    rows = read_rows(workbook)
    header = next(rows)
    empty_counts = {name: 0 for name in header}
    zero_counts = {name: 0 for name in header}
    count = 0
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        for row in rows:
            row = (row + [""] * len(header))[: len(header)]
            for name, value in zip(header, row):
                if value.strip() == "":
                    empty_counts[name] += 1
                elif value.strip() in {"0", "0.0"}:
                    zero_counts[name] += 1
            writer.writerow(row)
            count += 1
    audit = {
        "source_workbook": workbook.name,
        "source_sha256": sha256(workbook),
        "output_csv": output.name,
        "output_sha256": sha256(output),
        "data_rows": count,
        "header": header,
        "empty_cells_per_column": empty_counts,
        "zero_cells_per_column": zero_counts,
        "transformation": "verbatim cell text; empty cells kept empty; no sort, fill, shift or filter",
    }
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    audit_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
