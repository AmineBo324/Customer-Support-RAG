from app.services.embedding_service import (
    EmbeddingService,
)

from app.services.vector_store import (
    VectorStore,
)


class SearchService:
    """
    Semantic search service.
    """

    def __init__(self):

        self.embedding_service = (
            EmbeddingService()
        )

        self.vector_store = (
            VectorStore()
        )

    def search(
    self,
    query: str,
    top_k: int = 5,
    category: str | None = None,
    min_score: float | None = None,
    ):

        query_embedding = (
            self.embedding_service
            .embed_text(query)
        )

        results = (
            self.vector_store.search(
                query_embedding=query_embedding,
                top_k=top_k,
                category=category,
            )
        )

        results = [
            result
            for result in results
            if (
                min_score is None
                or result.score >= min_score
            )
        ]

        formatted_results = []

        for result in results:

            payload = result.payload or {}

            formatted_results.append({
                "score": round(
                    result.score,
                    4,
                ),
                "text": payload.get(
                    "text",
                    "",
                ),
                "metadata": {
                    key: value
                    for key, value
                    in payload.items()
                    if key != "text"
                },
            })

        return formatted_results