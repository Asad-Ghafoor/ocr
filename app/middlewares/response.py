import json
import logging
import time
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


class CustomResponseMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        response: Response = await call_next(request)
        duration = time.time() - start_time

        logging.info("Middleware processing request...")
        content_type = response.headers.get("Content-Type", "").lower()

        headers = dict(response.headers)

        if request.client:
            client_info = f"{request.client.host}:{request.client.port}"
        else:
            client_info = "Unknown Client"

        log_message = (
            f"{client_info} - "
            f'"{request.method} {request.url.path} {request.scope["http_version"]}" '
            f"{response.status_code} "
            f"Time Taken: {duration:.4f} seconds"
        )

        if (
            "application/json" in content_type
            and request.url.path != "/openapi.json"
            and response.status_code < 300
        ):
            headers.pop("content-length")
            response_body = b"".join(
                [section async for section in response.__dict__["body_iterator"]]
            )
            body = json.loads(response_body.decode("utf-8"))
            message = (
                body.pop("message", "Success") if isinstance(body, dict) else "Success"
            )
            notify = body.pop("notify", True) if isinstance(body, dict) else True

            final_response = {
                "succeeded": True,
                "code": response.status_code,
                "message": message,
                "data": body,
                "notify": notify,
            }
            logging.info(log_message)
            return JSONResponse(
                content=final_response,
                headers=headers,
                status_code=response.status_code,
            )
        if response.status_code == 429:
            headers.pop("content-length")
            error_response = {
                "succeeded": False,
                "code": response.status_code,
                "message": "Too Many Requests",
                "error_details": "Rate limit exceeded. Please try again later",
                "notify": True,
            }
            return JSONResponse(
                content=error_response,
                headers=headers,
                status_code=response.status_code,
            )
        return response
