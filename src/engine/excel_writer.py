import pandas as pd
from openpyxl import load_workbook
from pathlib import Path
from copy import copy


class ExcelWriter:

    @staticmethod
    def save_dataframe(df: pd.DataFrame, file_path: str, sheet_name: str = 'Sheet1'):
        df.to_excel(file_path, sheet_name=sheet_name, index=False)

    @staticmethod
    def update_excel(file_path: str, sheet_name: str, updates: list[dict], target_col_name: str, value_col_name: str):
        """
        Updates specific cells in an existing Excel file preserving formatting.
        updates: list of {'row_index': int, 'new_value': any}
        """
        wb = load_workbook(file_path)
        if sheet_name not in wb.sheetnames:
            raise ValueError(f"Sheet '{sheet_name}' not found in {file_path}")

        ws = wb[sheet_name]

        header_row = [cell.value for cell in ws[1]]
        if target_col_name in header_row:
            col_idx = header_row.index(target_col_name) + 1
        else:
            raise ValueError(f"Column '{target_col_name}' not found in sheet")

        for update in updates:
            row_idx = update['row_index'] + 2  # +1 for header, +1 for 1-based
            ws.cell(row=row_idx, column=col_idx, value=update['new_value'])

        wb.save(file_path)
        wb.close()

    @staticmethod
    def save_as_new(source_path: str, output_path: str, sheet_name: str,
                    updates: list[dict], target_col_name: str):
        import shutil
        shutil.copy2(source_path, output_path)
        ExcelWriter.update_excel(output_path, sheet_name, updates, target_col_name, target_col_name)

    @staticmethod
    def export_report(report_data: list[dict], output_path: str):
        df = pd.DataFrame(report_data)
        df.to_excel(output_path, index=False, sheet_name='Sync Report')
