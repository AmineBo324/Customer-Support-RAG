import re


def remove_pdf_headers(text: str) -> str:
    """
    Remove repeated PDF headers and page-number lines.

    These elements are layout information rather than useful
    knowledge for the RAG system.
    """

    lines = text.split("\n")

    cleaned_lines = []

    for line in lines:

        line = line.strip()

        # Preserve empty lines because they can represent
        # paragraph boundaries.
        if not line:
            cleaned_lines.append("")
            continue

        # Remove repeated document title.
        if line.lower() == "shopai return policy":
            continue

        # Remove page numbers such as:
        # Page 1
        # Page 2
        if re.match(
            r"^Page\s+\d+$",
            line,
            re.IGNORECASE
        ):
            continue

        cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


def clean_text(text: str) -> str:
    """
    Clean extracted document text while preserving
    paragraph and section structure.
    """

    # Normalize line endings.
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Remove PDF-specific headers and page numbers.
    text = remove_pdf_headers(text)

    # Normalize spaces/tabs inside lines.
    text = re.sub(
        r"[ \t]+",
        " ",
        text
    )

    # Normalize excessive blank lines.
    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text
    )

    return text.strip()