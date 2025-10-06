from fastapi import APIRouter, Query, Path
from fastapi.responses import JSONResponse
from app.db.database import get_save_table_collection
from app.utils.helpers import serialize_document, clean_invalid_floats
from app.constants.messages import (
    ERROR_FETCHING_TABLE_DATA,
    ERROR_DELETING_DOCUMENT,
    INVALID_ID_FORMAT,
    DOCUMENT_NOT_FOUND,
    DOCUMENT_DELETED,
)
from bson import ObjectId

router = APIRouter()


@router.get("/get-table-data")
async def get_table_data(
    page: int = Query(0, ge=0, description="Number of items to skip"),
    page_size: int = Query(10, ge=1, le=100, description="Number of items to retrieve"),
    search: str = Query("", description="Search query`"),
):
    try:
        collection = get_save_table_collection()
        total_count = await collection.count_documents({})
        skip = (page - 1) * page_size
        limit = page_size

        query = {}
        if search:
            query = {
                "$or": [
                    {"fileName": {"$regex": search, "$options": "i"}},
                    {"fileType": {"$regex": search, "$options": "i"}},
                    {"fileSize": {"$regex": search, "$options": "i"}},
                    {"fileCreatedAt": {"$regex": search, "$options": "i"}},
                ]
            }

        raw_data = (
            await collection.find(query)
            .sort("_id", -1)
            .skip(skip)
            .limit(limit)
            .to_list(length=limit)
        )

        serialized_data = []
        for doc in raw_data:
            serialized = serialize_document(doc)
            if hasattr(serialized, "__await__"):
                serialized = await serialized
            cleaned = clean_invalid_floats(serialized)
            serialized_data.append(cleaned)

        return JSONResponse(
            status_code=200,
            content={
                "message": "Data fetched successfully",
                "data": serialized_data,
                "total_count": total_count,
                "page": page,
                "page_size": page_size,
                "notify": False,
            },
        )
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"message": ERROR_FETCHING_TABLE_DATA.format(e), "notify": True},
        )


@router.delete("/delete-table/{_id}")
async def delete_table_data(
    _id: str = Path(..., description="ID of the document to delete")
):
    """
    Delete a document from the table by its ID.
    """
    try:
        collection = get_save_table_collection()
        if not ObjectId.is_valid(_id):
            return JSONResponse(
                status_code=400, content={"message": INVALID_ID_FORMAT, "notify": True}
            )
        result = await collection.delete_one({"_id": ObjectId(_id)})
        if result.deleted_count == 0:
            return JSONResponse(
                status_code=404, content={"message": DOCUMENT_NOT_FOUND, "notify": True}
            )
        return JSONResponse(
            status_code=200, content={"message": DOCUMENT_DELETED, "notify": False}
        )
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"message": ERROR_DELETING_DOCUMENT.format(e), "notify": True},
        )
