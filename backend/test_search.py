from app.services.search_service import (
    SearchService,
)


def print_results(
    query: str,
    results: list[dict],
):
    print()
    print("=" * 80)
    print(f"QUERY: {query}")
    print("=" * 80)

    for index, result in enumerate(
        results,
        start=1,
    ):

        metadata = result["metadata"]

        print()
        print(
            f"RESULT {index}"
        )

        print(
            f"Score: "
            f"{result['score']}"
        )

        print(
            f"Source: "
            f"{metadata.get('source')}"
        )

        print(
            f"Section: "
            f"{metadata.get('section')}"
        )

        print(
            f"Category: "
            f"{metadata.get('category')}"
        )

        print("-" * 80)

        print(
            result["text"]
        )


def main():

    search_service = SearchService()

    queries = [
        "How long do I have to return a product?",
        "How long does shipping take?",
        "How do I get my money back?",
        "Can I cancel my order?",
        "What should I do if my product arrived damaged?",
    ]

    for query in queries:

        results = search_service.search(
            query=query,
            top_k=3,
        )

        print_results(
            query,
            results,
        )


if __name__ == "__main__":
    main()