from app.services.search_service import SearchService
from app.services.keyword_search import KeywordSearch
from app.services.reranker import Reranker


class RetrievalService:
    """
    Hybrid retrieval service.

    Pipeline:

    Semantic Search
            +
        BM25 Search
            ↓
        RRF Fusion
            ↓
       CrossEncoder
            ↓
       Final Results
    """

    def __init__(self):
        self.semantic_search = (
            SearchService()
        )

        self.keyword_search = (
            KeywordSearch()
        )

        self.reranker = Reranker()

        self.initialized = False

    def initialize(
        self,
        documents: list[dict],
    ):
        """
        Build the BM25 index.
        """

        self.keyword_search.build_index(
            documents
        )

        self.initialized = True

        print(
            f"Retrieval service initialized "
            f"with {len(documents)} chunks."
        )

    def search(
        self,
        query: str,
        top_k: int = 5,
        candidate_k: int = 10,
        category: str | None = None,
    ):
        """
        Full hybrid retrieval pipeline.

        1. Semantic retrieval
        2. BM25 retrieval
        3. RRF fusion
        4. CrossEncoder reranking
        """

        if not self.initialized:
            raise RuntimeError(
                "RetrievalService has not "
                "been initialized."
            )

        # ----------------------------
        # 1. Semantic retrieval
        # ----------------------------

        semantic_results = (
            self.semantic_search.search(
                query=query,
                top_k=candidate_k,
                category=category,
            )
        )

        # ----------------------------
        # 2. BM25 retrieval
        # ----------------------------

        keyword_results = (
            self.keyword_search.search(
                query=query,
                top_k=candidate_k,
                category=category,
            )
        )

        # ----------------------------
        # 3. RRF fusion
        # ----------------------------

        fused_results = self._rrf_fusion(
            semantic_results,
            keyword_results,
            top_k=candidate_k,
        )

        # ----------------------------
        # 4. CrossEncoder reranking
        # ----------------------------

        reranked_results = (
            self.reranker.rerank(
                query=query,
                documents=fused_results,
                top_k=top_k,
            )
        )

        return reranked_results

    def _rrf_fusion(
        self,
        semantic_results: list[dict],
        keyword_results: list[dict],
        top_k: int = 10,
        rrf_k: int = 60,
    ):
        """
        Combine semantic and BM25 rankings
        using Reciprocal Rank Fusion.
        """

        fused = {}

        # ============================
        # Semantic results
        # ============================

        for rank, document in enumerate(
            semantic_results,
            start=1,
        ):
            chunk_id = (
                document["metadata"]
                .get("chunk_id")
            )

            if chunk_id is None:
                continue

            if chunk_id not in fused:
                fused[chunk_id] = {
                    "text": document["text"],
                    "metadata": document[
                        "metadata"
                    ],
                    "semantic_score": 0.0,
                    "keyword_score": 0.0,
                    "rrf_score": 0.0,
                }

            fused[chunk_id][
                "semantic_score"
            ] = document.get(
                "score",
                0.0,
            )

            fused[chunk_id][
                "rrf_score"
            ] += 1 / (
                rrf_k + rank
            )

        # ============================
        # BM25 results
        # ============================

        for rank, document in enumerate(
            keyword_results,
            start=1,
        ):
            chunk_id = (
                document["metadata"]
                .get("chunk_id")
            )

            if chunk_id is None:
                continue

            if chunk_id not in fused:
                fused[chunk_id] = {
                    "text": document["text"],
                    "metadata": document[
                        "metadata"
                    ],
                    "semantic_score": 0.0,
                    "keyword_score": 0.0,
                    "rrf_score": 0.0,
                }

            fused[chunk_id][
                "keyword_score"
            ] = document.get(
                "score",
                0.0,
            )

            fused[chunk_id][
                "rrf_score"
            ] += 1 / (
                rrf_k + rank
            )

        results = list(
            fused.values()
        )

        results.sort(
            key=lambda item:
                item["rrf_score"],
            reverse=True,
        )

        return results[:top_k]

    def initialize_from_disk(self):
        self.keyword_search.load_documents()

        self.initialized = True

        print(
            f"Retrieval service loaded with "
            f"{len(self.keyword_search.documents)} "
            f"chunks."
        )