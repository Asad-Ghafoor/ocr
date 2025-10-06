import faiss
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain.docstore.document import Document
import json

embedding_model = SentenceTransformerEmbeddings(model_name="all-MiniLM-L6-v2")

def vectorize_data(data: list[dict], index_path: str):
    docs = []
    for item in data:
        if "text" in item:
            # For data that already has "text" field (e.g., from DOCX or PDF)
            docs.append(Document(page_content=item["text"]))
        elif "json_data" in item:
            # For data from XLSX with "json_data" field
            docs.append(Document(page_content=json.dumps(item["json_data"])))
        else:
            # Fallback - convert the entire item to string
            docs.append(Document(page_content=str(item)))
    
    db = FAISS.from_documents(docs, embedding_model)
    db.save_local(index_path)
    return db
