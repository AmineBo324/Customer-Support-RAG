from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.search_service import (
    SearchService,
)


router = APIRouter(
    prefix="/search",
    tags=["Search"],
)


search_service = SearchService()


class SearchRequest(BaseModel):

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
def search(
    request: SearchRequest,
):

    results = search_service.search(
        query=request.query,
        top_k=request.top_k,
        category=request.category,
    )

    return {
        "query": request.query,
        "category": request.category,
        "results": results,
    }