from sentence_transformers import CrossEncoder


class Reranker:
    """
    Cross-encoder reranker.

    Takes retrieved candidate documents and
    reorders them according to query-document
    relevance.
    """

    def __init__(
        self,
        model_name: str = (
            "cross-encoder/"
            "ms-marco-MiniLM-L-6-v2"
        ),
    ):
        self.model = CrossEncoder(
            model_name
        )

    def rerank(
        self,
        query: str,
        documents: list[dict],
        top_k: int = 5,
    ):
        if not documents:
            return []

        pairs = [
            (
                query,
                document["text"],
            )
            for document in documents
        ]

        scores = self.model.predict(
            pairs
        )

        reranked = []

        for document, score in zip(
            documents,
            scores,
        ):
            result = {
                **document,
                "rerank_score": float(
                    score
                ),
            }

            reranked.append(result)

        reranked.sort(
            key=lambda item:
                item["rerank_score"],
            reverse=True,
        )

        return reranked[:top_k]