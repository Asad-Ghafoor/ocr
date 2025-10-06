from app.db.database import get_save_table_collection
from app.utils.helpers import serialize_document
import logging


async def save_to_extracted_tables(data):
    db = get_save_table_collection()
    if db is None:
        raise Exception("Database connection is not initialized.")
    try:
        serialized_data = [serialize_document(doc) for doc in data]
        await db.insert_many(serialized_data)
        return True
    except Exception as e:
        logging.error(f"Failed to save data to extracted_tables: {e}")
        raise Exception(
            f"An error occurred while saving data to the database: {str(e)}"
        )
