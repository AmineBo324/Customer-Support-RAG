from app.services.document_ingestion import (
    DocumentIngestionService,
)


def main():
    print("=" * 60)
    print("ShopAI Knowledge Base Ingestion")
    print("=" * 60)

    ingestion_service = (
        DocumentIngestionService()
    )

    result = (
        ingestion_service.ingest_all()
    )

    print("\n" + "=" * 60)
    print("Ingestion completed")
    print("=" * 60)

    print(
        f"Documents: "
        f"{result['documents']}"
    )

    print(
        f"Chunks: "
        f"{result['chunks']}"
    )

    print(
        f"Vectors: "
        f"{result['vectors']}"
    )

    print(
        f"BM25 documents: "
        f"{result.get('bm25_documents', 0)}"
    )


if __name__ == "__main__":
    main()