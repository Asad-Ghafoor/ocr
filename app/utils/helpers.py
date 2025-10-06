import math
from typing import Any
import pandas as pd
import json
from fpdf import FPDF
from bson import ObjectId
from datetime import datetime


def extract_tables_from_xlsx(path):
    xls = pd.ExcelFile(path)
    return [xls.parse(sheet) for sheet in xls.sheet_names]


def save_data_as_json(data, filename):
    json_path = f"app/data/{filename}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    return json_path


def save_data_as_pdf(data, filename):
    pdf_path = f"app/data/{filename}.pdf"
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=10)
    pdf.set_font("Arial", size=10)

    if not data:
        return pdf_path

    headers = list(data[0].keys())

    col_widths = []
    for header in headers:
        max_width = pdf.get_string_width(header)
        for row in data:
            cell_value = str(row.get(header, ""))
            max_width = max(max_width, pdf.get_string_width(cell_value))
        col_widths.append(min(max_width + 6, 60))

    pdf.set_font("Arial", "B", 10)
    for i, header in enumerate(headers):
        pdf.cell(col_widths[i], 10, header, border=1, ln=0, align="C")
    pdf.ln()

    pdf.set_font("Arial", "", 10)
    for row in data:
        for i, header in enumerate(headers):
            cell_value = str(row.get(header, ""))
            pdf.cell(col_widths[i], 10, cell_value, border=1, ln=0, align="L")
        pdf.ln()

    pdf.output(pdf_path)
    return pdf_path


async def calculate_file_size(content):
    try:
        file_size_bytes = len(content)
        file_size_mb = round(file_size_bytes / (1024 * 1024), 2)
        return file_size_mb
    except Exception as e:
        print(f"Error calculating file size: {e}")
        return None


def serialize_document(doc):
    """
    Serialize MongoDB document to make it JSON serializable.
    Handles ObjectId and datetime objects.
    """
    if doc is None:
        return None

    result = {}
    for key, value in doc.items():
        if isinstance(value, ObjectId):
            result[key] = str(value)
        elif isinstance(value, datetime):
            result[key] = value.isoformat()
        elif isinstance(value, dict):
            result[key] = serialize_document(value)
        elif isinstance(value, list):
            result[key] = [
                (
                    serialize_document(item)
                    if isinstance(item, dict)
                    else (
                        str(item)
                        if isinstance(item, ObjectId)
                        else item.isoformat() if isinstance(item, datetime) else item
                    )
                )
                for item in value
            ]
        else:
            result[key] = value

    return result


def clean_invalid_floats(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: clean_invalid_floats(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [clean_invalid_floats(item) for item in obj]
    elif isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
    return obj


def serialize_mongo_document(doc):
    doc["_id"] = str(doc["_id"])
    return doc

