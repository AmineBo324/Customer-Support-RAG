import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi


class KeywordSearch:
    """
    BM25 keyword-based search over the
    knowledge-base chunks.
    """

    def __init__(
        self,
        index_path: str = "../data/index/bm25_documents.json",
    ):
        self.index_path = Path(index_path)

        self.documents = []
        self.tokenized_documents = []
        self.bm25 = None

    def build_index(
        self,
        documents: list[dict],
    ):
        self.documents = documents

        self.tokenized_documents = [
            self._tokenize(
                document["text"]
            )
            for document in documents
        ]

        self.bm25 = BM25Okapi(
            self.tokenized_documents
        )

    def save_documents(self):
        self.index_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with self.index_path.open(
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                self.documents,
                file,
                ensure_ascii=False,
                indent=2,
            )

    def load_documents(self):
        if not self.index_path.exists():
            raise FileNotFoundError(
                f"BM25 corpus not found: "
                f"{self.index_path}"
            )

        with self.index_path.open(
            "r",
            encoding="utf-8",
        ) as file:
            documents = json.load(file)

        self.build_index(documents)

    def search(
        self,
        query: str,
        top_k: int = 5,
        category: str | None = None,
    ):
        if self.bm25 is None:
            raise RuntimeError(
                "BM25 index has not been built."
            )

        tokens = self._tokenize(query)

        scores = self.bm25.get_scores(
            tokens
        )

        candidates = []

        for index, score in enumerate(
            scores
        ):
            document = self.documents[index]

            if category:
                document_category = (
                    document["metadata"].get(
                        "category"
                    )
                )

                if (
                    document_category
                    != category
                ):
                    continue

            candidates.append(
                (index, float(score))
            )

        candidates.sort(
            key=lambda item: item[1],
            reverse=True,
        )

        results = []

        for index, score in candidates[
            :top_k
        ]:
            document = self.documents[
                index
            ]

            results.append({
                "score": score,
                "text": document["text"],
                "metadata": document[
                    "metadata"
                ],
            })

        return results

    @staticmethod
    def _tokenize(text: str):
        return re.findall(
            r"\b\w+\b",
            text.lower(),
        )