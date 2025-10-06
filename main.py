# Standard library imports
import sys
from contextlib import asynccontextmanager

# Third-party imports
import uvicorn
from fastapi import FastAPI, Request, responses
from fastapi.exceptions import FastAPIError, RequestValidationError, ValidationException
from starlette.exceptions import HTTPException as StarletteHTTPException
from slowapi.errors import RateLimitExceeded

# Local application imports
from app.exceptions.exception_filters import exception_handler
from app.routes import api_router
from app.db.database import connect_to_mongo, close_mongo_connection
from app.middlewares.cores import add_cors_middleware
from app.core.envconfig import settings
from app.middlewares.response import CustomResponseMiddleware
from app.middlewares.rate_limiter import init_rate_limiting

sys.dont_write_bytecode = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_mongo()
    yield
    await close_mongo_connection()


app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# Set up middlewares
add_cors_middleware(app)
init_rate_limiting(app)
app.add_middleware(CustomResponseMiddleware)

# Exception handlers
app.add_exception_handler(StarletteHTTPException, exception_handler)
app.add_exception_handler(RequestValidationError, exception_handler)
app.add_exception_handler(FastAPIError, exception_handler)
app.add_exception_handler(ValidationException, exception_handler)
app.add_exception_handler(RateLimitExceeded, exception_handler)


@app.get("/",
         response_class=responses.HTMLResponse,
         summary="welcome api will return HTML response",
         )
async def home(request: Request):
    server_url = str(request.base_url)
    return responses.HTMLResponse(
        content=f"""
        <html>
            <head>
                <title>{settings.APP_TITLE} APIS</title>
            </head>
            <body>
            <div style='display:flex; flex-direction:column; justify-items:center;text-align: center'>
                <h1>Welcome to {settings.APP_TITLE}'s API</h1>
                <p>Click on the link to view Swagger docs: <a href={server_url+"docs"}>Swagger Docs</a></p>
            </div>
            </body>
        </html>
        """
    )


# Set up Routes
# Include your API router
app.include_router(router=api_router, prefix=f"{settings.API_V1_STR}")

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=int(settings.PORT),
        reload=True,
    )
