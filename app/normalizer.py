import re
from itertools import product
from typing import Any

from bs4 import BeautifulSoup


MISSING_VALUES = {"", "-", "--", "...", "..", "n/a", "na", "null"}


def clean_text(value: Any) -> str | None:
    if value is None:
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return None if text.lower() in MISSING_VALUES else text


def clean_number(value: Any) -> int | float | str | None:
    text = clean_text(value)
    if text is None:
        return None
    candidate = text.replace(" ", "")
    if re.fullmatch(r"-?\d+", candidate):
        return int(candidate)
    if re.fullmatch(r"-?\d+[.,]\d+", candidate):
        return float(candidate.replace(",", "."))
    return text


def _expand_html_table(table: Any) -> list[list[str | None]]:
    grid: list[list[str | None]] = []
    spans: dict[tuple[int, int], tuple[str | None, int]] = {}

    for row_index, tr in enumerate(table.find_all("tr")):
        row: list[str | None] = []
        column = 0

        def fill_spans() -> None:
            nonlocal column
            while (row_index, column) in spans:
                value, remaining = spans[(row_index, column)]
                row.append(value)
                if remaining > 1:
                    spans[(row_index + 1, column)] = (value, remaining - 1)
                column += 1

        fill_spans()
        for cell in tr.find_all(["th", "td"], recursive=False):
            fill_spans()
            value = clean_text(cell.get_text(" ", strip=True))
            rowspan = int(cell.get("rowspan", 1))
            colspan = int(cell.get("colspan", 1))
            for offset in range(colspan):
                row.append(value)
                if rowspan > 1:
                    spans[(row_index + 1, column + offset)] = (value, rowspan - 1)
            column += colspan
        fill_spans()
        grid.append(row)

    width = max((len(row) for row in grid), default=0)
    return [row + [None] * (width - len(row)) for row in grid]


def normalize_static_html(html: str) -> dict[str, Any]:
    soup = BeautifulSoup(html or "", "html.parser")
    table = soup.find("table")
    if table is None:
        return {"columns": [], "rows": [], "row_count": 0}

    grid = _expand_html_table(table)
    if not grid:
        return {"columns": [], "rows": [], "row_count": 0}

    table_rows = table.find_all("tr")
    header_count = 0
    for table_row in table_rows:
        if table_row.find("th") is None:
            break
        header_count += 1
    header_count = max(1, header_count)

    columns: list[str] = []
    counts: dict[str, int] = {}
    for index in range(len(grid[0])):
        levels: list[str] = []
        for header_row in grid[:header_count]:
            value = clean_text(header_row[index])
            if value is not None and (not levels or levels[-1] != value):
                levels.append(value)
        base = " - ".join(levels) or f"kolom_{index + 1}"
        counts[base] = counts.get(base, 0) + 1
        columns.append(base if counts[base] == 1 else f"{base}_{counts[base]}")

    rows = [
        {column: clean_number(value) for column, value in zip(columns, row)}
        for row in grid[header_count:]
        if any(clean_text(value) is not None for value in row)
    ]
    return {"columns": columns, "rows": rows, "row_count": len(rows)}


def _items(payload: dict[str, Any], key: str, fallback: list[dict[str, Any]]) -> list[dict[str, Any]]:
    values = payload.get(key)
    return values if isinstance(values, list) and values else fallback


def normalize_dynamic_data(payload: dict[str, Any]) -> dict[str, Any]:
    variables = _items(payload, "var", [{"val": "", "label": None, "unit": None}])
    derived_variables = _items(payload, "turvar", [{"val": "", "label": None}])
    vertical_variables = _items(payload, "vervar", [{"val": "", "label": None}])
    periods = _items(payload, "tahun", [{"val": "", "label": None}])
    derived_periods = _items(payload, "turtahun", [{"val": "", "label": None}])
    content = payload.get("datacontent") or {}

    combinations: dict[str, tuple[dict[str, Any], ...]] = {}
    for combination in product(
        vertical_variables, variables, derived_variables, periods, derived_periods
    ):
        key = "".join(str(item.get("val", "")) for item in combination)
        combinations[key] = combination

    rows: list[dict[str, Any]] = []
    for content_key, raw_value in content.items():
        combination = combinations.get(str(content_key))
        if combination is None:
            continue
        vertical, variable, derived_variable, period, derived_period = combination
        rows.append(
            {
                "wilayah_kode": vertical.get("val"),
                "wilayah": vertical.get("label"),
                "indikator_kode": variable.get("val"),
                "indikator": variable.get("label"),
                "kategori_kode": derived_variable.get("val"),
                "kategori": derived_variable.get("label"),
                "periode_kode": period.get("val"),
                "periode": period.get("label"),
                "subperiode_kode": derived_period.get("val"),
                "subperiode": derived_period.get("label"),
                "nilai": clean_number(raw_value),
                "satuan": variable.get("unit"),
            }
        )

    columns = [
        "wilayah_kode", "wilayah", "indikator_kode", "indikator",
        "kategori_kode", "kategori", "periode_kode", "periode",
        "subperiode_kode", "subperiode", "nilai", "satuan",
    ]
    return {
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "unmatched_count": max(0, len(content) - len(rows)),
        "metadata": payload.get("metadata") or {},
    }
