from app.services.ingestion import ingest_document


FILE_PATH = "../data/policies/ShopAI_Shipping_Policy.pdf"


def main():

    chunks = ingest_document(
        FILE_PATH
    )

    print()
    print("=" * 80)
    print(
        f"TOTAL CHUNKS: {len(chunks)}"
    )
    print("=" * 80)

    for index, chunk in enumerate(chunks):

        metadata = chunk["metadata"]

        print()
        print("=" * 80)

        print(
            f"CHUNK {index + 1}"
        )

        print(
            f"CHUNK ID: "
            f"{metadata['chunk_id']}"
        )

        print(
            f"SECTION: "
            f"{metadata['section']}"
        )

        print(
            f"SOURCE: "
            f"{metadata['source']}"
        )

        print(
            f"PAGES: "
            f"{metadata['pages']}"
        )

        print(
            f"DOCUMENT TYPE: "
            f"{metadata['document_type']}"
        )

        print(
            f"CATEGORY: "
            f"{metadata['category']}"
        )

        print(
            f"CHARACTERS: "
            f"{len(chunk['text'])}"
        )

        print("-" * 80)

        print(
            chunk["text"]
        )

    print()
    print("=" * 80)
    print("INGESTION TEST COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()