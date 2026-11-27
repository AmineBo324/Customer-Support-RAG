import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    PointStruct,
    VectorParams,
)


class VectorStore:
    """
    Qdrant vector database service.
    """

    def __init__(
        self,
        host: str = "localhost",
        port: int = 6333,
        collection_name: str = "shopai_knowledge",
        vector_size: int = 384,
    ):
        self.collection_name = (
            collection_name
        )

        self.client = QdrantClient(
            url=f"http://{host}:{port}"
        )

        self.vector_size = vector_size

    def create_collection(self):
        """
        Create the collection if it does
        not already exist.
        """

        collections = (
            self.client.get_collections()
        )

        existing_names = [
            collection.name
            for collection in (
                collections.collections
            )
        ]

        if self.collection_name in (
            existing_names
        ):
            return

        self.client.create_collection(
            collection_name=(
                self.collection_name
            ),
            vectors_config=VectorParams(
                size=self.vector_size,
                distance=Distance.COSINE,
            ),
        )

    def collection_exists(self) -> bool:
        """
        Check whether the collection exists.
        """

        collections = (
            self.client.get_collections()
        )

        existing_names = [
            collection.name
            for collection in (
                collections.collections
            )
        ]

        return (
            self.collection_name
            in existing_names
        )

    def _generate_point_id(
        self,
        chunk_id: str,
    ) -> str:
        """
        Generate a deterministic UUID from
        the chunk ID.

        The same chunk ID always produces
        the same Qdrant point ID.
        """

        return str(
            uuid.uuid5(
                uuid.NAMESPACE_URL,
                chunk_id,
            )
        )

    def add_documents(
        self,
        embeddings: list[list[float]],
        documents: list[dict],
    ):
        """
        Store embeddings and document payloads.
        """

        if len(embeddings) != len(documents):
            raise ValueError(
                "Number of embeddings must "
                "match number of documents."
            )

        points = []

        for embedding, document in zip(
            embeddings,
            documents,
        ):

            metadata = document[
                "metadata"
            ]

            chunk_id = metadata[
                "chunk_id"
            ]

            point_id = (
                self._generate_point_id(
                    chunk_id
                )
            )

            payload = {
                "text": document["text"],
                **metadata,
            }

            point = PointStruct(
                id=point_id,
                vector=embedding,
                payload=payload,
            )

            points.append(point)

        self.client.upsert(
            collection_name=(
                self.collection_name
            ),
            points=points,
        )

    def count_documents(self) -> int:
        """
        Return the number of vectors stored.
        """

        result = self.client.count(
            collection_name=(
                self.collection_name
            ),
            exact=True,
        )

        return result.count

    def search(
    self,
    query_embedding: list[float],
    top_k: int = 5,
    category: str | None = None,
    ):
        """
        Search Qdrant using semantic similarity.

        Optionally filter results by category.
        """

        query_filter = None

        if category:
            from qdrant_client.models import (
                FieldCondition,
                Filter,
                MatchValue,
            )

            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="category",
                        match=MatchValue(
                            value=category
                        ),
                    )
                ]
            )

        results = self.client.query_points(
            collection_name=self.collection_name,
            query=query_embedding,
            query_filter=query_filter,
            limit=top_k,
            with_payload=True,
        )

        return results.points

    def recreate_collection(self):
        if self.collection_exists():
            print(
                f"Deleting existing collection: "
                f"{self.collection_name}"
            )

            self.client.delete_collection(
                collection_name=self.collection_name
            )

        print(
            f"Creating collection: "
            f"{self.collection_name}"
        )

        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(
                size=self.vector_size,
                distance=Distance.COSINE,
            ),
        )