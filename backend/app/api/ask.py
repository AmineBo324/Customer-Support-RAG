from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.rag_service import (
    RAGService,
)

from app.api.retrieval import (
    knowledge_base,
)


router = APIRouter(
    prefix="/ask",
    tags=["RAG"],
)


rag_service = RAGService(
    knowledge_base=knowledge_base
)


class AskRequest(BaseModel):

    query: str = Field(
        min_length=2,
        max_length=1000,
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=10,
    )

    category: str | None = None


@router.post("")
def ask(
    request: AskRequest,
):

    return rag_service.answer(
        query=request.query,
        top_k=request.top_k,
        category=request.category,
    )