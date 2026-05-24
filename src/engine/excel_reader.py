import pandas as pd
from pathlib import Path


class ExcelReader:

    SUPPORTED_EXTENSIONS = {'.xlsx', '.xls'}

    @staticmethod
    def validate_file(file_path: str) -> bool:
        path = Path(file_path)
        return path.exists() and path.suffix.lower() in ExcelReader.SUPPORTED_EXTENSIONS

    @staticmethod
    def get_sheet_names(file_path: str) -> list[str]:
        xl = pd.ExcelFile(file_path)
        return xl.sheet_names

    @staticmethod
    def get_columns(file_path: str, sheet_name: str) -> list[str]:
        df = pd.read_excel(file_path, sheet_name=sheet_name, nrows=0)
        return df.columns.tolist()

    @staticmethod
    def read_sheet(file_path: str, sheet_name: str, columns: list[str] | None = None) -> pd.DataFrame:
        df = pd.read_excel(file_path, sheet_name=sheet_name, engine=ExcelReader._engine_for(file_path))
        if columns:
            resolved = []
            for col in columns:
                if isinstance(col, int):
                    if 0 <= col < len(df.columns):
                        resolved.append(df.columns[col])
                elif col in df.columns:
                    resolved.append(col)
            df = df[resolved]
        return df

    @staticmethod
    def read_column(file_path: str, sheet_name: str, column) -> pd.Series:
        df = pd.read_excel(file_path, sheet_name=sheet_name, engine=ExcelReader._engine_for(file_path))
        if isinstance(column, int):
            if 0 <= column < len(df.columns):
                return df.iloc[:, column]
            raise ValueError(f"Column index {column} out of range (0-{len(df.columns) - 1})")
        if column in df.columns:
            return df[column]
        raise ValueError(f"Column '{column}' not found. Available: {df.columns.tolist()}")

    @staticmethod
    def get_row_count(file_path: str, sheet_name: str) -> int:
        df = pd.read_excel(file_path, sheet_name=sheet_name, engine=ExcelReader._engine_for(file_path))
        return len(df)

    @staticmethod
    def _engine_for(file_path: str) -> str:
        return 'xlrd' if Path(file_path).suffix.lower() == '.xls' else 'openpyxl'
