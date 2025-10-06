import asyncio
import json
from fastapi import APIRouter, Form, UploadFile, File
from fastapi.responses import JSONResponse

from app.utils.helpers import calculate_file_size
from app.langchain.extractors import get_extractor_tool
from app.api.routes.upload_router import save_to_extracted_tables
from typing import List, Optional


router = APIRouter()


@router.post("/upload")
async def upload_files(
    file: List[UploadFile] = File(...),
    columns: List[str] = None,
    query: Optional[str] = Form(None),
):

    results = []
    columns_list = (
        json.loads(columns[0])
        if columns and isinstance(columns[0], str) and columns[0].startswith("[")
        else columns
    )

    async def process_file(file):
        contents = await file.read()
        file_size_mb = await calculate_file_size(contents)
        try:
            result = get_extractor_tool(
                file.filename, columns_list, contents, file_size_mb, query
            )
            results.append(result)
        except Exception as e:
            results.append(
                {
                    "status": "error",
                    "message": str(e),
                    "filename": file.filename,
                    "status_code": 500,
                }
            )

    await asyncio.gather(*[process_file(file) for file in file])
    if len(results) > 0:
        result = await save_to_extracted_tables(results)
        if result:
            return results

    return JSONResponse(
        content={"message": "Files processed", "results": results, "notify": True},
        status_code=200,
    )
