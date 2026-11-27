from app.services.embedding_service import (
    EmbeddingService,
)


def main():

    embedding_service = EmbeddingService()

    print(
        "Model:",
        embedding_service.model_name,
    )

    print(
        "Dimension:",
        embedding_service.get_embedding_dimension(),
    )

    text = (
        "Customers can return products "
        "within 30 days."
    )

    embedding = embedding_service.embed_text(
        text
    )

    print(
        "Embedding length:",
        len(embedding)
    )

    print(
        "First 10 values:",
        embedding[:10]
    )


if __name__ == "__main__":
    main()