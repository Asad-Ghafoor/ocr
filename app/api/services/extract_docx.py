from docx import Document
import pandas as pd


def extract_tables_from_docx(path: str) -> list[dict]:
    doc = Document(path)
    tables_json = []
    for table_number, table in enumerate(doc.tables, start=1):
        data = []
        for row in table.rows:
            data.append([cell.text.strip() for cell in row.cells])
        df = pd.DataFrame(data[1:], columns=data[0])
        table_json = df.to_dict(orient="records")
        tables_json.append(
            {
                "page_number": (table_number - 1) // 40 + 1,
                "table_number": table_number,
                "json_data": table_json,
            }
        )
    return tables_json


def extract_text_from_docx(path: str) -> list[dict]:
    doc = Document(path)
    result = []
    for i, para in enumerate(doc.paragraphs):
        if para.text.strip():
            result.append({"page": i // 40 + 1, "text": para.text.strip()})
    return result
