from app.services.vector_store import (
    VectorStore,
)


def main():

    vector_store = VectorStore()

    print("Connecting to Qdrant...")

    vector_store.create_collection()

    print(
        "Collection:",
        vector_store.collection_name,
    )

    print(
        "Exists:",
        vector_store.collection_exists(),
    )

    print(
        "Stored vectors:",
        vector_store.count_documents(),
    )


if __name__ == "__main__":
    main()