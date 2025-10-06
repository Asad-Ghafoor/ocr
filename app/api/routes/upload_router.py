import json
from fastapi import APIRouter, UploadFile, File
from fastapi.responses import JSONResponse
from app.api.services.extract_xlsx import extract_tables_from_xlsx
from app.api.services.extract_docx import (
    extract_tables_from_docx,
    extract_text_from_docx,
)
from app.core.envconfig import settings
from app.api.services.vectorstore import vectorize_data
from app.api.services.save_data import save_to_extracted_tables
from app.utils.helpers import calculate_file_size
from app.utils.pdf import extract_pdf_tables
from app.constants.messages import (
    NO_TABLES_XLSX,
    NO_TABLES_PDF,
    FILE_UPLOAD_SUCCESS,
    PDF_UPLOAD_SUCCESS,
    UNSUPPORTED_FILE_FORMAT,
)
import pandas as pd
import os
from typing import List

router = APIRouter()
VECTOR_PATH = settings.VECTOR_PATH


async def process_excel_file(file_content, filename, file_size_mb):
    """Process Excel files (.xlsx, .xls)"""
    data_dir = "app/data"
    os.makedirs(data_dir, exist_ok=True)
    path = os.path.join(data_dir, filename)
    try:
        with open(path, "wb") as f:
            f.write(file_content)
    except Exception as e:
        print(f"Error writing file: {e}")
        return {
            "status": "error",
            "message": f"Error saving file: {str(e)}",
            "filename": filename,
            "status_code": 500,
        }

    data = []
    tables = extract_tables_from_xlsx(path)
    for df in tables:
        if not df.empty:
            df = df.dropna(how="all")
            df = df.map(lambda x: x.isoformat() if isinstance(x, pd.Timestamp) else x)
            records = df.to_dict(orient="records")
            data.append({"json_data": records})

    if not data:
        return {
            "status": "error",
            "message": NO_TABLES_XLSX,
            "filename": filename,
            "status_code": 404,
        }

    inserted_id = await save_to_extracted_tables(data, filename, file_size_mb, "xlsx")
    if inserted_id:
        vectorize_data(data, VECTOR_PATH)

    return {
        "status": "success",
        "message": FILE_UPLOAD_SUCCESS,
        "filename": filename,
        "status_code": 200,
    }


async def process_docx_file(file_content, filename, file_size_mb):
    """Process Word documents (.docx)"""
    data_dir = "app/data"
    os.makedirs(data_dir, exist_ok=True)
    path = os.path.join(data_dir, filename)

    try:
        with open(path, "wb") as f:
            f.write(file_content)
    except Exception as e:
        print(f"Error writing file: {e}")
        return {
            "status": "error",
            "message": f"Error saving file: {str(e)}",
            "filename": filename,
            "status_code": 500,
        }

    json_data = extract_tables_from_docx(path)

    if json_data is not None:
        inserted_id = await save_to_extracted_tables(
            json_data, filename, file_size_mb, ".docx"
        )
        if inserted_id:
            return {
                "status": "success",
                "message": PDF_UPLOAD_SUCCESS,
                "filename": filename,
                "status_code": 200,
            }

    return {
        "status": "error",
        "message": NO_TABLES_PDF,
        "filename": filename,
        "status_code": 404,
    }


async def process_pdf_file(file_content, filename, file_size_mb):
    """Process PDF files"""
    data_dir = "app/data"
    os.makedirs(data_dir, exist_ok=True)
    pdf_path = os.path.join(data_dir, filename)

    try:
        with open(pdf_path, "wb") as f:
            f.write(file_content)
    except Exception as e:
        print(f"Error writing file: {e}")
        return {
            "status": "error",
            "message": f"Error saving file: {str(e)}",
            "filename": filename,
            "status_code": 500,
        }

    result = await extract_pdf_tables(pdf_path)
    try:
        os.remove(pdf_path)
    except PermissionError:
        print(f"File {pdf_path} still in use")

    if result is None:
        return {
            "status": "error",
            "message": NO_TABLES_PDF,
            "filename": filename,
            "status_code": 404,
        }

    json_data = result

    if json_data is not None:
        inserted_id = await save_to_extracted_tables(
            json_data, filename, file_size_mb, "pdf"
        )
        if inserted_id:
            return {
                "status": "success",
                "message": PDF_UPLOAD_SUCCESS,
                "filename": filename,
                "status_code": 200,
            }

    return {
        "status": "error",
        "message": NO_TABLES_PDF,
        "filename": filename,
        "status_code": 404,
    }


@router.post("/upload")
async def upload_files(file: List[UploadFile] = File(...)):
    results = []

    for file in file:
        contents = await file.read()
        file_size_mb = await calculate_file_size(contents)

        if file.filename.endswith((".xlsx", ".xls")):
            result = await process_excel_file(contents, file.filename, file_size_mb)
            results.append(result)

        elif file.filename.endswith((".docx", ".doc")):
            result = await process_docx_file(contents, file.filename, file_size_mb)
            results.append(result)

        elif file.filename.endswith(".pdf"):
            result = await process_pdf_file(contents, file.filename, file_size_mb)
            results.append(result)

        else:
            results.append(
                {
                    "status": "error",
                    "message": UNSUPPORTED_FILE_FORMAT,
                    "filename": file.filename,
                    "status_code": 400,
                }
            )

    status_code = 200
    for result in results:
        if result["status_code"] >= 400:
            status_code = result["status_code"]
            break

    return JSONResponse(
        content={"message": "Files processed", "results": results, "notify": True},
        status_code=status_code,
    )


