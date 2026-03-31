"""Minimal Excel export pack builder."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook


def build_excel_pack(
    output_path: Path,
    devices_df: pd.DataFrame,
    teardowns_df: pd.DataFrame,
    complexity_df: pd.DataFrame,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "devices"

    for col, name in enumerate(devices_df.columns, start=1):
        ws.cell(row=1, column=col, value=name)

    for row_idx, row in enumerate(devices_df.itertuples(index=False), start=2):
        for col_idx, val in enumerate(row, start=1):
            ws.cell(row=row_idx, column=col_idx, value=val)

    ws2 = wb.create_sheet("teardowns")
    for col, name in enumerate(teardowns_df.columns, start=1):
        ws2.cell(row=1, column=col, value=name)
    for row_idx, row in enumerate(teardowns_df.itertuples(index=False), start=2):
        for col_idx, val in enumerate(row, start=1):
            ws2.cell(row=row_idx, column=col_idx, value=val)

    ws3 = wb.create_sheet("complexity")
    for col, name in enumerate(complexity_df.columns, start=1):
        ws3.cell(row=1, column=col, value=name)
    for row_idx, row in enumerate(complexity_df.itertuples(index=False), start=2):
        for col_idx, val in enumerate(row, start=1):
            ws3.cell(row=row_idx, column=col_idx, value=val)

    wb.save(str(output_path))
    return output_path
