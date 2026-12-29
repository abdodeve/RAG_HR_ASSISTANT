"""Read the Excel files and turn each data row into one sentence (decision D-004).

Facts about these files (see docs/DATA_OVERVIEW.md):
- row 1 is a merged title, the real header is row 2, data starts on row 3;
- formula cells have no stored value, so pandas reads them as empty;
- TOTAL rows are only formulas.
"""

from pathlib import Path

import openpyxl
import pandas as pd

HEADER_ROW_OFFSET = 3  # pandas index 0 is Excel row 3 (row 1 = title, row 2 = header)

# Columns whose Excel formula has no stored value: we rebuild them from plain numbers.
# Each function gets one row and all the data rows of the sheet (without TOTAL).
COMPUTED_COLUMNS = {
    "Headcount by Department": {
        "Attrition %": lambda row, data: row["Terminated"] / row["Total Employees"],
    },
    "Location Breakdown": {
        "% of Total": lambda row, data: row["Headcount"] / data["Headcount"].sum(),
    },
    "Department Summary": {
        "% Ready for Promotion": lambda row, data: (
            (row["Outstanding"] + row["Exceeds Exp."]) / row["Employees Reviewed"]
        ),
    },
    "Score Distribution": {
        "% of Total": lambda row, data: row["Count"] / data["Count"].sum(),
    },
}

# Which column names the row. Default: the first column.
KEY_COLUMNS = {"Top Performers": "Employee"}


def format_value(value, column: str) -> str:
    """Numbers get thousands separators; computed percentages show as 5.9%."""
    if hasattr(value, "item"):  # numpy number -> plain Python number
        value = value.item()
    if column.startswith("%") or column.endswith("%"):
        return f"{value:.1%}"
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


def row_to_sentence(sheet: str, title: str, key_column: str, row: dict) -> str:
    """One data row -> one sentence. Empty (NaN) cells are skipped, never invented."""
    parts = [
        f"{column} {format_value(value, column)}"
        for column, value in row.items()
        if column != key_column and not pd.isna(value)
    ]
    return f"{sheet} ({title}): {row[key_column]}: " + ", ".join(parts) + "."


def parse_excel(path: Path) -> list[dict]:
    """One dict per data row: {'sheet', 'title', 'row' (Excel row number), 'text'}."""
    workbook = openpyxl.load_workbook(path)
    titles = {ws.title: ws["A1"].value for ws in workbook.worksheets}
    workbook.close()

    # dtype=object: do NOT let pandas guess types. Otherwise the text '+2' becomes the number 2
    # and the plus sign is lost (this really happened in the 'vs FY2023' column).
    sheets = pd.read_excel(path, sheet_name=None, header=1, dtype=object)

    results = []
    for sheet, frame in sheets.items():
        is_total = frame.iloc[:, 0].astype(str).str.upper().str.startswith("TOTAL")
        data = frame[~is_total]  # keeps the original index, so row numbers stay correct
        key_column = KEY_COLUMNS.get(sheet, frame.columns[0])
        for index, row in data.iterrows():
            row = row.to_dict()
            for column, rebuild in COMPUTED_COLUMNS.get(sheet, {}).items():
                row[column] = rebuild(row, data)
            results.append(
                {
                    "sheet": sheet,
                    "title": titles[sheet],
                    "row": index + HEADER_ROW_OFFSET,
                    "text": row_to_sentence(sheet, titles[sheet], key_column, row),
                }
            )
    return results
