import pandas as pd
from pathlib import Path

def extract_tables_from_xlsx(file_path: str) -> list[pd.DataFrame]:
    xls = pd.ExcelFile(file_path)
    tables = []
    for sheet in xls.sheet_names:
        df = xls.parse(sheet)
        df['source_sheet'] = sheet
        tables.append(df)
    
    print(f"Extracted {len(tables)} tables from {file_path}")
    print(tables , "tables")
    return tables
