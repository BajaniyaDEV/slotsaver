"""RAG endpoints: query clinic policies with visible sources; reindex after doc changes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import RagQueryIn, RagQueryOut
from ..services import rag as rag_service

router = APIRouter(prefix="/rag", tags=["rag"])


@router.post("/query", response_model=RagQueryOut)
def rag_query(body: RagQueryIn, db: Session = Depends(get_db)):
    result = rag_service.query(db, body.question, top_k=body.top_k)
    return RagQueryOut(**result)


@router.post("/reindex")
def rag_reindex(db: Session = Depends(get_db)):
    count = rag_service.reindex(db)
    return {"chunks_indexed": count}
