from fastapi import APIRouter
from app.rag.retriever import load_vectorstore
from app.rag.qa import build_qa_chain
from app.core.envconfig import settings

router = APIRouter()

@router.get("/query")
async def query(q: str):
    db = load_vectorstore(settings.VECTOR_PATH)
    qa = build_qa_chain(db)
    return {"response": qa.run(q)}
