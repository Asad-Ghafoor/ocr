from dotenv import load_dotenv
import os

load_dotenv()


class EnvConfig:
    APP_TITLE = os.getenv("APP_TITLE")
    APP_VERSION = os.getenv("APP_VERSION")
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", 8000))
    MODEL_NAME = os.getenv("MODEL_NAME")
    TOP_K = int(os.getenv("TOP_K", 5))
    MONGO_URI = os.getenv("MONGO_URI")
    DB_NAME = os.getenv("DB_NAME")
    API_V1_STR = os.getenv("API_V1_STR", "/api/v1")
    VECTOR_PATH = os.getenv("VECTOR_PATH", "app/data/vector_store")
    LLAMAPARSE_API_KEY = os.getenv("LLAMAPARSE_API_KEY")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    LLM_MODEL_NAME = os.getenv("LLM_MODEL_NAME")
    AZURE_API_BASE = os.getenv("AZURE_API_BASE")
    AZURE_API_VERSION = os.getenv("AZURE_API_VERSION")
    AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
    AZURE_OPENAI_DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")
    AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION")
    AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")


settings = EnvConfig()
