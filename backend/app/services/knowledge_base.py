from app.services.retrieval_service import (
    RetrievalService,
)


class KnowledgeBase:
    """
    Runtime knowledge-base manager.

    Ingestion is performed separately.

    At application startup we only load
    the existing retrieval indexes.
    """

    def __init__(self):
        self.retrieval_service = (
            RetrievalService()
        )

        self.initialized = False

    def initialize(self):
        """
        Load the existing BM25 corpus.

        Qdrant vectors are already persisted
        in Qdrant.
        """

        print(
            "Loading BM25 index..."
        )

        self.retrieval_service.initialize_from_disk()

        self.initialized = True

        print(
            "Knowledge base loaded."
        )

    def search(
        self,
        query: str,
        top_k: int = 5,
        category: str | None = None,
    ):
        if not self.initialized:
            raise RuntimeError(
                "Knowledge base has not "
                "been initialized."
            )

        return (
            self.retrieval_service.search(
                query=query,
                top_k=top_k,
                category=category,
            )
        )