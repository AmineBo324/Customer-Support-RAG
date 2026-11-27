from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.knowledge_base import (
    KnowledgeBase,
)


router = APIRouter(
    prefix="/retrieve",
    tags=["Retrieval"],
)


knowledge_base = KnowledgeBase()


class RetrievalRequest(BaseModel):
    query: str = Field(
        min_length=2,
        max_length=1000,
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
    )

    category: str | None = None


@router.post("")
def retrieve(
    request: RetrievalRequest,
):
    results = knowledge_base.search(
        query=request.query,
        top_k=request.top_k,
        category=request.category,
    )

    return {
        "query": request.query,
        "results": results,
    }