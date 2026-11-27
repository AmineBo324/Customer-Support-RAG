from pathlib import Path

from app.services.ingestion import ingest_document
from app.services.embedding_service import EmbeddingService
from app.services.vector_store import VectorStore
from app.services.keyword_search import KeywordSearch


SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".txt",
}


class DocumentIngestionService:
    def __init__(
        self,
        data_dir: str = "../data",
    ):
        self.data_dir = Path(data_dir)

        self.embedding_service = (
            EmbeddingService()
        )

        self.vector_store = VectorStore()

        self.keyword_search = KeywordSearch()

        self.all_chunks = []

    def discover_documents(self):
        if not self.data_dir.exists():
            raise FileNotFoundError(
                f"Data directory not found: "
                f"{self.data_dir}"
            )

        documents = []

        for path in self.data_dir.rglob("*"):
            if not path.is_file():
                continue

            if (
                path.suffix.lower()
                not in SUPPORTED_EXTENSIONS
            ):
                continue

            documents.append(path)

        return sorted(documents)

    def ingest_all(self):
        self.vector_store.create_collection()

        document_paths = (
            self.discover_documents()
        )

        if not document_paths:
            print(
                "No supported documents found."
            )

            return {
                "documents": 0,
                "chunks": 0,
                "vectors": 0,
            }

        all_chunks = []

        print(
            f"Found {len(document_paths)} "
            f"documents."
        )

        for path in document_paths:
            print(
                f"\nProcessing: {path}"
            )

            chunks = ingest_document(
                str(path)
            )

            print(
                f"  Chunks: {len(chunks)}"
            )

            all_chunks.extend(chunks)

        self.all_chunks = all_chunks

        if not all_chunks:
            return {
                "documents": len(
                    document_paths
                ),
                "chunks": 0,
                "vectors": 0,
            }

        # --------------------------------
        # Generate embeddings
        # --------------------------------

        texts = [
            chunk["text"]
            for chunk in all_chunks
        ]

        print(
            "\nGenerating embeddings..."
        )

        embeddings = (
            self.embedding_service
            .embed_texts(texts)
        )

        print(
            f"Generated {len(embeddings)} "
            f"embeddings."
        )

        # --------------------------------
        # Store vectors in Qdrant
        # --------------------------------

        print(
            "\nUploading vectors to Qdrant..."
        )

        self.vector_store.add_documents(
            embeddings=embeddings,
            documents=all_chunks,
        )

        vector_count = (
            self.vector_store
            .count_documents()
        )

        # --------------------------------
        # Build BM25 index
        # --------------------------------

        print(
            "\nBuilding BM25 index..."
        )

        self.keyword_search.build_index(
            all_chunks
        )

        self.keyword_search.save_documents()

        print(
            f"BM25 index built with "
            f"{len(all_chunks)} chunks."
        )

        return {
            "documents": len(
                document_paths
            ),
            "chunks": len(all_chunks),
            "vectors": vector_count,
            "bm25_documents": len(
                all_chunks
            ),
        }