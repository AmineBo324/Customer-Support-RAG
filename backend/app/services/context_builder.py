class ContextBuilder:
    """
    Converts retrieved documents into
    structured context for the LLM.
    """

    def build(
        self,
        results: list[dict],
    ) -> str:

        if not results:
            return ""

        context_parts = []

        for index, result in enumerate(
            results,
            start=1,
        ):

            metadata = result.get(
                "metadata",
                {},
            )

            source = metadata.get(
                "source",
                "Unknown source",
            )

            section = metadata.get(
                "section",
                "Unknown section",
            )

            chunk_id = metadata.get(
                "chunk_id",
                "Unknown chunk",
            )

            text = result.get(
                "text",
                "",
            )

            context_parts.append(
                f"""
[Source {index}]

Document: {source}
Section: {section}
Chunk ID: {chunk_id}

Content:
{text}
""".strip()
            )

        return "\n\n---\n\n".join(
            context_parts
        )