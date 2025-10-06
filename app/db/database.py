from motor.motor_asyncio import AsyncIOMotorClient
from app.core.envconfig import settings


async def connect_to_mongo():
    """Establish MongoDB connection and ensure connection is valid."""
    global db
    try:
        client = AsyncIOMotorClient(settings.MONGO_URI)
        db = client[settings.DB_NAME]

        # Verify connection by pinging the database
        await client.admin.command('ping')
        print("✅ Connected to MongoDB")
        return True

    except Exception as e:
        print(f"❌ Failed to connect to the database: {e}")
        db = None
        raise e


async def close_mongo_connection() -> None:
    global db
    if db is not None:
        db = None
        print("🛑 MongoDB connection closed")


def get_save_table_collection():
    """Get the 'extracted_tables' collection."""
    if db is None:
        raise RuntimeError("Database connection is not established.")
    return db["extracted_tables"]
