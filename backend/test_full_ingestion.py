from app.services.document_ingestion import (
    DocumentIngestionService,
)


def main():

    service = DocumentIngestionService()

    result = service.ingest_all()

    print()
    print("=" * 70)
    print("INGESTION COMPLETE")
    print("=" * 70)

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


if __name__ == "__main__":
    main()