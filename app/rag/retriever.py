from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import SentenceTransformerEmbeddings

embedding_model = SentenceTransformerEmbeddings(model_name="all-MiniLM-L6-v2")

def load_vectorstore(index_path: str):
    return FAISS.load_local(index_path, embedding_model, allow_dangerous_deserialization=True)
