from typing import Optional, Any
from pydantic import BaseModel


class SuccessResponse(BaseModel):
    code: int
    message: str
    notify: bool
    data: Optional[Any]


class ErrorResponse(BaseModel):
    code: int
    message: str
    notify: bool
    error_details: Optional[str]
