from app.services.ingestion import ingest_document
from app.services.embedding_service import (
    EmbeddingService,
)
from app.services.vector_store import (
    VectorStore,
)


FILE_PATH = (
    "../data/policies/ShopAI_Return_Policy.pdf"
)


def main():

    # --------------------------------------------------
    # 1. INGEST DOCUMENT
    # --------------------------------------------------

    print("Loading and chunking document...")

    chunks = ingest_document(
        FILE_PATH
    )

    print(
        f"Created {len(chunks)} chunks."
    )

    # --------------------------------------------------
    # 2. EXTRACT TEXT
    # --------------------------------------------------

    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    # --------------------------------------------------
    # 3. GENERATE EMBEDDINGS
    # --------------------------------------------------

    print(
        "Generating embeddings..."
    )

    embedding_service = EmbeddingService()

    embeddings = (
        embedding_service.embed_texts(
            texts
        )
    )

    print(
        f"Generated {len(embeddings)} embeddings."
    )

    print(
        "Embedding dimension:",
        len(embeddings[0]),
    )

    # --------------------------------------------------
    # 4. CONNECT TO QDRANT
    # --------------------------------------------------

    print(
        "Connecting to Qdrant..."
    )

    vector_store = VectorStore()

    vector_store.create_collection()

    # --------------------------------------------------
    # 5. STORE VECTORS
    # --------------------------------------------------

    print(
        "Uploading vectors to Qdrant..."
    )

    vector_store.add_documents(
        embeddings=embeddings,
        documents=chunks,
    )

    # --------------------------------------------------
    # 6. VERIFY
    # --------------------------------------------------

    count = (
        vector_store.count_documents()
    )

    print()
    print("=" * 60)
    print(
        "INDEXING COMPLETE"
    )
    print("=" * 60)

    print(
        "Vectors stored:",
        count,
    )


if __name__ == "__main__":
    main()