from fastapi import APIRouter
# from app.api.routes.qa_router import router as qa_routes
from app.api.routes.upload_files_router import router as upload_files_routes
from app.api.routes.get_data import router as get_data_routes

api_router = APIRouter()

api_router.include_router(router=upload_files_routes, tags=["Files"])
# api_router.include_router(router=qa_routes, tags=["QA"])
api_router.include_router(router=get_data_routes, tags=["Data"])
